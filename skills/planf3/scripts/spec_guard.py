#!/usr/bin/env python3
"""Stateless PR spec, course, protected-path, and patch-id review receipt guard.

  patch-id  print the verbatim patch-id for merge-base(base, head)..head
  check     check protected paths, governed COURSE.md edits, accepted criteria,
            bound spec deletions, plan validation, and optional PR-body Review: receipt

Exit 0 clean, 1 violation or handoff-required, 2 bad input. Python 3.9+ stdlib only.
"""

from __future__ import annotations

import argparse
import json
import posixpath
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import course_parser  # noqa: E402
import legacy_html  # noqa: E402
import plan as plan_md  # noqa: E402

COURSE_REL = "specs/COURSE.md"
EMPTY_PATCH_ID = "empty"
PLAIN_DOC_EXTS = {".md", ".rst", ".txt", ".adoc"}
AGENT_DOC_NAMES = {"skill.md", "agents.md", "claude.md"}
REVIEW_LINE_RE = re.compile(r"^\s*Review:\s*(.+?)\s*$", re.M)
APPROVED_RECEIPT_RE = re.compile(
    r"^(approved|waived\s+by\s+user)\s+patch-id=([0-9a-f]{40}|empty)\s+head=([0-9a-f]{7,40})\b",
    re.I,
)
NONE_RECEIPT_RE = re.compile(
    r"^none\s+patch-id=([0-9a-f]{40}|empty)\s*\(\s*non-behavior\s+change\s*\)\.?\s*$",
    re.I,
)
UNREVIEWED_RECEIPT_RE = re.compile(r"^unreviewed\s*\(", re.I)
DIFF_FLAGS = (
    "-c", "diff.noprefix=false", "diff",
    "--no-ext-diff", "--no-color", "--no-renames", "--binary", "--full-index",
)


class InputError(Exception):
    """Bad CLI input, missing file, or git failure."""


def run_git(root: Path, *args: str, input_bytes: bytes | None = None, check: bool = True) -> subprocess.CompletedProcess:
    try:
        proc = subprocess.run(["git", "-C", str(root), *args], input=input_bytes, capture_output=True, check=False)
    except OSError as exc:
        raise InputError(f"cannot run git: {exc}") from exc
    if check and proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace").strip()
        raise InputError(f"git {' '.join(args[:3])} failed: {err or proc.returncode}")
    return proc


def resolve_commit(root: Path, ref: str) -> str:
    return run_git(root, "rev-parse", "--verify", f"{ref}^{{commit}}").stdout.decode("utf-8").strip()


def merge_base(root: Path, base_sha: str, head_sha: str) -> str:
    return run_git(root, "merge-base", base_sha, head_sha).stdout.decode("utf-8").strip()


def git_show_text(root: Path, rev: str, rel: str) -> str | None:
    proc = run_git(root, "show", f"{rev}:{rel}", check=False)
    return proc.stdout.decode("utf-8", errors="replace") if proc.returncode == 0 else None


def compute_patch_id(root: Path, base_rev: str, head_rev: str) -> str:
    diff_bytes = run_git(root, *DIFF_FLAGS, f"{base_rev}..{head_rev}").stdout
    if not diff_bytes:
        return EMPTY_PATCH_ID
    out = run_git(root, "patch-id", "--verbatim", input_bytes=diff_bytes).stdout.decode("utf-8").strip()
    if not out:
        raise InputError("git patch-id --verbatim produced empty output for non-empty diff")
    return out.split()[0]


def changed_files(root: Path, base_rev: str, head_rev: str) -> list[str]:
    raw = run_git(root, "diff", "--name-only", "--no-renames", "-z", f"{base_rev}..{head_rev}").stdout
    return sorted({tok.decode("utf-8", errors="surrogateescape") for tok in raw.split(b"\x00") if tok})


def normalize_rel(raw: str) -> str:
    norm = posixpath.normpath(raw.replace("\\", "/").strip()).lstrip("/")
    if not norm or norm == "." or norm.startswith(".."):
        raise InputError(f"invalid repo-relative spec path: {raw!r}")
    return norm


def extract_criteria(rel: str, text: str) -> dict[str, str]:
    if rel.endswith(plan_md.SUFFIX):
        return {k: plan_md.normalize(v) for k, v in plan_md.parse(text).criteria.items()}
    if rel.endswith(".html"):
        parser = legacy_html.PlanParser()
        parser.feed(text)
        parser.close()
        return {k: plan_md.normalize(v) for k, v in legacy_html.criteria_text(parser).items()}
    return {}


def is_spec_path(rel: str) -> bool:
    return bool(re.fullmatch(r"specs/(?:completed/)?[^/]+(?:\.plan\.md|\.html)", rel))


def archived_or_converted_target(root: Path, head_sha: str, rel: str) -> tuple[str, str] | None:
    """If a spec moved to specs/completed/ or converted .html -> .plan.md, return (dest_rel, dest_text)."""
    name = Path(rel).name
    candidates: list[str] = []
    if rel.startswith("specs/") and not rel.startswith("specs/completed/"):
        if rel.endswith(plan_md.SUFFIX):
            candidates.append(f"specs/completed/{name}")
        elif rel.endswith(".html"):
            stem = name[:-5]
            candidates.extend([f"specs/{stem}{plan_md.SUFFIX}", f"specs/completed/{stem}{plan_md.SUFFIX}"])
    for dest in candidates:
        text = git_show_text(root, head_sha, dest)
        if text is not None:
            return dest, text
    return None


def _strip_fences(text: str) -> str:
    out, fence = [], ""
    for line in text.splitlines():
        m = plan_md.FENCE.match(line)
        if not fence and m:
            fence = m.group(1)
        elif fence and m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip():
            fence = ""
        elif not fence:
            out.append(line)
    return "\n".join(out)


def is_non_behavior_path(rel: str) -> bool:
    """Fail-closed eligibility for Review: none — plain docs only, never code/config/tests/instructions."""
    lower = posixpath.normpath(rel).lower()
    name, parts, suffix = Path(lower).name, lower.split("/")[:-1], Path(lower).suffix
    if suffix not in PLAIN_DOC_EXTS:
        return False
    if name in AGENT_DOC_NAMES or (name.startswith("requirements") and name.endswith(".txt")):
        return False
    if any(p in {"references", "workflows", "templates"} for p in parts):
        return False
    return True


def verify_review_receipt(pr_body: str | None, patch_id: str, head_sha: str, changed: list[str] | None = None) -> dict:
    if pr_body is None:
        return {"status": "not_checked", "patch_id": patch_id, "head": head_sha}
    matches = [m.group(1).strip() for m in REVIEW_LINE_RE.finditer(_strip_fences(pr_body))]
    if not matches:
        return {"status": "missing", "patch_id": patch_id, "head": head_sha, "reason": "no Review: line found in PR body"}
    if len(matches) > 1:
        return {"status": "invalid", "patch_id": patch_id, "head": head_sha, "reason": f"expected 1 Review: line, found {len(matches)}"}
    line = matches[0]
    if UNREVIEWED_RECEIPT_RE.match(line):
        return {"status": "unreviewed", "kind": "unreviewed", "patch_id": patch_id, "head": head_sha, "reason": f"draft/unreviewed receipt: {line}"}
    if (mn := NONE_RECEIPT_RE.match(line)):
        rec_pid = mn.group(1).lower()
        ineligible = [p for p in (changed or []) if not is_non_behavior_path(p)]
        if ineligible:
            return {
                "status": "invalid", "kind": "none", "patch_id": patch_id, "receipt_patch_id": rec_pid,
                "head": head_sha, "reason": f"non-behavior receipt not eligible for diff paths: {', '.join(ineligible[:5])}",
            }
        if rec_pid != patch_id:
            return {
                "status": "stale", "kind": "none", "patch_id": patch_id, "receipt_patch_id": rec_pid,
                "head": head_sha, "reason": f"patch-id mismatch (receipt={rec_pid}, current={patch_id})",
            }
        return {"status": "ok", "kind": "none", "patch_id": patch_id, "receipt_patch_id": rec_pid, "head": head_sha}
    if (m := APPROVED_RECEIPT_RE.match(line)):
        kind = "waived" if m.group(1).lower().startswith("waived") else "approved"
        rec_pid, rec_head = m.group(2).lower(), m.group(3).lower()
        if rec_pid != patch_id:
            return {
                "status": "stale", "kind": kind, "patch_id": patch_id, "receipt_patch_id": rec_pid,
                "head": head_sha, "receipt_head": rec_head,
                "reason": f"patch-id mismatch (receipt={rec_pid}, current={patch_id})",
            }
        rebased = not head_sha.lower().startswith(rec_head)
        return {
            "status": "ok", "kind": kind, "patch_id": patch_id, "receipt_patch_id": rec_pid,
            "head": head_sha, "receipt_head": rec_head, "rebased": rebased,
        }
    return {"status": "invalid", "patch_id": patch_id, "head": head_sha, "reason": f"unrecognized Review: line: {line}"}


def run_check(
    root: Path, base: str, head: str = "HEAD", specs: list[str] | None = None, pr_body: str | None = None,
) -> tuple[int, dict]:
    root = root.expanduser().resolve()
    if not root.is_dir():
        raise InputError(f"repo root is not a readable directory: {root}")
    base_sha = resolve_commit(root, base)
    head_sha = resolve_commit(root, head)
    mb = merge_base(root, base_sha, head_sha)
    changed = changed_files(root, mb, head_sha)
    pid = compute_patch_id(root, mb, head_sha)

    base_course_text = git_show_text(root, mb, COURSE_REL)
    tip_course_text = git_show_text(root, base_sha, COURSE_REL) if base_sha != mb else base_course_text
    head_course_text = git_show_text(root, head_sha, COURSE_REL)
    base_course = course_parser.parse_course(base_course_text) if base_course_text is not None else None
    tip_course = base_course if tip_course_text == base_course_text else (course_parser.parse_course(tip_course_text) if tip_course_text is not None else None)
    head_course = course_parser.parse_course(head_course_text) if head_course_text is not None else None

    boundaries: list[str] = []
    for c in (base_course, tip_course):
        if c is not None:
            for b in course_parser.protected_paths(c):
                if b not in boundaries:
                    boundaries.append(b)
    protected_hits = sorted(rel for rel in changed if any(course_parser.match_protected_path(rel, b) for b in boundaries))

    base_gov = course_parser.governed_view(base_course)
    head_gov = course_parser.governed_view(head_course)
    governed_changes = sorted(key for key in set(base_gov) | set(head_gov) if base_gov.get(key) != head_gov.get(key))
    if base_course_text is not None and head_course_text is None and "course_deleted" not in governed_changes:
        governed_changes.append("course_deleted")

    explicit_specs = {normalize_rel(s) for s in (specs or [])}
    target_specs = sorted(explicit_specs | {p for p in changed if is_spec_path(p)})
    criteria_changed: list[dict] = []
    bound_deletions: list[str] = []
    validation_errors: list[dict] = []

    for rel in target_specs:
        base_text = git_show_text(root, mb, rel)
        head_text = git_show_text(root, head_sha, rel)
        if rel in explicit_specs and base_text is None and head_text is None:
            raise InputError(f"explicit --spec not found in merge-base or head: {rel}")
        dest_rel, dest_text = rel, head_text
        if base_text is not None and head_text is None:
            moved = archived_or_converted_target(root, head_sha, rel)
            if moved is None:
                bound_deletions.append(rel)
                continue
            dest_rel, dest_text = moved

        if base_text is not None and dest_text is not None:
            old_ac = extract_criteria(rel, base_text)
            new_ac = extract_criteria(dest_rel, dest_text)
            for ac_id, old_val in old_ac.items():
                if ac_id not in new_ac:
                    criteria_changed.append({"spec": rel, "criterion": ac_id, "kind": "deleted", "from_text": old_val, "to_text": None})
                elif new_ac[ac_id] != old_val:
                    criteria_changed.append({"spec": rel, "criterion": ac_id, "kind": "changed", "from_text": old_val, "to_text": new_ac[ac_id]})

        if dest_text is not None and dest_rel.endswith(plan_md.SUFFIX):
            prev_plan = plan_md.parse(base_text) if (base_text is not None and rel.endswith(plan_md.SUFFIX)) else None
            diags = [d for d in plan_md.validate(plan_md.parse(dest_text), prev_plan) if d.severity == "error"]
            if diags:
                validation_errors.append({
                    "spec": dest_rel,
                    "diagnostics": [{"line": d.line, "code": d.code, "message": d.message} for d in diags],
                })

    receipt = verify_review_receipt(pr_body, pid, head_sha, changed)
    violations: list[str] = []
    if protected_hits:
        violations.append("protected_path_hits")
    if governed_changes:
        violations.append("governed_course_changes")
    if criteria_changed:
        violations.append("accepted_criteria_changed")
    if bound_deletions:
        violations.append("bound_spec_deletions")
    if validation_errors:
        violations.append("validation")
    if receipt["status"] not in ("not_checked", "ok"):
        violations.append("review_receipt")

    result = {
        "status": "ok" if not violations else "violation",
        "base": base_sha,
        "head": head_sha,
        "merge_base": mb,
        "patch_id": pid,
        "changed_paths": changed,
        "protected_path_hits": protected_hits,
        "governed_course_changes": governed_changes,
        "accepted_criteria_changed": criteria_changed,
        "bound_spec_deletions": bound_deletions,
        "validation": validation_errors,
        "review_receipt": receipt,
        "violations": violations,
    }
    return (0 if not violations else 1), result


def render_text(result: dict) -> str:
    lines = [f"spec_guard: {result['status']} (merge-base {result['merge_base'][:7]}..{result['head'][:7]}, patch-id={result['patch_id']})"]
    if result["protected_path_hits"]:
        lines.append("  protected_path_hits: " + ", ".join(result["protected_path_hits"]))
    if result["governed_course_changes"]:
        lines.append("  governed_course_changes: " + ", ".join(result["governed_course_changes"]))
    for item in result["accepted_criteria_changed"]:
        lines.append(f"  accepted_criteria_changed: {item['spec']}:{item['criterion']} ({item['kind']})")
    if result["bound_spec_deletions"]:
        lines.append("  bound_spec_deletions: " + ", ".join(result["bound_spec_deletions"]))
    for item in result["validation"]:
        codes = ", ".join(d["code"] for d in item["diagnostics"])
        lines.append(f"  validation: {item['spec']} ({codes})")
    rec = result["review_receipt"]
    if rec["status"] != "not_checked":
        detail = f" ({rec['reason']})" if rec.get("reason") else (" (rebased)" if rec.get("rebased") else "")
        lines.append(f"  review_receipt: {rec['status']}{detail}")
    return "\n".join(lines)


def read_pr_body(raw: str | None) -> str | None:
    if raw is None:
        return None
    if raw == "-":
        return sys.stdin.read()
    path = Path(raw)
    if not path.is_file():
        raise InputError(f"PR body file not found: {raw}")
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise InputError(f"cannot read PR body {raw}: {exc}") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p_pid = sub.add_parser("patch-id", help="print verbatim patch-id for merge-base(base, head)..head")
    p_pid.add_argument("--base", required=True, help="base commit or ref")
    p_pid.add_argument("--head", default="HEAD", help="head commit or ref (default: HEAD)")
    p_pid.add_argument("--repo-root", type=Path, default=Path("."), help="repository root")

    p_chk = sub.add_parser("check", help="stateless guard check against merge-base(base, head)")
    p_chk.add_argument("--base", required=True, help="base commit or ref")
    p_chk.add_argument("--head", default="HEAD", help="head commit or ref (default: HEAD)")
    p_chk.add_argument("--spec", action="append", default=[], help="bound spec path (repeatable)")
    p_chk.add_argument("--pr-body", help="path to PR body text file, or '-' for stdin")
    p_chk.add_argument("--repo-root", type=Path, default=Path("."), help="repository root")
    p_chk.add_argument("--json", action="store_true", dest="json_output", help="print JSON output")

    args = parser.parse_args(argv)
    try:
        root = args.repo_root.expanduser().resolve()
        if not root.is_dir():
            raise InputError(f"repo root is not a readable directory: {root}")
        if args.command == "patch-id":
            mb = merge_base(root, resolve_commit(root, args.base), resolve_commit(root, args.head))
            print(compute_patch_id(root, mb, resolve_commit(root, args.head)))
            return 0
        code, result = run_check(root, args.base, args.head, args.spec, read_pr_body(args.pr_body))
    except InputError as exc:
        print(f"spec_guard: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2) if args.json_output else render_text(result))
    return code


if __name__ == "__main__":
    raise SystemExit(main())

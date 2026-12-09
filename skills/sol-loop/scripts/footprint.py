#!/usr/bin/env python3
"""Compute a deterministic diff footprint and complexity tripwires against a git base.

Reports added/deleted/net lines, changed and new files, added runtime dependencies in common
manifests, touched code files crossing or growing past a line threshold (default 1000), and
added simplicity:/ponytail: shortcut comments. Exit 0 on success (including triggered tripwires),
2 on bad input or git failure. Standard library only; Python 3.9+.
"""

from __future__ import annotations

import argparse
import html
import importlib.util
import json
import posixpath
import re
import subprocess
import sys
from pathlib import Path

try:
    import tomllib  # type: ignore[import-not-found]
except ModuleNotFoundError:  # Python 3.9-3.10
    tomllib = None

TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "drift-card.html"
PLANF3_SCRIPTS = Path(__file__).resolve().parents[2] / "planf3" / "scripts"
COURSE_PARSER_PATH = PLANF3_SCRIPTS / "course_parser.py"
PLAN_PARSER_PATH = PLANF3_SCRIPTS / "plan.py"
FILES_LINE_RE = re.compile(r"^\s*-\s+Files:\s*(.*)$")
CODE_SPAN_RE = re.compile(r"`([^`]+)`")
HEADER_COURSE_FIT_RE = re.compile(r"^\s*-\s+Course fit:\s*(.*)$", re.I)
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")

LOCKFILES = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "bun.lock",
    "bun.lockb",
    "cargo.lock",
    "poetry.lock",
    "uv.lock",
    "pdm.lock",
    "pipfile.lock",
    "go.sum",
    "gemfile.lock",
    "package.resolved",
    "composer.lock",
}
SHORTCUT_RE = re.compile(r"^\s*(?:#|//|--|/\*|<!--)\s*(simplicity|ponytail):\s*(.*)$", re.I)
HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
DEP_NAME_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")
TOML_SECTION_RE = re.compile(r"^\s*\[([^\]]+)\]\s*(?:#.*)?$")
TOML_KEY_RE = re.compile(r'^\s*(?:"([^"]+)"|\'([^\']+)\'|([A-Za-z0-9_.-]+))\s*=')
TRIGGER_WORD_RE = re.compile(r"\S.*\b(?:when|if|until|once)\b\s+\S", re.I)


class InputError(Exception):
    """Bad CLI input, unreadable repo root, or git failure."""


def run_git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            check=False,
        )
    except OSError as exc:
        raise InputError(f"cannot run git: {exc}") from exc
    if check and proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace").strip()
        raise InputError(f"git {' '.join(args[:3])} failed: {err or proc.returncode}")
    return proc


def is_binary_bytes(raw: bytes) -> bool:
    return b"\x00" in raw[:8192]


def skip_size_check(rel_path: str) -> bool:
    lower = rel_path.lower()
    name = Path(lower).name
    if name in LOCKFILES or ".min." in name:
        return True
    if lower.startswith("specs/") and lower.endswith(".plan.md"):
        return True
    return False


def base_blob(root: Path, base: str, rel_path: str) -> bytes | None:
    proc = run_git(root, "show", f"{base}:{rel_path}", check=False)
    return proc.stdout if proc.returncode == 0 else None


def count_text_lines(raw: bytes) -> int | None:
    if is_binary_bytes(raw):
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return len(text.splitlines())


def has_upgrade_trigger(body: str) -> bool:
    cleaned = re.sub(r"(?:\*/|-->)\s*$", "", body).strip()
    for sep in (";", ","):
        if sep in cleaned:
            left, right = cleaned.split(sep, 1)
            if len(re.findall(r"[A-Za-z0-9]", left)) >= 2 and len(re.findall(r"[A-Za-z0-9]", right)) >= 2:
                return True
    return bool(TRIGGER_WORD_RE.search(cleaned))


def normalize_py_pkg(spec: str) -> str | None:
    match = DEP_NAME_RE.match(spec.strip().strip("\"'"))
    return match.group(1).lower().replace("_", "-") if match else None


def split_closing_bracket(text: str) -> tuple[str, bool]:
    quote = ""
    for idx, ch in enumerate(text):
        if quote:
            if ch == quote:
                quote = ""
        elif ch in ("'", '"'):
            quote = ch
        elif ch == "]":
            return text[:idx], True
    return text, False


def parse_toml_fallback(text: str) -> tuple[set[str], set[str], set[str]]:
    """Minimal Python 3.9/3.10 fallback for pyproject.toml and Cargo.toml runtime dependencies."""
    project_deps: set[str] = set()
    poetry_deps: set[str] = set()
    cargo_deps: set[str] = set()
    section = ""
    in_project_list = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        sec = TOML_SECTION_RE.match(line)
        if sec:
            section = sec.group(1).strip()
            in_project_list = False
            continue
        if section == "project":
            if re.match(r"^dependencies\s*=\s*\[", line):
                in_project_list = True
                rest = line.split("[", 1)[1]
            elif in_project_list:
                rest = line
            else:
                continue
            rest, closed = split_closing_bracket(rest)
            if closed:
                in_project_list = False
            for quoted in re.findall(r'"([^"]+)"|\'([^\']+)\'', rest):
                pkg = normalize_py_pkg(quoted[0] or quoted[1])
                if pkg:
                    project_deps.add(pkg)
        elif section == "tool.poetry.dependencies":
            key_m = TOML_KEY_RE.match(line)
            if key_m:
                name = (key_m.group(1) or key_m.group(2) or key_m.group(3)).lower().replace("_", "-")
                if name != "python":
                    poetry_deps.add(name)
        elif section == "dependencies":
            key_m = TOML_KEY_RE.match(line)
            if key_m:
                cargo_deps.add((key_m.group(1) or key_m.group(2) or key_m.group(3)).lower())
    return project_deps, poetry_deps, cargo_deps


def parse_manifest_deps(rel_path: str, text: str) -> set[str]:
    name = Path(rel_path).name.lower()
    if name == "package.json":
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return set()
        deps = data.get("dependencies") if isinstance(data, dict) else None
        return set(deps.keys()) if isinstance(deps, dict) else set()

    if name == "pyproject.toml":
        if tomllib is not None:
            try:
                data = tomllib.loads(text)
            except Exception:
                return set()
            found: set[str] = set()
            proj = data.get("project")
            if isinstance(proj, dict) and isinstance(proj.get("dependencies"), list):
                for item in proj["dependencies"]:
                    if isinstance(item, str):
                        pkg = normalize_py_pkg(item)
                        if pkg:
                            found.add(pkg)
            poetry = data.get("tool", {}).get("poetry", {}).get("dependencies") if isinstance(data.get("tool"), dict) else None
            if isinstance(poetry, dict):
                for key in poetry:
                    norm = str(key).lower().replace("_", "-")
                    if norm != "python":
                        found.add(norm)
            return found
        project_deps, poetry_deps, _ = parse_toml_fallback(text)
        return project_deps | poetry_deps

    if name.startswith("requirements") and name.endswith(".txt"):
        found = set()
        for raw in text.splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line or line.startswith("-"):
                continue
            pkg = normalize_py_pkg(line)
            if pkg:
                found.add(pkg)
        return found

    if name == "cargo.toml":
        if tomllib is not None:
            try:
                data = tomllib.loads(text)
            except Exception:
                return set()
            deps = data.get("dependencies") if isinstance(data, dict) else None
            return {str(k).lower() for k in deps} if isinstance(deps, dict) else set()
        _, _, cargo_deps = parse_toml_fallback(text)
        return cargo_deps

    if name == "go.mod":
        found = set()
        in_block = False
        for raw in text.splitlines():
            if "// indirect" in raw:
                continue
            line = raw.split("//", 1)[0].strip()
            if not line:
                continue
            tokens = line.split()
            if in_block:
                if tokens[0] == ")":
                    in_block = False
                    continue
                found.add(tokens[0])
            elif tokens[0] == "require":
                if len(tokens) == 1 or tokens[1] == "(":
                    in_block = True
                    continue
                found.add(tokens[1])
            elif tokens[0] == "require(":
                in_block = True
                continue
        return found

    return set()


def is_manifest(rel_path: str) -> bool:
    name = Path(rel_path).name.lower()
    return (
        name in {"package.json", "pyproject.toml", "cargo.toml", "go.mod"}
        or (name.startswith("requirements") and name.endswith(".txt"))
    )


def scan_shortcuts_in_diff(root: Path, base: str, rel_path: str, is_untracked: bool) -> list[dict]:
    found: list[dict] = []
    if is_untracked:
        full = root / rel_path
        if not full.is_file():
            return found
        raw = full.read_bytes()
        if is_binary_bytes(raw):
            return found
        try:
            lines = raw.decode("utf-8").splitlines()
        except UnicodeDecodeError:
            return found
        for idx, line in enumerate(lines, 1):
            match = SHORTCUT_RE.match(line)
            if match:
                body = match.group(2).strip()
                found.append({
                    "file": rel_path,
                    "line": idx,
                    "marker": match.group(1).lower(),
                    "text": body,
                    "has_trigger": has_upgrade_trigger(body),
                })
        return found

    proc = run_git(root, "diff", "-U0", "--no-renames", base, "--", rel_path)
    text = proc.stdout.decode("utf-8", errors="replace")
    cur_line = 0
    in_hunk = False
    for raw_line in text.splitlines():
        if raw_line.startswith("diff --git "):
            in_hunk = False
            continue
        hunk = HUNK_RE.match(raw_line)
        if hunk:
            cur_line = int(hunk.group(1))
            in_hunk = True
            continue
        if not in_hunk:
            continue
        if raw_line.startswith("+"):
            content = raw_line[1:]
            match = SHORTCUT_RE.match(content)
            if match:
                body = match.group(2).strip()
                found.append({
                    "file": rel_path,
                    "line": cur_line,
                    "marker": match.group(1).lower(),
                    "text": body,
                    "has_trigger": has_upgrade_trigger(body),
                })
            cur_line += 1
    return found


def load_sibling_module(mod_name: str, module_path: Path):
    """Lazily load a sibling skill script when present without mutating sys.path."""
    if not module_path.is_file():
        return None
    cached = sys.modules.get(mod_name)
    if cached is not None:
        return cached
    spec = importlib.util.spec_from_file_location(mod_name, module_path)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(spec.name, None)
        return None
    return module


def load_course_parser(parser_path: Path = COURSE_PARSER_PATH):
    """Lazily load sibling planf3/scripts/course_parser.py when installed alongside sol-loop."""
    return load_sibling_module("_sol_loop_course_parser", parser_path)


def top_level_areas(file_stats: dict[str, tuple[int, int]]) -> list[dict]:
    buckets: dict[str, dict] = {}
    for rel, (add_n, del_n) in file_stats.items():
        name = f"{rel.split('/', 1)[0]}/" if "/" in rel else "(root)"
        row = buckets.setdefault(name, {"area": name, "added": 0, "deleted": 0, "files": 0})
        row["added"] += add_n
        row["deleted"] += del_n
        row["files"] += 1
    return sorted(buckets.values(), key=lambda r: (-(r["added"] + r["deleted"]), r["area"]))


def compute_course_context(
    root: Path,
    file_stats: dict[str, tuple[int, int]],
    parser_path: Path = COURSE_PARSER_PATH,
) -> tuple[dict | None, list[dict]]:
    course_file = root / "specs" / "COURSE.md"
    if not course_file.is_file():
        return None, top_level_areas(file_stats)
    course_parser = load_course_parser(parser_path)
    if course_parser is None:
        return None, top_level_areas(file_stats)
    try:
        text = course_file.read_text(encoding="utf-8")
        course = course_parser.parse_course(text, repo_root=root)
    except Exception:
        return None, top_level_areas(file_stats)
    area_defs: list[tuple[str, list[str]]] = []
    for row in course.area_map:
        norms = []
        for token in row.get("paths", []):
            norm = course_parser.repo_relative(token)
            if norm:
                norms.append(norm.rstrip("/"))
        if norms:
            area_defs.append((row["area"], norms))

    buckets: dict[str, dict] = {}
    unmapped: list[str] = []
    for rel, (add_n, del_n) in file_stats.items():
        matched_area = None
        for area_name, norms in area_defs:
            if any(rel == n or rel.startswith(f"{n}/") for n in norms):
                matched_area = area_name
                break
        if matched_area is None:
            unmapped.append(rel)
            continue
        row = buckets.setdefault(matched_area, {"area": matched_area, "added": 0, "deleted": 0, "files": 0})
        row["added"] += add_n
        row["deleted"] += del_n
        row["files"] += 1

    boundaries = course_parser.protected_paths(course)
    protected_hits = sorted(
        rel for rel in file_stats
        if any(course_parser.match_protected_path(rel, b) for b in boundaries)
    )
    areas = sorted(buckets.values(), key=lambda r: (-(r["added"] + r["deleted"]), r["area"]))
    course_info = {
        "north_star": course.accepted.get("north_star"),
        "areas": areas,
        "unmapped_files": sorted(unmapped),
        "protected_hits": protected_hits,
    }
    return course_info, (areas if area_defs else top_level_areas(file_stats))


def compute_plan_drift(
    root: Path,
    plan_path: Path,
    touched: list[str],
    plan_parser_path: Path = PLAN_PARSER_PATH,
) -> dict:
    resolved = plan_path if plan_path.is_absolute() else (root / plan_path)
    if not resolved.is_file():
        raise InputError(f"plan file not found: {plan_path}")
    try:
        text = resolved.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise InputError(f"cannot read plan {plan_path}: {exc}") from exc

    declared: set[str] = set()
    plan_course_fit: str | None = None
    parsed = None
    plan_mod = load_sibling_module("_sol_loop_plan_parser", plan_parser_path)
    if plan_mod is not None:
        try:
            parsed = plan_mod.parse(text)
        except Exception:
            parsed = None
    if parsed is not None:
        cf_entry = parsed.header.get("course fit")
        if cf_entry and cf_entry[0].strip():
            plan_course_fit = cf_entry[0].strip()
        for task in parsed.tasks:
            for token in CODE_SPAN_RE.findall(task.files):
                if any(ch in token for ch in "*<>{}~") or token.startswith("/"):
                    continue
                declared.add(posixpath.normpath(token))
    else:
        in_phase = False
        in_files = False
        fence = ""
        for line in text.splitlines():
            fm = FENCE_RE.match(line)
            if fm:
                marker = fm.group(1)
                if not fence:
                    fence = marker
                elif marker[0] == fence[0] and len(marker) >= len(fence):
                    fence = ""
                in_files = False
                continue
            if fence:
                continue
            if line.startswith("## "):
                in_phase = line.startswith("## Phase ")
                in_files = False
                continue
            if plan_course_fit is None:
                cf = HEADER_COURSE_FIT_RE.match(line)
                if cf and cf.group(1).strip():
                    plan_course_fit = cf.group(1).strip()
            if not in_phase:
                continue
            m = FILES_LINE_RE.match(line)
            if m:
                in_files = True
                target = m.group(1)
            elif in_files and line[:1] in (" ", "\t") and line.strip() and not line.lstrip().startswith("- "):
                target = line
            else:
                in_files = False
                continue
            for token in CODE_SPAN_RE.findall(target):
                if any(ch in token for ch in "*<>{}~") or token.startswith("/"):
                    continue
                declared.add(posixpath.normpath(token))

    try:
        plan_rel = resolved.resolve().relative_to(root).as_posix()
    except ValueError:
        plan_rel = str(plan_path)
    unplanned = sorted(rel for rel in touched if rel != plan_rel and rel not in declared)
    return {
        "plan": plan_rel,
        "declared_count": len(declared),
        "unplanned_files": unplanned,
        "course_fit": plan_course_fit,
    }


def parse_reviewers(raw_items: list[str] | None) -> list[dict]:
    parsed: list[dict] = []
    for raw in raw_items or []:
        parts = [p.strip() for p in raw.split("|", 2)]
        if len(parts) == 1:
            parsed.append({"model": parts[0], "verdict": "REVIEWED", "drift": "ok"})
        elif len(parts) == 2:
            parsed.append({"model": parts[0], "verdict": parts[1], "drift": "ok"})
        else:
            parsed.append({"model": parts[0], "verdict": parts[1], "drift": parts[2]})
    return parsed


def overall_status(result: dict, reviewers: list[dict]) -> str:
    has_drift_warn = any(r["drift"].lower().startswith("warn") for r in reviewers)
    has_pause = any(t.get("pause") for t in result.get("tripwires", []))
    has_protected = bool((result.get("course") or {}).get("protected_hits"))
    if has_drift_warn or has_pause or has_protected:
        return "warn"
    has_unplanned = bool((result.get("plan_drift") or {}).get("unplanned_files"))
    if result.get("tripwires") or has_unplanned:
        return "caution"
    return "ok"


def render_markdown(
    result: dict,
    reviewers: list[dict] | None = None,
    course_fit: str | None = None,
    fixes: str | None = None,
) -> str:
    revs = reviewers or []
    status = overall_status(result, revs)
    areas = result.get("areas") or []
    trips = result.get("tripwires") or []
    course = result.get("course")
    plan_drift = result.get("plan_drift")

    area_word = "area" if len(areas) == 1 else "areas"
    trip_word = "tripwire" if len(trips) == 1 else "tripwires"
    summary = f"Architecture &amp; Course Drift: {status} · {len(areas)} {area_word} · {len(trips)} {trip_word}"

    md_esc = lambda s: html.escape(str(s), quote=False)

    def code_span(s: object) -> str:
        t = str(s).replace("\r", "\\r").replace("\n", "\\n").replace("`", "'")
        return f"`{t}`"
    fit_text = course_fit or (plan_drift.get("course_fit") if plan_drift else None)
    if not fit_text:
        if course and course.get("north_star"):
            fit_text = f"North Star: {course['north_star']}"
        else:
            fit_text = "no specs/COURSE.md in repo"
    fit_text = md_esc(fit_text)
    if course:
        hits = course.get("protected_hits") or []
        prot_note = f"Protected Boundary hits: {', '.join(code_span(h) for h in hits)}" if hits else "0 Protected Boundary hits"
        fit_line = f"- **Course fit:** {fit_text} ({prot_note})"
    else:
        fit_line = f"- **Course fit:** {fit_text}"

    if areas:
        area_parts = [f"{code_span(a['area'])} (+{a['added']}/-{a['deleted']})" for a in areas]
        areas_text = ", ".join(area_parts)
    else:
        areas_text = "none"
    if course is not None:
        unmapped = course.get("unmapped_files") or []
        areas_text += f"; unmapped: {', '.join(code_span(u) for u in unmapped) if unmapped else 'none'}"
    area_line = f"- **Areas touched:** {areas_text}"

    lines = [f"<details>", f"<summary>{summary}</summary>", "", fit_line, area_line]
    if plan_drift is not None:
        unplanned = plan_drift.get("unplanned_files") or []
        if unplanned:
            plan_text = f"unplanned files vs {code_span(plan_drift['plan'])}: {', '.join(code_span(u) for u in unplanned)}"
        else:
            plan_text = f"all touched files declared in {code_span(plan_drift['plan'])}"
        lines.append(f"- **Plan vs. actual:** {plan_text}")

    dep_count = len(result.get("new_deps") or [])
    over_count = len(result.get("oversized_files") or [])
    sc_count = len(result.get("shortcuts") or [])
    no_trig = sum(1 for s in (result.get("shortcuts") or []) if not s.get("has_trigger"))
    sc_note = f"{sc_count} `simplicity:`/`ponytail:` markers" + (f" ({no_trig} missing trigger)" if no_trig else "")
    lines.append(f"- **Structure & shortcuts:** {dep_count} new deps, {over_count} files >1k lines, {sc_note}")

    if revs:
        rev_parts = [f"{code_span(r['model'])} ({md_esc(r['verdict'])}): {md_esc(r['drift'])}" for r in revs]
        rev_line = "- **Reviewers:** " + "; ".join(rev_parts)
        if fixes:
            rev_line += f"; {md_esc(fixes)}"
        lines.append(rev_line)
    elif fixes:
        lines.append(f"- **Review fixes:** {md_esc(fixes)}")

    lines.append("</details>")
    return "\n".join(lines)


def render_t3_html(
    result: dict,
    reviewers: list[dict] | None = None,
    course_fit: str | None = None,
    fixes: str | None = None,
    template_path: Path = TEMPLATE,
) -> str:
    if not template_path.is_file():
        raise InputError(f"drift-card template missing: {template_path}")
    esc = lambda s: html.escape(str(s), quote=True)
    revs = reviewers or []
    status = overall_status(result, revs)
    pill_label = {"ok": "DRIFT OK", "caution": "CAUTION", "warn": "DRIFT WARN"}[status]
    net = result["net"]
    net_str = f"+{net}" if net > 0 else str(net)
    areas = result.get("areas") or []
    course = result.get("course")
    plan_drift = result.get("plan_drift")
    trips = result.get("tripwires") or []
    shortcuts = result.get("shortcuts") or []

    # 1. Summary & Metrics box
    metrics_html = (
        f'<div class="box"><div class="head">'
        f'<span class="pill pill-{status}">{pill_label}</span>'
        f'<span class="mono">base {esc(result["base"][:7])}</span></div>'
        f'<div class="metrics">'
        f'<div class="m"><b>+{result["added"]}/-{result["deleted"]}</b><span>net {esc(net_str)} lines</span></div>'
        f'<div class="m"><b>{result["files_changed"]}</b><span>files ({len(result["new_files"])} new)</span></div>'
        f'<div class="m"><b>{len(result["new_deps"])}</b><span>new runtime deps</span></div>'
        f'<div class="m"><b>{len(trips)}</b><span>tripwires</span></div>'
        f'</div></div>'
    )

    # 2. Course & Plan alignment box
    fit_text = course_fit or (plan_drift.get("course_fit") if plan_drift else None)
    if not fit_text:
        fit_text = (course or {}).get("north_star") or "No specs/COURSE.md in repository"
    kv_rows = [f"<dt>Course fit</dt><dd>{esc(fit_text)}</dd>"]
    if course is not None:
        hits = course.get("protected_hits") or []
        kv_rows.append(
            f"<dt>Protected</dt><dd>{esc(', '.join(hits)) if hits else '0 boundary hits'}</dd>"
        )
    if plan_drift is not None:
        unplanned = plan_drift.get("unplanned_files") or []
        if unplanned:
            kv_rows.append(f"<dt>Plan drift</dt><dd>Unplanned: {esc(', '.join(unplanned))}</dd>")
        else:
            kv_rows.append(f"<dt>Plan drift</dt><dd>All touched files declared in {esc(plan_drift['plan'])}</dd>")
    align_html = f'<div class="box"><div class="sec-title">Course &amp; Plan Alignment</div><dl class="kv">{"".join(kv_rows)}</dl></div>'

    # 3. Area Impact bars box
    max_churn = max(((a["added"] + a["deleted"]) for a in areas), default=1) or 1
    area_rows = []
    for a in areas:
        churn = a["added"] + a["deleted"]
        pct = max(4, round(100 * churn / max_churn)) if churn else 4
        fword = "file" if a["files"] == 1 else "files"
        area_rows.append(
            f'<div class="area-row">'
            f'<span class="area-name" title="{esc(a["area"])}">{esc(a["area"])}</span>'
            f'<div class="bar-track"><div class="bar-fill" style="width:{pct}%"></div></div>'
            f'<span class="mono">+{a["added"]}/-{a["deleted"]} ({a["files"]} {fword})</span>'
            f'</div>'
        )
    if not area_rows:
        empty_msg = "No mapped areas touched." if result["files_changed"] > 0 else "No files changed."
        area_rows.append(f'<span class="muted">{empty_msg}</span>')
    unmapped_html = ""
    if course is not None and course.get("unmapped_files"):
        chips = "".join(f'<span class="chip">{esc(u)}</span>' for u in course["unmapped_files"])
        unmapped_html = f'<div class="chips"><span class="muted">Unmapped:</span>{chips}</div>'
    area_title = "Course Area Impact" if course is not None else "Directory Impact (no specs/COURSE.md)"
    areas_html = f'<div class="box"><div class="sec-title">{area_title}</div><div class="areas">{"".join(area_rows)}</div>{unmapped_html}</div>'

    # 4. Tripwires & Shortcuts box
    trip_chips = []
    for t in trips:
        cls = "chip-warn" if t.get("pause") else "chip-caution"
        trip_chips.append(f'<span class="chip {cls}">{esc(t["label"])}</span>')
    for s in shortcuts:
        if s.get("has_trigger"):
            trip_chips.append(f'<span class="chip">{esc(s["marker"])}({esc(s["file"])}:{s["line"]})</span>')
    trips_body = f'<div class="chips">{"".join(trip_chips)}</div>' if trip_chips else '<span class="muted">No tripwires or shortcut markers triggered.</span>'
    trips_html = f'<div class="box"><div class="sec-title">Tripwires &amp; Shortcuts</div>{trips_body}</div>'

    # 5. Reviewers box
    rev_rows = []
    for r in revs:
        r_cls = "pill-warn" if r["drift"].lower().startswith("warn") else ("pill-caution" if r["verdict"].upper() == "CHANGES" else "pill-ok")
        rev_rows.append(
            f'<div class="rev">'
            f'<span class="rev-model">{esc(r["model"])}</span>'
            f'<span class="pill {r_cls}">{esc(r["verdict"])}</span>'
            f'<span class="rev-note">{esc(r["drift"])}</span>'
            f'</div>'
        )
    if fixes:
        rev_rows.append(f'<div class="rev"><span class="muted">Fixes: {esc(fixes)}</span></div>')
    revs_body = f'<div class="revs">{"".join(rev_rows)}</div>' if rev_rows else '<span class="muted">No reviewer verdicts supplied.</span>'
    revs_html = f'<div class="box"><div class="sec-title">Independent Reviewers</div>{revs_body}</div>'

    tpl = template_path.read_text(encoding="utf-8")
    return tpl.replace("{{title}}", f"Architecture & Course Drift ({pill_label})").replace(
        "{{body}}", "\n".join([metrics_html, align_html, areas_html, trips_html, revs_html])
    )


def compute_footprint(
    root: Path,
    base: str,
    paths: list[str] | None = None,
    max_lines: int = 1000,
    plan_path: Path | None = None,
) -> dict:
    root = root.expanduser().resolve()
    if not root.is_dir():
        raise InputError(f"repo root is not a readable directory: {root}")
    if max_lines < 0:
        raise InputError("--max-lines must be >= 0")

    base_sha = run_git(root, "rev-parse", "--verify", f"{base}^{{commit}}").stdout.decode("utf-8").strip()
    pathspec = ["--", *paths] if paths else []

    numstat_raw = run_git(root, "diff", "--numstat", "--no-renames", "-z", base_sha, *pathspec).stdout
    added = 0
    deleted = 0
    touched: list[str] = []
    seen: set[str] = set()
    file_stats: dict[str, tuple[int, int]] = {}

    for token in numstat_raw.split(b"\x00"):
        if not token:
            continue
        parts = token.decode("utf-8", errors="surrogateescape").split("\t", 2)
        if len(parts) != 3:
            continue
        add_s, del_s, rel = parts
        a_n = int(add_s) if add_s.isdigit() else 0
        d_n = int(del_s) if del_s.isdigit() else 0
        added += a_n
        deleted += d_n
        file_stats[rel] = (a_n, d_n)
        if rel not in seen:
            seen.add(rel)
            touched.append(rel)

    added_status_raw = run_git(
        root, "diff", "--name-status", "--diff-filter=A", "--no-renames", "-z", base_sha, *pathspec
    ).stdout
    status_tokens = [t.decode("utf-8", errors="surrogateescape") for t in added_status_raw.split(b"\x00") if t]
    new_files_set: set[str] = set()
    for idx in range(0, len(status_tokens) - 1, 2):
        if status_tokens[idx].startswith("A"):
            new_files_set.add(status_tokens[idx + 1])

    untracked_raw = run_git(root, "ls-files", "--others", "--exclude-standard", "-z", *pathspec).stdout
    untracked_set: set[str] = set()
    for token in untracked_raw.split(b"\x00"):
        if not token:
            continue
        rel = token.decode("utf-8", errors="surrogateescape")
        full = root / rel
        if not full.is_file():
            continue
        untracked_set.add(rel)
        new_files_set.add(rel)
        if rel not in seen:
            seen.add(rel)
            touched.append(rel)
            lines = count_text_lines(full.read_bytes())
            if lines is not None:
                added += lines
                file_stats[rel] = (lines, 0)
            else:
                file_stats[rel] = (0, 0)

    touched.sort()
    new_files = sorted(new_files_set)
    net = added - deleted

    oversized: list[dict] = []
    new_deps: list[dict] = []
    shortcuts: list[dict] = []

    for rel in touched:
        full = root / rel
        if max_lines > 0 and full.is_file() and not skip_size_check(rel):
            after = count_text_lines(full.read_bytes())
            if after is not None and after > max_lines:
                old_raw = base_blob(root, base_sha, rel)
                before = count_text_lines(old_raw) if old_raw is not None else 0
                before = 0 if before is None else before
                if before <= max_lines:
                    oversized.append({"file": rel, "before": before, "after": after, "kind": "crossed"})
                elif after > before:
                    oversized.append({"file": rel, "before": before, "after": after, "kind": "grew"})

        if is_manifest(rel) and full.is_file():
            try:
                head_text = full.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                head_text = ""
            old_raw = base_blob(root, base_sha, rel)
            base_text = old_raw.decode("utf-8", errors="replace") if old_raw is not None else ""
            added_pkgs = sorted(parse_manifest_deps(rel, head_text) - parse_manifest_deps(rel, base_text))
            for pkg in added_pkgs:
                new_deps.append({"manifest": rel, "name": pkg})

        if full.is_file() and not skip_size_check(rel):
            shortcuts.extend(scan_shortcuts_in_diff(root, base_sha, rel, rel in untracked_set))

    size_tag = f"over-{max_lines}"
    tripwires: list[dict] = []
    for dep in new_deps:
        tripwires.append({"kind": "new-dep", "pause": True, "detail": f"{dep['name']} ({dep['manifest']})",
                          "label": f"new-dep({dep['name']})"})
    for item in oversized:
        tripwires.append({"kind": size_tag, "pause": False,
                          "detail": f"{item['file']}: {item['before']}->{item['after']}",
                          "label": f"{size_tag}({item['file']}: {item['before']}->{item['after']})"})
    for sc in shortcuts:
        if not sc["has_trigger"]:
            tripwires.append({"kind": "shortcut-no-trigger", "pause": False,
                              "detail": f"{sc['file']}:{sc['line']}",
                              "label": f"shortcut-no-trigger({sc['file']}:{sc['line']})"})

    net_str = f"+{net}" if net > 0 else str(net)
    file_word = "file" if len(touched) == 1 else "files"
    if not new_deps:
        dep_str = "0 new deps"
    else:
        dep_word = "dep" if len(new_deps) == 1 else "deps"
        dep_names = ", ".join(d["name"] for d in new_deps)
        dep_str = f"+{len(new_deps)} {dep_word} ({dep_names})"
    trip_str = ", ".join(t["label"] for t in tripwires) if tripwires else "none"
    line = (
        f"Footprint: +{added}/-{deleted} (net {net_str}), "
        f"{len(touched)} {file_word} ({len(new_files)} new), {dep_str}; tripwires: {trip_str}"
    )

    course_info, areas = compute_course_context(root, file_stats)
    plan_drift = compute_plan_drift(root, plan_path, touched) if plan_path is not None else None

    return {
        "base": base_sha,
        "added": added,
        "deleted": deleted,
        "net": net,
        "files_changed": len(touched),
        "new_files": new_files,
        "new_deps": new_deps,
        "oversized_files": oversized,
        "shortcuts": shortcuts,
        "tripwires": tripwires,
        "areas": areas,
        "course": course_info,
        "plan_drift": plan_drift,
        "line": line,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", required=True, help="git base commit or ref to compare against")
    parser.add_argument("--repo-root", type=Path, default=Path("."), help="repository root (default: current directory)")
    parser.add_argument("--paths", nargs="*", help="optional repo-relative paths to scope the diff")
    parser.add_argument("--max-lines", type=int, default=1000, help="file line threshold (default: 1000; 0 disables)")
    parser.add_argument("--plan", type=Path, help="optional planf3 .plan.md file to check for unplanned files")
    parser.add_argument("--reviewer", action="append", default=[], help='repeatable "model|verdict|drift" entry')
    parser.add_argument("--course-fit", help="short course/milestone alignment note for drift summary")
    parser.add_argument("--fixes", help="short summary of review findings fixed or deferred")
    parser.add_argument("--markdown", action="store_true", help="print collapsible <details> Markdown drift summary")
    parser.add_argument("--render-t3", type=Path, help="write self-contained T3 Code HTML Drift Card to path")
    parser.add_argument("--json", action="store_true", dest="json_output", help="print structured JSON")
    args = parser.parse_args(argv)
    try:
        result = compute_footprint(args.repo_root, args.base, args.paths, args.max_lines, plan_path=args.plan)
        revs = parse_reviewers(args.reviewer)
        if args.render_t3 is not None:
            rendered = render_t3_html(result, revs, args.course_fit, args.fixes)
            out_path = args.render_t3.expanduser()
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(rendered, encoding="utf-8")
            result["rendered_html"] = str(out_path)
    except InputError as exc:
        print(f"footprint: {exc}", file=sys.stderr)
        return 2
    if args.json_output:
        print(json.dumps(result, indent=2))
    elif args.markdown:
        print(render_markdown(result, revs, args.course_fit, args.fixes))
    elif args.render_t3 is not None:
        print(str(args.render_t3.expanduser()))
    else:
        print(result["line"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Compute a deterministic diff footprint and complexity tripwires against a git base.

Reports added/deleted/net lines, changed and new files, added runtime dependencies in common
manifests, touched code files crossing or growing past a line threshold (default 1000), and
added simplicity:/ponytail: shortcut comments. Exit 0 on success (including triggered tripwires),
2 on bad input or git failure. Standard library only; Python 3.9+.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

try:
    import tomllib  # type: ignore[import-not-found]
except ModuleNotFoundError:  # Python 3.9-3.10
    tomllib = None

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


def compute_footprint(root: Path, base: str, paths: list[str] | None = None, max_lines: int = 1000) -> dict:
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

    for token in numstat_raw.split(b"\x00"):
        if not token:
            continue
        parts = token.decode("utf-8", errors="surrogateescape").split("\t", 2)
        if len(parts) != 3:
            continue
        add_s, del_s, rel = parts
        if add_s.isdigit():
            added += int(add_s)
        if del_s.isdigit():
            deleted += int(del_s)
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
        "line": line,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", required=True, help="git base commit or ref to compare against")
    parser.add_argument("--repo-root", type=Path, default=Path("."), help="repository root (default: current directory)")
    parser.add_argument("--paths", nargs="*", help="optional repo-relative paths to scope the diff")
    parser.add_argument("--max-lines", type=int, default=1000, help="file line threshold (default: 1000; 0 disables)")
    parser.add_argument("--json", action="store_true", dest="json_output", help="print structured JSON")
    args = parser.parse_args(argv)
    try:
        result = compute_footprint(args.repo_root, args.base, args.paths, args.max_lines)
    except InputError as exc:
        print(f"footprint: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2) if args.json_output else result["line"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Compute a deterministic diff footprint and complexity tripwires against a git base.

Reports added/deleted/net lines, changed and new files, added runtime dependencies in common
manifests, touched code files crossing or growing past a line threshold (default 1000), and
added simplicity:/ponytail: shortcut comments. Exit 0 on success (including triggered tripwires),
2 on bad input or git failure. Standard library only; Python 3.9+.
"""

from __future__ import annotations

import argparse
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

RENDER_PATH = Path(__file__).resolve().with_name("footprint_render.py")
PLANF3_SCRIPTS = Path(__file__).resolve().parents[2] / "planf3" / "scripts"
COURSE_PARSER_PATH = PLANF3_SCRIPTS / "course_parser.py"
PLAN_PARSER_PATH = PLANF3_SCRIPTS / "plan.py"
FILES_LINE_RE = re.compile(r"^\s*-\s+Files:\s*(.*)$")
CODE_SPAN_RE = re.compile(r"`([^`]+)`")
HEADER_COURSE_FIT_RE = re.compile(r"^\s*-\s+Course fit:\s*(.*)$", re.I)
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")

MAX_LOCKFILE_PKGS = 25
MAX_OVERSIZED_GROWTH = 150
LOCKFILES = {
    "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb",
    "cargo.lock", "poetry.lock", "uv.lock", "pdm.lock", "pipfile.lock",
    "go.sum", "gemfile.lock", "package.resolved", "composer.lock",
}
INSTALL_POLICY_NAMES = {
    "pnpm-workspace.yaml", ".npmrc", ".yarnrc", ".yarnrc.yml",
    "bunfig.toml", "uv.toml", "pip.conf", "rust-toolchain", "rust-toolchain.toml",
}
CODE_EXTS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".go", ".rs", ".java",
    ".kt", ".kts", ".rb", ".php", ".c", ".cc", ".cpp", ".h", ".hpp", ".cs",
    ".swift", ".scala", ".sh", ".bash", ".zsh", ".vue", ".svelte", ".sql",
}
DOC_EXTS = {".md", ".mdx", ".rst", ".txt", ".adoc"}
TEST_DIRS = {"test", "tests", "__tests__", "spec", "evals", "fixtures", "__fixtures__"}
DOC_DIRS = {"docs", "doc", "specs"}
TEST_NAME_RE = re.compile(r"(?:^test_|_test\.|\.(?:test|spec)\.)", re.I)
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
        proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=False)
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
    return name in LOCKFILES or ".min." in name or (lower.startswith("specs/") and lower.endswith(".plan.md"))


def base_blob(root: Path, base: str, rel_path: str) -> bytes | None:
    proc = run_git(root, "show", f"{base}:{rel_path}", check=False)
    return proc.stdout if proc.returncode == 0 else None


def count_text_lines(raw: bytes) -> int | None:
    if is_binary_bytes(raw):
        return None
    try:
        return len(raw.decode("utf-8").splitlines())
    except UnicodeDecodeError:
        return None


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


def _scan_toml(text: str) -> tuple[set[str], set[str], set[str], set[str], set[str]]:
    """Single-pass Python 3.9/3.10 TOML scanner for pyproject.toml and Cargo.toml deps."""
    proj: set[str] = set()
    poetry: set[str] = set()
    cargo: set[str] = set()
    py_dev: set[str] = set()
    cargo_dev: set[str] = set()
    section = ""
    list_target: set[str] | None = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        sec = TOML_SECTION_RE.match(line)
        if sec:
            section = sec.group(1).strip()
            list_target = None
            continue
        if list_target is not None:
            rest = line
        elif section == "project" and re.match(r"^dependencies\s*=\s*\[", line):
            list_target, rest = proj, line.split("[", 1)[1]
        elif section in {"project.optional-dependencies", "dependency-groups"} and re.match(r"^[^\s=]+\s*=\s*\[", line):
            list_target, rest = py_dev, line.split("[", 1)[1]
        else:
            key_m = TOML_KEY_RE.match(line)
            if not key_m:
                continue
            key = (key_m.group(1) or key_m.group(2) or key_m.group(3)).lower()
            if section == "tool.poetry.dependencies" and key != "python":
                poetry.add(key.replace("_", "-"))
            elif section == "dependencies":
                cargo.add(key)
            elif section == "dev-dependencies":
                cargo_dev.add(key)
            elif key != "python" and (
                section == "tool.poetry.dev-dependencies"
                or (section.startswith("tool.poetry.group.") and section.endswith(".dependencies"))
            ):
                py_dev.add(key.replace("_", "-"))
            continue
        rest, closed = split_closing_bracket(rest)
        for quoted in re.findall(r'"([^"]+)"|\'([^\']+)\'', re.sub(r"\{[^}]*\}", "", rest)):
            pkg = normalize_py_pkg(quoted[0] or quoted[1])
            if pkg:
                list_target.add(pkg)
        if closed:
            list_target = None
    return proj, poetry, cargo, py_dev, cargo_dev


def parse_toml_fallback(text: str) -> tuple[set[str], set[str], set[str]]:
    """Minimal Python 3.9/3.10 fallback for pyproject.toml and Cargo.toml runtime dependencies."""
    return _scan_toml(text)[:3]


def _py_keys(mapping: object) -> set[str]:
    if not isinstance(mapping, dict):
        return set()
    return {str(k).lower().replace("_", "-") for k in mapping if str(k).lower() != "python"}


def parse_manifest_all(rel_path: str, text: str) -> tuple[set[str], set[str]]:
    """Return `(runtime_deps, dev_deps)` for a supported manifest file."""
    name = Path(rel_path).name.lower()
    if name == "package.json":
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return set(), set()
        if not isinstance(data, dict):
            return set(), set()
        rt = set(data["dependencies"].keys()) if isinstance(data.get("dependencies"), dict) else set()
        dev = set(data["devDependencies"].keys()) if isinstance(data.get("devDependencies"), dict) else set()
        return rt, dev

    if name == "pyproject.toml":
        if tomllib is None:
            proj, poetry, _, py_dev, _ = _scan_toml(text)
            return proj | poetry, py_dev
        try:
            data = tomllib.loads(text)
        except Exception:
            return set(), set()
        rt, dev = set(), set()
        proj = data.get("project") if isinstance(data.get("project"), dict) else {}
        if isinstance(proj.get("dependencies"), list):
            rt.update(p for i in proj["dependencies"] if isinstance(i, str) for p in [normalize_py_pkg(i)] if p)
        for group_map in (proj.get("optional-dependencies"), data.get("dependency-groups")):
            if isinstance(group_map, dict):
                for items in group_map.values():
                    if isinstance(items, list):
                        dev.update(p for i in items if isinstance(i, str) for p in [normalize_py_pkg(i)] if p)
        poetry = (data.get("tool") or {}).get("poetry") if isinstance(data.get("tool"), dict) else None
        if isinstance(poetry, dict):
            rt.update(_py_keys(poetry.get("dependencies")))
            dev.update(_py_keys(poetry.get("dev-dependencies")))
            if isinstance(poetry.get("group"), dict):
                for grp in poetry["group"].values():
                    if isinstance(grp, dict):
                        dev.update(_py_keys(grp.get("dependencies")))
        return rt, dev

    if name.startswith("requirements") and name.endswith(".txt"):
        rt = set()
        for raw in text.splitlines():
            line = raw.split("#", 1)[0].strip()
            if line and not line.startswith("-"):
                pkg = normalize_py_pkg(line)
                if pkg:
                    rt.add(pkg)
        return rt, set()

    if name == "cargo.toml":
        if tomllib is None:
            _, _, cargo_rt, _, cargo_dev = _scan_toml(text)
            return cargo_rt, cargo_dev
        try:
            data = tomllib.loads(text)
        except Exception:
            return set(), set()
        rt = {str(k).lower() for k in data["dependencies"]} if isinstance(data.get("dependencies"), dict) else set()
        dev = {str(k).lower() for k in data["dev-dependencies"]} if isinstance(data.get("dev-dependencies"), dict) else set()
        return rt, dev

    if name == "go.mod":
        rt, in_block = set(), False
        for raw in text.splitlines():
            if "// indirect" in raw:
                continue
            tokens = raw.split("//", 1)[0].strip().split()
            if not tokens:
                continue
            if in_block:
                if tokens[0] == ")":
                    in_block = False
                else:
                    rt.add(tokens[0])
            elif tokens[0] == "require(":
                in_block = True
            elif tokens[0] == "require":
                if len(tokens) == 1 or tokens[1] == "(":
                    in_block = True
                else:
                    rt.add(tokens[1])
        return rt, set()

    return set(), set()


def is_manifest(rel_path: str) -> bool:
    name = Path(rel_path).name.lower()
    return (
        name in {"package.json", "pyproject.toml", "cargo.toml", "go.mod"}
        or (name.startswith("requirements") and name.endswith(".txt"))
    )


def count_lockfile_packages(rel_path: str, text: str) -> int | None:
    """Count resolved packages in supported lockfiles; return None for unknown formats."""
    name = Path(rel_path).name.lower()
    if name not in LOCKFILES:
        return None
    if name == "package-lock.json":
        if not text.strip():
            return 0
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return None
        if not isinstance(data, dict):
            return None
        if isinstance(data.get("packages"), dict):
            return sum(1 for k in data["packages"] if k)
        if isinstance(data.get("dependencies"), dict):
            return len(data["dependencies"])
        return 0
    if name == "pnpm-lock.yaml":
        count, in_pkgs = 0, False
        for line in text.splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if not line[0].isspace():
                in_pkgs = line.rstrip() == "packages:"
            elif in_pkgs and line.startswith("  ") and not line[2].isspace() and ":" in line[2:]:
                count += 1
        return count
    if name == "yarn.lock":
        return sum(
            1 for line in text.splitlines()
            if line and not line[0].isspace() and not line.startswith("#")
            and line.rstrip().endswith(":") and not line.startswith("__metadata:")
        )
    if name in {"cargo.lock", "poetry.lock", "uv.lock"}:
        return sum(1 for line in text.splitlines() if line.strip() == "[[package]]")
    if name == "go.sum":
        pairs = set()
        for raw in text.splitlines():
            parts = raw.split()
            if len(parts) >= 2 and not parts[0].startswith("#"):
                pairs.add((parts[0], parts[1].removesuffix("/go.mod")))
        return len(pairs)
    return None


def is_install_policy(rel_path: str) -> bool:
    norm = posixpath.normpath(rel_path.lower())
    return Path(norm).name in INSTALL_POLICY_NAMES or norm == ".cargo/config.toml" or norm.endswith("/.cargo/config.toml")


def is_code_file(rel_path: str) -> bool:
    if skip_size_check(rel_path) or classify_path(rel_path) == "doc":
        return False
    return Path(rel_path.lower()).suffix in CODE_EXTS


def classify_path(rel_path: str) -> str:
    lower = rel_path.lower()
    name = Path(lower).name
    if name in LOCKFILES or ".min." in name:
        return "ignore"
    if is_manifest(rel_path) or is_install_policy(rel_path):
        return "prod"
    parts = lower.split("/")[:-1]
    if any(p in TEST_DIRS for p in parts) or TEST_NAME_RE.search(name):
        return "test"
    if Path(name).suffix in DOC_EXTS or any(p in DOC_DIRS for p in parts):
        return "doc"
    return "prod"


def tally_path_lines(items: list[tuple[str, int]]) -> tuple[int, int, int]:
    prod = test = doc = 0
    for rel, churn in items:
        cls = classify_path(rel)
        if cls == "prod":
            prod += churn
        elif cls == "test":
            test += churn
        elif cls == "doc":
            doc += churn
    return prod, test, doc


def compute_recent_history(root: Path, base_sha: str, count: int) -> dict:
    proc = run_git(root, "log", f"-n{count}", "--first-parent", "-m", "--no-renames", "--numstat", "--format=%x1e%H%x1f%s", base_sha)
    commits: list[dict] = []
    for rec in proc.stdout.decode("utf-8", errors="replace").split("\x1e"):
        rec = rec.strip("\r\n")
        if not rec:
            continue
        lines = rec.splitlines()
        head = lines[0].split("\x1f", 1)
        sha, subj = head[0], (head[1] if len(head) > 1 else "")
        rows = []
        for row in lines[1:]:
            parts = row.split("\t", 2)
            if len(parts) == 3:
                churn = (int(parts[0]) if parts[0].isdigit() else 0) + (int(parts[1]) if parts[1].isdigit() else 0)
                rows.append((parts[2], churn))
        prod, test, doc = tally_path_lines(rows)
        commits.append({"sha": sha[:7], "subject": subj, "prod_lines": prod, "test_lines": test, "doc_lines": doc})
    streak = 0
    for c in commits:
        if c["prod_lines"] != 0:
            break
        streak += 1
    return {"commits": commits, "zero_prod_streak": streak}


def _shortcut_match(rel_path: str, line_no: int, line_text: str) -> dict | None:
    match = SHORTCUT_RE.match(line_text)
    if not match:
        return None
    body = match.group(2).strip()
    return {
        "file": rel_path, "line": line_no, "marker": match.group(1).lower(),
        "text": body, "has_trigger": has_upgrade_trigger(body),
    }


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
            hit = _shortcut_match(rel_path, idx, line)
            if hit:
                found.append(hit)
        return found

    proc = run_git(root, "diff", "-U0", "--no-renames", base, "--", rel_path)
    cur_line, in_hunk = 0, False
    for raw_line in proc.stdout.decode("utf-8", errors="replace").splitlines():
        if raw_line.startswith("diff --git "):
            in_hunk = False
            continue
        hunk = HUNK_RE.match(raw_line)
        if hunk:
            cur_line, in_hunk = int(hunk.group(1)), True
            continue
        if in_hunk and raw_line.startswith("+"):
            hit = _shortcut_match(rel_path, cur_line, raw_line[1:])
            if hit:
                found.append(hit)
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


def load_spec_guard_approvals(root: Path, guard_prefix: str | None = None) -> list[dict]:
    """Load `allow-path` records strictly for the active spec_guard invocation."""
    if guard_prefix:
        tree_ref = f"{guard_prefix.rstrip('/')}/start-tree"
    else:
        br = run_git(root, "symbolic-ref", "--quiet", "--short", "HEAD", check=False)
        branch = br.stdout.decode("utf-8", errors="replace").strip() if br.returncode == 0 else ""
        if not branch:
            return []
        ns = f"refs/spec-guard/branch/{branch.replace('%', '%25').replace('/', '%2F')}/"
        proc = run_git(root, "for-each-ref", "--format=%(refname)", ns, check=False)
        refs = [r.strip() for r in proc.stdout.decode("utf-8", errors="replace").splitlines() if r.strip().endswith("/start-tree")] if proc.returncode == 0 else []
        if len(refs) != 1:
            return []
        tree_ref = refs[0]
    blob = run_git(root, "cat-file", "-p", f"{tree_ref}:approvals.json", check=False)
    if blob.returncode != 0:
        return []
    try:
        items = json.loads(blob.stdout.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return []
    return [i for i in items if isinstance(i, dict) and i.get("kind") == "allow-path"] if isinstance(items, list) else []


def git_tree_entry(root: Path, rev: str, rel: str) -> str:
    """Return `<mode>:<oid>` for `rel` at commit `rev`, or `absent`."""
    proc = run_git(root, "ls-tree", "-z", rev, "--", rel, check=False)
    if proc.returncode != 0 or not proc.stdout:
        return "absent"
    first = proc.stdout.split(b"\x00", 1)[0]
    if not first:
        return "absent"
    meta = first.split(b"\t", 1)[0].decode("utf-8", errors="replace").split()
    if len(meta) < 3:
        return "absent"
    return f"{meta[0]}:{meta[2]}"


def worktree_entry(root: Path, rel: str) -> str:
    """Return `<mode>:<oid>` for `rel` in the current working tree, or `absent`."""
    full = root / rel
    if not full.exists() and not full.is_symlink():
        return "absent"
    if full.is_symlink():
        mode = "120000"
        proc = subprocess.run(
            ["git", "-C", str(root), "hash-object", "--stdin"],
            input=str(full.readlink()).encode("utf-8"), capture_output=True, check=False,
        )
    elif full.is_file():
        mode = "100755" if (full.stat().st_mode & 0o111) else "100644"
        proc = run_git(root, "hash-object", "--", rel, check=False)
    else:
        return "absent"
    oid = proc.stdout.decode("utf-8", errors="replace").strip() if proc.returncode == 0 else ""
    return f"{mode}:{oid}" if oid else "absent"


def match_approved_protected_hits(
    root: Path,
    base_sha: str | None,
    protected_hits: list[str],
    guard_prefix: str | None = None,
) -> tuple[list[str], list[str]]:
    """Split `protected_hits` into `(approved, unapproved)` using blob-pinned spec_guard records."""
    if not protected_hits or not base_sha:
        return [], list(protected_hits)
    approvals = load_spec_guard_approvals(root, guard_prefix)
    if not approvals:
        return [], list(protected_hits)
    approved: list[str] = []
    unapproved: list[str] = []
    for rel in protected_hits:
        from_entry = git_tree_entry(root, base_sha, rel)
        to_entry = worktree_entry(root, rel)
        matched = any(
            item.get("path") == rel
            and item.get("from_entry") == from_entry
            and item.get("to_entry") == to_entry
            for item in approvals
        )
        (approved if matched else unapproved).append(rel)
    return approved, unapproved


def compute_course_context(
    root: Path, file_stats: dict[str, tuple[int, int]], parser_path: Path = COURSE_PARSER_PATH,
    base_sha: str | None = None, guard_prefix: str | None = None,
) -> tuple[dict | None, list[dict]]:
    course_file = root / "specs" / "COURSE.md"
    course_parser = load_course_parser(parser_path) if course_file.is_file() else None
    if course_parser is None:
        return None, top_level_areas(file_stats)
    try:
        course = course_parser.parse_course(course_file.read_text(encoding="utf-8"), repo_root=root)
    except Exception:
        return None, top_level_areas(file_stats)
    area_defs: list[tuple[str, list[str]]] = []
    for row in course.area_map:
        norms = [norm.rstrip("/") for tok in row.get("paths", []) for norm in [course_parser.repo_relative(tok)] if norm]
        if norms:
            area_defs.append((row["area"], norms))

    buckets: dict[str, dict] = {}
    unmapped: list[str] = []
    for rel, (add_n, del_n) in file_stats.items():
        matched = next((a for a, ns in area_defs if any(rel == n or rel.startswith(f"{n}/") for n in ns)), None)
        if matched is None:
            unmapped.append(rel)
            continue
        row = buckets.setdefault(matched, {"area": matched, "added": 0, "deleted": 0, "files": 0})
        row["added"] += add_n
        row["deleted"] += del_n
        row["files"] += 1

    boundaries = course_parser.protected_paths(course)
    protected_hits = sorted(rel for rel in file_stats if any(course_parser.match_protected_path(rel, b) for b in boundaries))
    approved_hits, unapproved_hits = match_approved_protected_hits(root, base_sha, protected_hits, guard_prefix=guard_prefix)
    areas = sorted(buckets.values(), key=lambda r: (-(r["added"] + r["deleted"]), r["area"]))
    course_info = {
        "north_star": course.accepted.get("north_star"), "areas": areas,
        "unmapped_files": sorted(unmapped), "protected_hits": protected_hits,
        "approved_protected_hits": approved_hits, "unapproved_protected_hits": unapproved_hits,
    }
    return course_info, (areas if area_defs else top_level_areas(file_stats))


PAREN_NOTE_RE = re.compile(r"\s*\([^)]*\)\s*$")


def extract_plan_files(raw: str) -> tuple[set[str], set[str]]:
    """Extract declared file paths and directory prefixes from a planf3 `Files:` field.

    Accepts both backtick-quoted spans and plain comma-separated paths with optional trailing
    parenthetical notes such as `(new)` or `(deleted)`. Trailing `/` declares a directory prefix.
    """
    files: set[str] = set()
    dirs: set[str] = set()

    def add_token(raw_tok: str) -> None:
        tok = PAREN_NOTE_RE.sub("", raw_tok.strip()).strip().strip("`").strip()
        if not tok or tok.lower() == "none":
            return
        if any(ch in tok for ch in "*<>{}~") or tok.startswith("/") or any(ch.isspace() for ch in tok):
            return
        if "/" not in tok and "." not in tok and tok.lower() not in INSTALL_POLICY_NAMES:
            return
        is_dir = tok.endswith("/")
        norm = posixpath.normpath(tok).strip("/")
        if not norm or norm == "." or norm.startswith(".."):
            return
        if is_dir:
            dirs.add(norm)
        else:
            files.add(norm)

    for span in CODE_SPAN_RE.findall(raw):
        add_token(span)
    for part in re.sub(r"\([^)]*\)", "", raw).split(","):
        add_token(part)
    return files, dirs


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
    declared_dirs: set[str] = set()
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
            f_set, d_set = extract_plan_files(task.files)
            declared.update(f_set)
            declared_dirs.update(d_set)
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
            f_set, d_set = extract_plan_files(target)
            declared.update(f_set)
            declared_dirs.update(d_set)

    try:
        plan_rel = resolved.resolve().relative_to(root).as_posix()
    except ValueError:
        plan_rel = str(plan_path)

    def is_declared(rel: str) -> bool:
        return rel in declared or any(rel == d or rel.startswith(f"{d}/") for d in declared_dirs)

    unplanned = sorted(rel for rel in touched if rel != plan_rel and not is_declared(rel))
    return {
        "plan": plan_rel,
        "declared_count": len(declared) + len(declared_dirs),
        "declared_files": sorted(declared),
        "unplanned_files": unplanned,
        "course_fit": plan_course_fit,
    }


def build_tripwires(
    new_deps: list[dict], new_dev_deps: list[dict], lockfile_deltas: list[dict],
    install_policy_hits: list[str], oversized: list[dict], unplanned_code: list[str],
    shortcuts: list[dict], max_lines: int,
) -> list[dict]:
    size_tag = f"over-{max_lines}"
    trips: list[dict] = []
    add = lambda k, p, d, l: trips.append({"kind": k, "pause": p, "detail": d, "label": l})
    for dep in new_deps:
        add("new-dep", True, f"{dep['name']} ({dep['manifest']})", f"new-dep({dep['name']})")
    for dep in new_dev_deps:
        add("new-dev-dep", True, f"{dep['name']} ({dep['manifest']})", f"new-dev-dep({dep['name']})")
    for lf in lockfile_deltas:
        msg = f"{lf['file']}: +{lf['delta']} pkgs"
        add("lockfile-delta", True, msg, f"lockfile-delta({msg})")
    for pol in install_policy_hits:
        add("install-policy", True, pol, f"install-policy({pol})")
    for item in oversized:
        is_pause = item["kind"] == "crossed" or (item["after"] - item["before"] > MAX_OVERSIZED_GROWTH)
        msg = f"{item['file']}: {item['before']}->{item['after']}"
        add(size_tag, is_pause, msg, f"{size_tag}({msg})")
    for code_rel in unplanned_code:
        add("unplanned-code", True, code_rel, f"unplanned-code({code_rel})")
    for sc in shortcuts:
        if not sc["has_trigger"]:
            loc = f"{sc['file']}:{sc['line']}"
            add("shortcut-no-trigger", False, loc, f"shortcut-no-trigger({loc})")
    return trips


_RENDER = load_sibling_module("_sol_loop_footprint_render", RENDER_PATH)
if _RENDER is None:
    raise RuntimeError(f"footprint renderer missing: {RENDER_PATH}")

TEMPLATE = _RENDER.TEMPLATE
parse_reviewers = _RENDER.parse_reviewers
overall_status = _RENDER.overall_status
render_markdown = _RENDER.render_markdown


def render_t3_html(
    result: dict,
    reviewers: list[dict] | None = None,
    course_fit: str | None = None,
    fixes: str | None = None,
    template_path: Path = TEMPLATE,
) -> str:
    try:
        return _RENDER.render_t3_html(result, reviewers, course_fit, fixes, template_path=template_path)
    except FileNotFoundError as exc:
        raise InputError(str(exc)) from exc


def compute_footprint(
    root: Path,
    base: str,
    paths: list[str] | None = None,
    max_lines: int = 1000,
    plan_path: Path | None = None,
    guard_prefix: str | None = None,
    history_count: int = 0,
) -> dict:
    root = root.expanduser().resolve()
    if not root.is_dir():
        raise InputError(f"repo root is not a readable directory: {root}")
    if max_lines < 0:
        raise InputError("--max-lines must be >= 0")
    if history_count < 0:
        raise InputError("--history must be >= 0")

    base_sha = run_git(root, "rev-parse", "--verify", f"{base}^{{commit}}").stdout.decode("utf-8").strip()
    pathspec = ["--", *paths] if paths else []

    numstat_raw = run_git(root, "diff", "--numstat", "--no-renames", "-z", base_sha, *pathspec).stdout
    added = deleted = 0
    touched: list[str] = []
    seen: set[str] = set()
    file_stats: dict[str, tuple[int, int]] = {}
    for token in numstat_raw.split(b"\x00"):
        parts = token.decode("utf-8", errors="surrogateescape").split("\t", 2) if token else []
        if len(parts) != 3:
            continue
        a_n = int(parts[0]) if parts[0].isdigit() else 0
        d_n = int(parts[1]) if parts[1].isdigit() else 0
        rel = parts[2]
        added, deleted, file_stats[rel] = added + a_n, deleted + d_n, (a_n, d_n)
        if rel not in seen:
            seen.add(rel)
            touched.append(rel)

    added_raw = run_git(root, "diff", "--name-status", "--diff-filter=A", "--no-renames", "-z", base_sha, *pathspec).stdout
    status_tokens = [t.decode("utf-8", errors="surrogateescape") for t in added_raw.split(b"\x00") if t]
    new_files_set = {status_tokens[i + 1] for i in range(0, len(status_tokens) - 1, 2) if status_tokens[i].startswith("A")}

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
            lines = count_text_lines(full.read_bytes()) or 0
            added += lines
            file_stats[rel] = (lines, 0)

    touched.sort()
    new_files = sorted(new_files_set)
    net = added - deleted

    plan_drift = compute_plan_drift(root, plan_path, touched) if plan_path is not None else None
    unplanned_set = set(plan_drift["unplanned_files"]) if plan_drift is not None else set()
    exact_declared = set(plan_drift["declared_files"]) if plan_drift is not None else set()

    oversized: list[dict] = []
    new_deps: list[dict] = []
    new_dev_deps: list[dict] = []
    lockfile_deltas: list[dict] = []
    install_policy_hits: list[str] = []
    unplanned_code: list[str] = []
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
            head_rt, head_dev = parse_manifest_all(rel, head_text)
            base_rt, base_dev = parse_manifest_all(rel, base_text)
            new_deps.extend({"manifest": rel, "name": pkg} for pkg in sorted(head_rt - base_rt))
            new_dev_deps.extend({"manifest": rel, "name": pkg} for pkg in sorted(head_dev - base_dev))

        if Path(rel).name.lower() in LOCKFILES and full.is_file() and rel not in exact_declared:
            raw_lock = full.read_bytes()
            if not is_binary_bytes(raw_lock):
                head_cnt = count_lockfile_packages(rel, raw_lock.decode("utf-8", errors="replace"))
                if head_cnt is not None:
                    old_raw = base_blob(root, base_sha, rel)
                    if old_raw is None:
                        base_cnt: int | None = 0
                    elif is_binary_bytes(old_raw):
                        base_cnt = None
                    else:
                        base_cnt = count_lockfile_packages(rel, old_raw.decode("utf-8", errors="replace"))
                    if base_cnt is not None and head_cnt - base_cnt > MAX_LOCKFILE_PKGS:
                        lockfile_deltas.append({"file": rel, "base_count": base_cnt, "head_count": head_cnt, "delta": head_cnt - base_cnt})

        if is_install_policy(rel) and rel not in exact_declared:
            install_policy_hits.append(rel)

        if plan_drift is not None and rel in unplanned_set and rel in new_files_set and is_code_file(rel):
            unplanned_code.append(rel)

        if full.is_file() and not skip_size_check(rel):
            shortcuts.extend(scan_shortcuts_in_diff(root, base_sha, rel, rel in untracked_set))

    prod_lines, test_lines, doc_lines = tally_path_lines([(rel, a + d) for rel, (a, d) in file_stats.items()])
    test_or_docs_only = prod_lines == 0 and (test_lines > 0 or doc_lines > 0)

    tripwires = build_tripwires(
        new_deps, new_dev_deps, lockfile_deltas, install_policy_hits,
        oversized, unplanned_code, shortcuts, max_lines,
    )
    line = _RENDER.format_footprint_line(added, deleted, net, len(touched), len(new_files), new_deps, tripwires)

    course_info, areas = compute_course_context(root, file_stats, base_sha=base_sha, guard_prefix=guard_prefix)
    history = compute_recent_history(root, base_sha, history_count) if history_count > 0 else None

    return {
        "base": base_sha, "added": added, "deleted": deleted, "net": net,
        "files_changed": len(touched), "new_files": new_files,
        "new_deps": new_deps, "new_dev_deps": new_dev_deps,
        "lockfile_deltas": lockfile_deltas, "install_policy_hits": install_policy_hits,
        "unplanned_code": unplanned_code,
        "prod_lines": prod_lines, "test_lines": test_lines, "doc_lines": doc_lines,
        "test_or_docs_only": test_or_docs_only,
        "oversized_files": oversized, "shortcuts": shortcuts, "tripwires": tripwires,
        "areas": areas, "course": course_info, "plan_drift": plan_drift,
        "history": history, "line": line,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", required=True, help="git base commit or ref to compare against")
    parser.add_argument("--repo-root", type=Path, default=Path("."), help="repository root (default: current directory)")
    parser.add_argument("--paths", nargs="*", help="optional repo-relative paths to scope the diff")
    parser.add_argument("--max-lines", type=int, default=1000, help="file line threshold (default: 1000; 0 disables)")
    parser.add_argument("--plan", type=Path, help="optional planf3 .plan.md file to check for unplanned files")
    parser.add_argument("--guard-prefix", help="optional refs/spec-guard/... prefix to read allow-path approvals from")
    parser.add_argument("--history", type=int, default=0, help="summarize last N first-parent commits on base (default: 0)")
    parser.add_argument("--reviewer", action="append", default=[], help='repeatable "model|verdict|drift" entry')
    parser.add_argument("--course-fit", help="short course/milestone alignment note for drift summary")
    parser.add_argument("--fixes", help="short summary of review findings fixed or deferred")
    parser.add_argument("--markdown", action="store_true", help="print collapsible <details> Markdown drift summary")
    parser.add_argument("--render-t3", type=Path, help="write self-contained T3 Code HTML Drift Card to path")
    parser.add_argument("--json", action="store_true", dest="json_output", help="print structured JSON")
    args = parser.parse_args(argv)
    try:
        result = compute_footprint(
            args.repo_root, args.base, args.paths, args.max_lines,
            plan_path=args.plan, guard_prefix=args.guard_prefix, history_count=args.history,
        )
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

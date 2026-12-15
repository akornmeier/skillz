#!/usr/bin/env python3
"""Compute a deterministic diff footprint and complexity tripwires against a git base.

Reports added/deleted/net lines, behavior/test/doc split, high-risk size (>800 behavior lines),
added runtime/dev dependencies, lockfile deltas, install-policy files, oversized files,
unplanned behavior modules (scoped by --phase), Pre-authorized waivers, and shortcut markers.
Exit 0 on success, 2 on bad input or git failure. Standard library only; Python 3.9+.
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
COURSE_PARSER_PATH = Path(__file__).resolve().parents[2] / "planf3" / "scripts" / "course_parser.py"
MAX_LOCKFILE_PKGS, MAX_OVERSIZED_GROWTH, HIGH_RISK_BEHAVIOR_LINES = 25, 150, 800
LOCKFILES = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb", "cargo.lock", "poetry.lock", "uv.lock", "pdm.lock", "pipfile.lock", "go.sum", "gemfile.lock", "package.resolved", "composer.lock"}
INSTALL_POLICY_NAMES = {"pnpm-workspace.yaml", ".npmrc", ".yarnrc", ".yarnrc.yml", "bunfig.toml", "uv.toml", "pip.conf", "rust-toolchain", "rust-toolchain.toml"}
AGENT_INSTRUCTION_NAMES = {"skill.md", "agents.md", "claude.md"}
DOC_EXTS, DATA_EXTS = {".md", ".mdx", ".rst", ".txt", ".adoc"}, {".json", ".jsonc", ".jsonl", ".ndjson", ".csv", ".log", ".txt"}
TEST_DIRS, DOC_DIRS = {"test", "tests", "__tests__", "spec", "evals", "fixtures", "__fixtures__"}, {"docs", "doc", "specs"}

TEST_NAME_RE = re.compile(r"(?:^test_|_test\.|\.(?:test|spec)\.)", re.I)
SHORTCUT_RE = re.compile(r"^\s*(?:#|//|--|/\*|<!--)\s*(simplicity|ponytail):\s*(.*)$", re.I)
HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
DEP_NAME_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")
TOML_SECTION_RE = re.compile(r"^\s*\[([^\]]+)\]\s*(?:#.*)?$")
TOML_KEY_RE = re.compile(r'^\s*(?:"([^"]+)"|\'([^\']+)\'|([A-Za-z0-9_.-]+))\s*=')
TRIGGER_WORD_RE = re.compile(r"\S.*\b(?:when|if|until|once)\b\s+\S", re.I)
FILES_LINE_RE = re.compile(r"^\s*-\s+Files:\s*(.*)$")
PRE_AUTH_LINE_RE = re.compile(r"^\s*-\s+Pre-authorized:\s*(.*)$", re.I)
PHASE_HEADING_RE = re.compile(r"^##\s+Phase\s+(\d+)\s*:")
CODE_SPAN_RE = re.compile(r"`([^`]+)`")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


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


def base_blob(root: Path, base: str, rel_path: str) -> bytes | None:
    proc = run_git(root, "show", f"{base}:{rel_path}", check=False)
    return proc.stdout if proc.returncode == 0 else None


def count_text_lines(raw: bytes) -> int | None:
    if b"\x00" in raw[:8192]:
        return None
    try:
        return len(raw.decode("utf-8").splitlines())
    except UnicodeDecodeError:
        return None


def has_upgrade_trigger(body: str) -> bool:
    cleaned = re.sub(r"(?:\*/|-->)\s*$", "", body).strip()
    if any(len(re.findall(r"[A-Za-z0-9]", a)) >= 2 and len(re.findall(r"[A-Za-z0-9]", b)) >= 2 for sep in (";", ",") if sep in cleaned for a, b in [cleaned.split(sep, 1)]):
        return True
    return bool(TRIGGER_WORD_RE.search(cleaned))


def _norm_py(spec: str) -> str | None:
    m = DEP_NAME_RE.match(spec.strip().strip("\"'"))
    return m.group(1).lower().replace("_", "-") if m else None


def _strip_toml_comment(raw: str) -> str:
    q = ""
    for i, ch in enumerate(raw):
        if q:
            q = "" if ch == q and (q == "'" or raw[i - 1:i] != "\\") else q
        elif ch in ("'", '"'):
            q = ch
        elif ch == "#":
            return raw[:i].strip()
    return raw.strip()


def _scan_toml(text: str) -> tuple[set[str], set[str], set[str], set[str]]:
    """Python 3.9/3.10 fallback TOML scanner returning (py_rt, py_dev, cargo_rt, cargo_dev)."""
    py_rt, py_dev, cargo_rt, cargo_dev, section, target = set(), set(), set(), set(), "", None
    for raw in text.splitlines():
        if not (line := _strip_toml_comment(raw)):
            continue
        if (sec := TOML_SECTION_RE.match(line)):
            section, target = sec.group(1).strip(), None
            for pref, bucket in (("dependencies.", cargo_rt), ("dev-dependencies.", cargo_dev)):
                if section.startswith(pref):
                    bucket.add(section.split(".", 1)[1].strip('"\''))
            continue
        if target is not None:
            rest = line
        elif section == "project" and re.match(r"^dependencies\s*=\s*\[", line):
            target, rest = py_rt, line.split("[", 1)[1]
        elif section in {"project.optional-dependencies", "dependency-groups"} and re.match(r"^[^\s=]+\s*=\s*\[", line):
            target, rest = py_dev, line.split("[", 1)[1]
        else:
            if (km := TOML_KEY_RE.match(line)):
                raw_key = km.group(1) or km.group(2) or km.group(3)
                key = raw_key.lower()
                if section == "tool.poetry.dependencies" and key != "python":
                    py_rt.add(key.replace("_", "-"))
                elif section in ("dependencies", "dev-dependencies"):
                    (cargo_rt if section == "dependencies" else cargo_dev).add(raw_key)
                elif key != "python" and (section == "tool.poetry.dev-dependencies" or (section.startswith("tool.poetry.group.") and section.endswith(".dependencies"))):
                    py_dev.add(key.replace("_", "-"))
            continue
        q, closed = "", False
        for i, ch in enumerate(rest):
            if q:
                q = "" if ch == q else q
            elif ch in ("'", '"'):
                q = ch
            elif ch == "]":
                rest, closed = rest[:i], True
                break
        target.update(p for a, b in re.findall(r'"([^"]+)"|\'([^\']+)\'', re.sub(r"\{[^}]*\}", "", rest)) if (p := _norm_py(a or b)))
        target = None if closed else target
    return py_rt, py_dev, cargo_rt, cargo_dev


def parse_manifest_all(rel_path: str, text: str) -> tuple[set[str], set[str]]:
    """Return `(runtime_deps, dev_deps)` for a supported manifest file."""
    name = Path(rel_path).name.lower()
    if name == "package.json":
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return set(), set()
        return ((set(data["dependencies"]) if isinstance(data.get("dependencies"), dict) else set()),
                (set(data["devDependencies"]) if isinstance(data.get("devDependencies"), dict) else set())) if isinstance(data, dict) else (set(), set())
    if name in ("pyproject.toml", "cargo.toml"):
        if tomllib is None:
            py_rt, py_dev, c_rt, c_dev = _scan_toml(text)
            return (py_rt, py_dev) if name == "pyproject.toml" else (c_rt, c_dev)
        try:
            data = tomllib.loads(text)
        except Exception:
            return set(), set()
        if name == "cargo.toml":
            return ({str(k) for k in data["dependencies"]} if isinstance(data.get("dependencies"), dict) else set()), ({str(k) for k in data["dev-dependencies"]} if isinstance(data.get("dev-dependencies"), dict) else set())
        proj = data.get("project") if isinstance(data.get("project"), dict) else {}
        rt = {p for i in (proj.get("dependencies") if isinstance(proj.get("dependencies"), list) else ()) if isinstance(i, str) and (p := _norm_py(i))}
        dev = {p for gm in (proj.get("optional-dependencies"), data.get("dependency-groups")) if isinstance(gm, dict) for items in gm.values() if isinstance(items, list) for i in items if isinstance(i, str) and (p := _norm_py(i))}
        poetry = (data.get("tool") or {}).get("poetry") if isinstance(data.get("tool"), dict) else None
        if isinstance(poetry, dict):
            pyk = lambda m: {str(k).lower().replace("_", "-") for k in m if str(k).lower() != "python"} if isinstance(m, dict) else set()
            rt.update(pyk(poetry.get("dependencies")))
            dev.update(pyk(poetry.get("dev-dependencies")))
            dev.update(k for g in ((poetry.get("group") or {}).values() if isinstance(poetry.get("group"), dict) else ()) if isinstance(g, dict) for k in pyk(g.get("dependencies")))
        return rt, dev
    if name.startswith("requirements") and name.endswith(".txt"):
        return {p for raw in text.splitlines() for ln in [raw.split("#", 1)[0].strip()] if ln and not ln.startswith("-") for p in [_norm_py(ln)] if p}, set()
    if name == "go.mod":
        rt, in_block = set(), False
        for raw in text.splitlines():
            if "// indirect" in raw or not (toks := raw.split("//", 1)[0].strip().split()):
                continue
            if in_block:
                in_block = False if toks[0] == ")" else (rt.add(toks[0]) or True)
            elif toks[0] == "require(" or (toks[0] == "require" and (len(toks) == 1 or toks[1] == "(")):
                in_block = True
            elif toks[0] == "require":
                rt.add(toks[1])
        return rt, set()
    return set(), set()


def is_manifest(rel_path: str) -> bool:
    name = Path(rel_path).name.lower()
    return name in {"package.json", "pyproject.toml", "cargo.toml", "go.mod"} or (name.startswith("requirements") and name.endswith(".txt"))


def is_install_policy(rel_path: str) -> bool:
    norm = posixpath.normpath(rel_path.lower())
    return Path(norm).name in INSTALL_POLICY_NAMES or norm == ".cargo/config.toml" or norm.endswith("/.cargo/config.toml")


def count_lockfile_packages(rel_path: str, text: str) -> int | None:
    """Count resolved packages in supported lockfiles; return None for unknown formats."""
    name = Path(rel_path).name.lower()
    if name == "package-lock.json":
        if not text.strip():
            return 0
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return None
        return (sum(1 for k in data["packages"] if k) if isinstance(data.get("packages"), dict) else (len(data["dependencies"]) if isinstance(data.get("dependencies"), dict) else 0)) if isinstance(data, dict) else None
    if name == "pnpm-lock.yaml":
        count, in_pkgs = 0, False
        for ln in text.splitlines():
            if ln.strip() and not ln.lstrip().startswith("#"):
                in_pkgs = (ln.rstrip() == "packages:") if not ln[0].isspace() else in_pkgs
                count += 1 if (ln[0].isspace() and in_pkgs and ln.startswith("  ") and not ln[2].isspace() and ":" in ln[2:]) else 0
        return count
    if name == "yarn.lock":
        return sum(1 for ln in text.splitlines() if ln and not ln[0].isspace() and not ln.startswith("#") and ln.rstrip().endswith(":") and not ln.startswith("__metadata:"))
    if name in {"cargo.lock", "poetry.lock", "uv.lock"}:
        return sum(1 for ln in text.splitlines() if ln.strip() == "[[package]]")
    if name == "go.sum":
        return len({(p[0], p[1].removesuffix("/go.mod")) for raw in text.splitlines() for p in [raw.split()] if len(p) >= 2 and not p[0].startswith("#")})
    return None


def classify_path(rel_path: str) -> str:
    """Classify path as behavior, test, doc, config, or ignore."""
    lower = posixpath.normpath(rel_path).lower()
    name, parts, suffix = Path(lower).name, lower.split("/")[:-1], Path(lower).suffix
    if name in LOCKFILES or ".min." in name:
        return "ignore"
    if name in AGENT_INSTRUCTION_NAMES or (suffix == ".md" and any(p in {"references", "workflows"} for p in parts)) or "templates" in parts:
        return "behavior"
    if any(p in TEST_DIRS for p in parts) or TEST_NAME_RE.search(name):
        return "test"
    if is_manifest(rel_path) or is_install_policy(rel_path):
        return "behavior"
    if suffix in DATA_EXTS and (any(any(k in p for k in ("evidence", "staging")) for p in parts) or any(k in name for k in ("evidence", "staging", "receipt"))):
        return "config"
    if any(p in DOC_DIRS for p in parts):
        return "doc"
    return "doc" if suffix in DOC_EXTS else "behavior"


def scan_shortcuts_in_diff(root: Path, base: str, rel_path: str, is_untracked: bool) -> list[dict]:
    def hit(ln_no: int, text: str) -> dict | None:
        m = SHORTCUT_RE.match(text)
        return {"file": rel_path, "line": ln_no, "marker": m.group(1).lower(), "text": m.group(2).strip(), "has_trigger": has_upgrade_trigger(m.group(2).strip())} if m else None

    if is_untracked:
        raw = (root / rel_path).read_bytes() if (root / rel_path).is_file() else b"\x00"
        if b"\x00" in raw[:8192]:
            return []
        try:
            return [h for idx, ln in enumerate(raw.decode("utf-8").splitlines(), 1) if (h := hit(idx, ln))]
        except UnicodeDecodeError:
            return []
    found, cur, in_hunk = [], 0, False
    for raw_line in run_git(root, "diff", "-U0", "--no-renames", base, "--", rel_path).stdout.decode("utf-8", errors="replace").splitlines():
        if raw_line.startswith("diff --git "):
            in_hunk = False
        elif (hm := HUNK_RE.match(raw_line)):
            cur, in_hunk = int(hm.group(1)), True
        elif in_hunk and raw_line.startswith("+"):
            if (h := hit(cur, raw_line[1:])):
                found.append(h)
            cur += 1
    return found


def load_sibling_module(mod_name: str, module_path: Path):
    """Lazily load a sibling skill script when present without mutating sys.path."""
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    if not module_path.is_file() or (spec := importlib.util.spec_from_file_location(mod_name, module_path)) is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    try:
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        sys.modules.pop(spec.name, None)
        return None


def compute_course_context(root: Path, file_stats: dict[str, tuple[int, int]], parser_path: Path = COURSE_PARSER_PATH) -> tuple[dict | None, list[dict]]:
    def bucket(pairs: list[tuple[str, tuple[int, int]]]) -> list[dict]:
        b: dict[str, dict] = {}
        for name, (a, d) in pairs:
            r = b.setdefault(name, {"area": name, "added": 0, "deleted": 0, "files": 0})
            r["added"], r["deleted"], r["files"] = r["added"] + a, r["deleted"] + d, r["files"] + 1
        return sorted(b.values(), key=lambda r: (-(r["added"] + r["deleted"]), r["area"]))

    fallback = lambda: bucket([(f"{r.split('/', 1)[0]}/" if "/" in r else "(root)", st) for r, st in file_stats.items()])
    course_file = root / "specs" / "COURSE.md"
    cp = load_sibling_module("_sol_loop_course_parser", parser_path) if course_file.is_file() else None
    if cp is None:
        return None, fallback()
    try:
        course = cp.parse_course(course_file.read_text(encoding="utf-8"), repo_root=root)
    except Exception:
        return None, fallback()
    area_defs = [(row["area"], [n.rstrip("/") for t in row.get("paths", []) for n in [cp.repo_relative(t)] if n]) for row in course.area_map]
    area_defs = [(a, ns) for a, ns in area_defs if ns]
    mapped, unmapped = [], []
    for rel, st in file_stats.items():
        matches = [(len(n), area) for area, ns in area_defs for n in ns if rel == n or rel.startswith(f"{n}/")]
        (mapped.append((max(matches, key=lambda x: x[0])[1], st)) if matches else unmapped.append(rel))
    boundaries = cp.protected_paths(course)
    protected = sorted(rel for rel in file_stats if any(cp.match_protected_path(rel, b) for b in boundaries))
    areas = bucket(mapped)
    return {"north_star": course.accepted.get("north_star"), "areas": areas, "unmapped_files": sorted(unmapped), "protected_hits": protected}, (areas if area_defs else fallback())


def extract_plan_files(raw: str) -> tuple[set[str], set[str]]:
    """Extract declared file paths and directory prefixes from a planf3 `Files:` field."""
    files, dirs = set(), set()

    def add(raw_tok: str) -> None:
        tok = raw_tok.strip().rstrip(".;:").strip().strip("`").strip().rstrip(".;:").strip()
        if not tok or tok.lower() == "none" or any(ch in tok for ch in "*<>{}~") or tok.startswith("/") or any(ch.isspace() for ch in tok):
            return
        if "/" not in tok and "." not in tok and tok.lower() not in INSTALL_POLICY_NAMES:
            return
        is_dir, norm = tok.endswith("/"), posixpath.normpath(tok).strip("/")
        if norm and norm != "." and not norm.startswith(".."):
            (dirs if is_dir else files).add(norm)

    for tok in (*CODE_SPAN_RE.findall(raw), *re.sub(r"\([^)]*\)", "", raw).split(",")):
        add(tok)
    return files, dirs


def compute_plan_drift(root: Path, plan_path: Path, touched: list[str], phase: int | None = None) -> dict:
    resolved = plan_path if plan_path.is_absolute() else (root / plan_path)
    if not resolved.is_file():
        raise InputError(f"plan file not found: {plan_path}")
    try:
        text = resolved.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise InputError(f"cannot read plan {plan_path}: {exc}") from exc

    declared, declared_dirs, pre_auth, phases_seen = set(), set(), set(), set()
    section, cur_phase, in_files, fence = "header", None, False, ""
    for line in text.splitlines():
        if (fm := FENCE_RE.match(line)):
            m = fm.group(1)
            fence, in_files = (m if not fence else ("" if m[0] == fence[0] and len(m) >= len(fence) else fence)), False
        elif fence:
            continue
        elif line.startswith("## "):
            in_files, pm = False, PHASE_HEADING_RE.match(line)
            cur_phase, section = (int(pm.group(1)), "phase") if pm else (None, "other")
            if cur_phase is not None:
                phases_seen.add(cur_phase)
        elif (pa := PRE_AUTH_LINE_RE.match(line)):
            in_files = False
            if section == "header" or (section == "phase" and (phase is None or cur_phase == phase)):
                pre_auth.update(posixpath.normpath(t) if "/" in t else t for part in re.split(r"[,;]", re.sub(r"\([^)]*\)", "", pa.group(1)))
                                if (t := part.strip().strip("`").strip().rstrip(".;:").strip()) and t.lower() not in {"none", "n/a", "—", "-"})
        elif section == "phase" and (phase is None or cur_phase == phase):
            if (fm2 := FILES_LINE_RE.match(line)):
                in_files, target = True, fm2.group(1)
            elif in_files and line[:1] in (" ", "\t") and line.strip() and not line.lstrip().startswith("- "):
                target = line
            else:
                in_files = False
                continue
            f_set, d_set = extract_plan_files(target)
            declared.update(f_set)
            declared_dirs.update(d_set)
        else:
            in_files = False
    if phase is not None and phase not in phases_seen:
        raise InputError(f"phase {phase} not found in {plan_path}")
    try:
        plan_rel = resolved.resolve().relative_to(root).as_posix()
    except ValueError:
        plan_rel = str(plan_path)
    unplanned = sorted(r for r in touched if r != plan_rel and r not in declared and not any(r == d or r.startswith(f"{d}/") for d in declared_dirs))
    return {"plan": plan_rel, "phase": phase, "declared_count": len(declared) + len(declared_dirs), "declared_files": sorted(declared), "pre_authorized": sorted(pre_auth), "unplanned_files": unplanned}


def _pre_auth_dep(pkg: str, pre_auth: set[str], is_py: bool = False) -> bool:
    return pkg in pre_auth or (is_py and pkg.lower().replace("_", "-") in {p.lower().replace("_", "-") for p in pre_auth if "/" not in p})


def _pre_auth_path(rel: str, pre_auth: set[str]) -> bool:
    return posixpath.normpath(rel) in pre_auth


def compute_recent_history(root: Path, base_sha: str, count: int) -> dict:
    commits: list[dict] = []
    for rec in run_git(root, "log", f"-n{count}", "--first-parent", "-m", "--no-renames", "--numstat", "--format=%x1e%H%x1f%s", base_sha).stdout.decode("utf-8", errors="replace").split("\x1e"):
        if not (rec := rec.strip("\r\n")):
            continue
        lines, counts = rec.splitlines(), {"behavior": 0, "test": 0, "doc": 0}
        head = lines[0].split("\x1f", 1)
        for row in lines[1:]:
            if len(parts := row.split("\t", 2)) == 3 and (cls := classify_path(parts[2])) in counts:
                counts[cls] += (int(parts[0]) if parts[0].isdigit() else 0) + (int(parts[1]) if parts[1].isdigit() else 0)
        commits.append({"sha": head[0][:7], "subject": head[1] if len(head) > 1 else "", "prod_lines": counts["behavior"], "test_lines": counts["test"], "doc_lines": counts["doc"]})
    return {"commits": commits, "zero_prod_streak": next((i for i, c in enumerate(commits) if c["prod_lines"] != 0), len(commits))}


def build_tripwires(new_deps: list[dict], new_dev_deps: list[dict], lockfile_deltas: list[dict], install_policy: list[str], oversized: list[dict], unplanned_code: list[str], shortcuts: list[dict], max_lines: int) -> list[dict]:
    stag = f"over-{max_lines}"
    return (
        [{"kind": "new-dep", "pause": True, "detail": f"{d['name']} ({d['manifest']})", "label": f"new-dep({d['name']})"} for d in new_deps]
        + [{"kind": "new-dev-dep", "pause": True, "detail": f"{d['name']} ({d['manifest']})", "label": f"new-dev-dep({d['name']})"} for d in new_dev_deps]
        + [{"kind": "lockfile-delta", "pause": True, "detail": f"{lf['file']}: +{lf['delta']} pkgs", "label": f"lockfile-delta({lf['file']}: +{lf['delta']} pkgs)"} for lf in lockfile_deltas]
        + [{"kind": "install-policy", "pause": True, "detail": p, "label": f"install-policy({p})"} for p in install_policy]
        + [{"kind": stag, "pause": (o["kind"] == "crossed" or o["after"] - o["before"] > MAX_OVERSIZED_GROWTH), "detail": f"{o['file']}: {o['before']}->{o['after']}", "label": f"{stag}({o['file']}: {o['before']}->{o['after']})"} for o in oversized]
        + [{"kind": "unplanned-code", "pause": True, "detail": c, "label": f"unplanned-code({c})"} for c in unplanned_code]
        + [{"kind": "shortcut-no-trigger", "pause": False, "detail": f"{s['file']}:{s['line']}", "label": f"shortcut-no-trigger({s['file']}:{s['line']})"} for s in shortcuts if not s["has_trigger"]]
    )


_RENDER = load_sibling_module("_sol_loop_footprint_render", RENDER_PATH)
if _RENDER is None:
    raise RuntimeError(f"footprint renderer missing: {RENDER_PATH}")
TEMPLATE, parse_reviewers, overall_status, render_markdown = _RENDER.TEMPLATE, _RENDER.parse_reviewers, _RENDER.overall_status, _RENDER.render_markdown


def render_t3_html(result: dict, reviewers: list[dict] | None = None, fixes: str | None = None, template_path: Path = TEMPLATE) -> str:
    try:
        return _RENDER.render_t3_html(result, reviewers, fixes, template_path=template_path)
    except FileNotFoundError as exc:
        raise InputError(str(exc)) from exc


def compute_footprint(root: Path, base: str, paths: list[str] | None = None, max_lines: int = 1000, plan_path: Path | None = None, phase: int | None = None, history_count: int = 0) -> dict:
    root = root.expanduser().resolve()
    if not root.is_dir():
        raise InputError(f"repo root is not a readable directory: {root}")
    if max_lines < 0 or history_count < 0 or (phase is not None and (phase < 1 or plan_path is None)):
        raise InputError("invalid --max-lines, --history, or --phase (must be >= 1 with --plan)")

    base_sha = run_git(root, "rev-parse", "--verify", f"{base}^{{commit}}").stdout.decode("utf-8").strip()
    pathspec = ["--", *paths] if paths else []
    added = deleted = 0
    file_stats: dict[str, tuple[int, int]] = {}
    for tok in run_git(root, "diff", "--numstat", "--no-renames", "-z", base_sha, *pathspec).stdout.split(b"\x00"):
        if len(parts := tok.decode("utf-8", errors="surrogateescape").split("\t", 2) if tok else []) == 3:
            a_n, d_n = (int(parts[0]) if parts[0].isdigit() else 0), (int(parts[1]) if parts[1].isdigit() else 0)
            added, deleted, file_stats[parts[2]] = added + a_n, deleted + d_n, (a_n, d_n)
    st = [t.decode("utf-8", errors="surrogateescape") for t in run_git(root, "diff", "--name-status", "--diff-filter=A", "--no-renames", "-z", base_sha, *pathspec).stdout.split(b"\x00") if t]
    new_files_set = {st[i + 1] for i in range(0, len(st) - 1, 2) if st[i].startswith("A")}
    untracked_set: set[str] = set()
    for tok in run_git(root, "ls-files", "--others", "--exclude-standard", "-z", *pathspec).stdout.split(b"\x00"):
        if (rel := tok.decode("utf-8", errors="surrogateescape") if tok else "") and (root / rel).is_file():
            untracked_set.add(rel)
            new_files_set.add(rel)
            if rel not in file_stats:
                lines = count_text_lines((root / rel).read_bytes()) or 0
                added, file_stats[rel] = added + lines, (lines, 0)

    touched, new_files, net = sorted(file_stats), sorted(new_files_set), added - deleted
    plan_drift = compute_plan_drift(root, plan_path, touched, phase=phase) if plan_path is not None else None
    unplanned_set, exact_declared, pre_auth = (set(plan_drift["unplanned_files"]), set(plan_drift["declared_files"]), set(plan_drift["pre_authorized"])) if plan_drift else (set(), set(), set())
    oversized, new_deps, new_dev_deps, lockfile_deltas, install_policy, unplanned_code, shortcuts, waivers = [], [], [], [], [], [], [], []
    for rel in touched:
        full, cls, low = root / rel, classify_path(rel), rel.lower()
        is_plan = low.startswith("specs/") and low.endswith(".plan.md")
        if max_lines > 0 and full.is_file() and cls not in ("ignore", "test", "config") and not is_plan and (after := count_text_lines(full.read_bytes())) is not None and after > max_lines:
            old_raw = base_blob(root, base_sha, rel)
            before = (count_text_lines(old_raw) if old_raw is not None else 0) or 0
            if before <= max_lines or after > before:
                oversized.append({"file": rel, "before": before, "after": after, "kind": "crossed" if before <= max_lines else "grew"})
        if is_manifest(rel) and full.is_file():
            old_raw = base_blob(root, base_sha, rel)
            h_rt, h_dev = parse_manifest_all(rel, full.read_text(encoding="utf-8", errors="replace"))
            b_rt, b_dev = parse_manifest_all(rel, old_raw.decode("utf-8", errors="replace") if old_raw is not None else "")
            is_py = Path(low).name == "pyproject.toml" or Path(low).name.startswith("requirements")
            for kind, diff_pkgs, dest in (("new-dep", h_rt - b_rt, new_deps), ("new-dev-dep", h_dev - b_dev, new_dev_deps)):
                for pkg in sorted(diff_pkgs):
                    (waivers.append({"kind": kind, "target": pkg, "manifest": rel}) if _pre_auth_dep(pkg, pre_auth, is_py=is_py) else dest.append({"manifest": rel, "name": pkg}))
        if Path(low).name in LOCKFILES and full.is_file() and rel not in exact_declared:
            raw_lock = full.read_bytes()
            if b"\x00" not in raw_lock[:8192] and (h_cnt := count_lockfile_packages(rel, raw_lock.decode("utf-8", errors="replace"))) is not None:
                old_raw = base_blob(root, base_sha, rel)
                b_cnt = 0 if old_raw is None else (None if b"\x00" in old_raw[:8192] else count_lockfile_packages(rel, old_raw.decode("utf-8", errors="replace")))
                if b_cnt is not None and h_cnt - b_cnt > MAX_LOCKFILE_PKGS:
                    (waivers.append({"kind": "lockfile-delta", "target": rel}) if _pre_auth_path(rel, pre_auth) else lockfile_deltas.append({"file": rel, "base_count": b_cnt, "head_count": h_cnt, "delta": h_cnt - b_cnt}))
        if is_install_policy(rel) and rel not in exact_declared:
            (waivers.append({"kind": "install-policy", "target": rel}) if _pre_auth_path(rel, pre_auth) else install_policy.append(rel))
        if plan_drift is not None and rel in unplanned_set and rel in new_files_set and cls == "behavior" and not is_manifest(rel) and not is_install_policy(rel):
            unplanned_code.append(rel)
        if full.is_file() and cls != "ignore" and not is_plan:
            shortcuts.extend(scan_shortcuts_in_diff(root, base_sha, rel, rel in untracked_set))

    counts = {"behavior": 0, "test": 0, "doc": 0}
    for rel, (a, d) in file_stats.items():
        if (cls := classify_path(rel)) in counts:
            counts[cls] += a + d
    behavior_lines, test_lines, doc_lines = counts["behavior"], counts["test"], counts["doc"]
    tripwires = build_tripwires(new_deps, new_dev_deps, lockfile_deltas, install_policy, oversized, unplanned_code, shortcuts, max_lines)
    course_info, areas = compute_course_context(root, file_stats)
    history = compute_recent_history(root, base_sha, history_count) if history_count > 0 else None
    return {
        "base": base_sha, "added": added, "deleted": deleted, "net": net, "files_changed": len(touched), "new_files": new_files,
        "new_deps": new_deps, "new_dev_deps": new_dev_deps, "lockfile_deltas": lockfile_deltas, "install_policy_hits": install_policy,
        "unplanned_code": unplanned_code, "waivers": waivers, "behavior_lines": behavior_lines, "test_lines": test_lines, "doc_lines": doc_lines,
        "high_risk_size": behavior_lines > HIGH_RISK_BEHAVIOR_LINES, "test_or_docs_only": behavior_lines == 0 and (test_lines > 0 or doc_lines > 0),
        "oversized_files": oversized, "shortcuts": shortcuts, "tripwires": tripwires, "areas": areas, "course": course_info,
        "plan_drift": plan_drift, "history": history, "line": _RENDER.format_footprint_line(added, deleted, net, len(touched), len(new_files), new_deps, tripwires),
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for flag, kw in (
        ("--base", {"required": True, "help": "git base commit or ref"}), ("--repo-root", {"type": Path, "default": Path("."), "help": "repository root"}),
        ("--paths", {"nargs": "*", "help": "optional repo-relative paths"}), ("--max-lines", {"type": int, "default": 1000, "help": "file line threshold (0 disables)"}),
        ("--plan", {"type": Path, "help": "optional planf3 .plan.md file"}), ("--phase", {"type": int, "help": "optional 1-based phase number within --plan"}),
        ("--history", {"type": int, "default": 0, "help": "summarize last N first-parent commits on base (removed in Phase 2 with D-006)"}),
        ("--reviewer", {"action": "append", "default": [], "help": 'repeatable "model|verdict|note"'}),
        ("--fixes", {"help": "summary of review findings fixed or deferred"}), ("--markdown", {"action": "store_true", "help": "print <details> on warnings/waivers/protected hits"}),
        ("--render-t3", {"type": Path, "help": "write on-demand T3 HTML Drift Card to path"}), ("--json", {"action": "store_true", "dest": "json_output", "help": "print structured JSON"}),
    ):
        p.add_argument(flag, **kw)
    args = p.parse_args(argv)
    try:
        result = compute_footprint(args.repo_root, args.base, args.paths, args.max_lines, plan_path=args.plan, phase=args.phase, history_count=args.history)
        revs = parse_reviewers(args.reviewer)
        if args.render_t3 is not None:
            out_path = args.render_t3.expanduser()
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(render_t3_html(result, revs, args.fixes), encoding="utf-8")
            result["rendered_html"] = str(out_path)
    except InputError as exc:
        print(f"footprint: {exc}", file=sys.stderr)
        return 2
    if args.json_output:
        print(json.dumps(result, indent=2))
    elif args.markdown:
        if (md := render_markdown(result, revs, args.fixes)):
            print(md)
    else:
        print(str(args.render_t3.expanduser()) if args.render_t3 is not None else result["line"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

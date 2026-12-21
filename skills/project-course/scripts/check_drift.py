#!/usr/bin/env python3
"""Report Certain drift between specs/COURSE.md, specs/*.plan.md and specs/*.html plans, and the repository.

Checks only deterministic facts: COURSE.md Milestone specs, Area Map paths, and Decision Log links
exist; Milestone statuses agree with linked task markers; each Markdown plan validates under the sibling
plan.py contract for its class (retired, completed, or active); each HTML plan is classified through
legacy_html.py, not validated, and gets a legacy-html-plan warning with its convert command. Exit 0 when there are
no Certain failures (warnings allowed), 1 on any Certain failure, 2 on bad input. Read-only and
standard library only; it runs no git or shell commands.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

SIBLINGS = Path(__file__).resolve().parents[2] / "planf3" / "scripts"
COURSE_PATH = Path("specs") / "COURSE.md"
MILESTONE_STATUSES = ("planned", "active", "done", "dropped")
RETIRED_SEGMENT = re.compile(r"^\s*(?:retired\s*:|superseded\s+by(?:\s*:|\s+\S))", re.I)
SKIP_DIRS = {"node_modules", "dist", "build", "target", "vendor", ".venv", "__pycache__", "specs"}
LOCKFILES = {
    "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb",
    "cargo.lock", "poetry.lock", "uv.lock", "pdm.lock", "pipfile.lock",
    "go.sum", "gemfile.lock", "package.resolved", "composer.lock",
}
CODE_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".go", ".rs", ".rb",
    ".java", ".kt", ".kts", ".swift", ".c", ".cc", ".cpp", ".h", ".hpp",
    ".cs", ".php", ".sh", ".bash", ".zsh", ".vue", ".svelte", ".scala",
    ".ex", ".exs", ".lua", ".sql",
}
SHORTCUT_RE = re.compile(r"^\s*(?:#|//|--|/\*|<!--)\s*(simplicity|ponytail):\s*(.*)$", re.I)
TRIGGER_WORD_RE = re.compile(r"\S.*\b(?:when|if|until|once)\b\s+\S", re.I)


class InputError(Exception):
    """Bad input: missing sibling script, unreadable root, or unreadable COURSE.md."""


def load_siblings(directory: Path = SIBLINGS):
    """Import legacy_html.py, course_parser.py and plan.py from the planf3 scripts directory."""
    missing = [name for name in ("legacy_html.py", "course_parser.py", "plan.py") if not (directory / name).is_file()]
    if missing:
        raise InputError(f"missing sibling script(s) {', '.join(missing)} in {directory}; "
                         "install the planf3 skill next to project-course")
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))
    import course_parser  # noqa: E402
    import plan  # noqa: E402
    import legacy_html  # noqa: E402
    return legacy_html, course_parser, plan


class Report:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.failures: list[dict] = []
        self.warnings: list[dict] = []
        self.skipped: list[dict] = []
        self.plans: list[dict] = []

    def rel(self, path: Path) -> str:
        try:
            return path.resolve().relative_to(self.root).as_posix()
        except ValueError:
            return str(path)

    @staticmethod
    def finding(code: str, file: str, message: str, line: int | None = None) -> dict:
        item = {"code": code, "file": file, "message": message}
        if line is not None:
            item["line"] = line
        return item

    def fail(self, code: str, file: str, message: str, line: int | None = None) -> None:
        self.failures.append(self.finding(code, file, message, line))

    def warn(self, code: str, file: str, message: str, line: int | None = None) -> None:
        self.warnings.append(self.finding(code, file, message, line))


def resolve(token: str, root: Path, doc_dir: Path) -> Path | None:
    """Resolve a path token against the repo root first, then the containing document's directory."""
    for base in (root, doc_dir):
        candidate = base / token
        if candidate.exists():
            return candidate.resolve()
    return None


def parse_plan(legacy_html, source: str):
    parser = legacy_html.PlanParser()
    parser.feed(source)
    parser.close()
    return parser


def task_statuses(legacy_html, parser) -> list[str]:
    return [legacy_html.task_status(parser, element) for element in parser.elements if "task" in element.classes]


def classify(legacy_html, parser) -> str:
    """Return 'legacy', 'retired', 'completed', or 'active' for a parsed plan."""
    has_sections = "acceptance" in parser.ids or "coverage" in parser.ids
    has_markers = any({"criterion", "task"} & element.classes for element in parser.elements)
    if not has_sections and not has_markers:
        return "legacy"
    segments = parser.metadata.get("forward refs", "").split(";")
    if any(RETIRED_SEGMENT.match(segment.strip()) for segment in segments):
        return "retired"
    statuses = task_statuses(legacy_html, parser)
    if statuses and all(status == "x" for status in statuses):
        return "completed"
    return "active"


def is_markdown(plan_md, path: Path) -> bool:
    return path.name.endswith(plan_md.SUFFIX)


def get_cached_plan(path: Path, markdown: bool, legacy_html, plan_md, plan_cache: dict, source: str | None = None):
    """Return (parsed, evaluation_or_None) from plan_cache, parsing and evaluating Markdown plans once."""
    if path in plan_cache:
        return plan_cache[path]
    if source is None:
        source = path.read_text(encoding="utf-8")
    if markdown:
        parsed = plan_md.parse(source)
        entry = (parsed, plan_md.evaluate_plan(parsed))
    else:
        entry = (parse_plan(legacy_html, source), None)
    plan_cache[path] = entry
    return entry


def classify_markdown(plan_md, parsed, evaluation: dict | None = None) -> str:
    """Return 'retired', 'completed', or 'active' for a parsed Markdown plan."""
    if RETIRED_SEGMENT.match(parsed.status):
        return "retired"
    ev = evaluation if evaluation is not None else plan_md.evaluate_plan(parsed)
    if ev["complete"]:
        return "completed"
    return "active"


def linked_done(path: Path, legacy_html, plan_md, plan_cache: dict) -> bool | None:
    """Whether a linked plan is complete per unified evaluator (or legacy HTML markers), or None if unreadable."""
    markdown = is_markdown(plan_md, path)
    if not path.is_file() or not (markdown or path.suffix.lower() == ".html"):
        return None
    try:
        parsed, evaluation = get_cached_plan(path, markdown, legacy_html, plan_md, plan_cache)
    except (OSError, UnicodeError):
        return None
    if markdown:
        return evaluation["complete"]
    statuses = task_statuses(legacy_html, parsed)
    return bool(statuses) and all(s == "x" for s in statuses)


def check_course(report: Report, course, course_file: Path, legacy_html, plan_md, plan_cache: dict) -> set[Path]:
    """Run the COURSE.md Certain checks and return the resolved spec paths Milestones link to."""
    root, doc_dir, name = report.root, course_file.parent, report.rel(course_file)
    linked: set[Path] = set()

    for row in course.milestones:
        status = row["status"].strip()
        if status.lower() not in MILESTONE_STATUSES:
            report.warn("milestone-status-unknown", name,
                        f"milestone {row['milestone']!r} has status {status!r}; use Planned, Active, Done, or Dropped",
                        row["line"])
        spec_done = []
        for spec in row["specs"]:
            path = resolve(spec, root, doc_dir)
            if path is None:
                report.fail("milestone-spec-missing", name,
                            f"milestone {row['milestone']!r} links spec {spec!r}, which does not exist", row["line"])
                continue
            linked.add(path)
            done = linked_done(path, legacy_html, plan_md, plan_cache)
            if done is not None:
                spec_done.append((spec, done))
        lowered = status.lower()
        if lowered == "done":
            open_specs = [spec for spec, done in spec_done if not done]
            if open_specs:
                report.warn("milestone-done-mismatch", name,
                            f"milestone {row['milestone']!r} is Done but {', '.join(open_specs)} is not complete",
                            row["line"])
        elif lowered in ("planned", "active"):
            if spec_done and all(done for _, done in spec_done):
                report.warn("milestone-open-mismatch", name,
                            f"milestone {row['milestone']!r} is {status} but every linked plan is complete",
                            row["line"])

    for row in course.area_map:
        for token in row["paths"]:
            if resolve(token, root, doc_dir) is None:
                report.fail("area-path-missing", name,
                            f"area {row['area']!r} lists path {token!r}, which does not exist", row["line"])

    seen: dict[str, int] = {}
    for row in course.decisions:
        identifier = row["id"]
        if identifier in seen:
            report.fail("decision-id-duplicate", name,
                        f"decision {identifier!r} repeats the ID first used on line {seen[identifier]}", row["line"])
        elif identifier:
            seen[identifier] = row["line"]
    for row in course.decisions:
        target = row["superseded_by"]
        if target and target not in seen:
            report.fail("decision-superseded-missing", name,
                        f"decision {row['id']!r} is superseded by {target!r}, which is not in the Decision Log",
                        row["line"])
        for token in row["adr_paths"]:
            if resolve(token, root, doc_dir) is None:
                report.fail("decision-link-missing", name,
                            f"decision {row['id']!r} links {token!r}, which does not exist", row["line"])

    for proposal in course.proposals:
        report.warn("pending-proposal", name, f"pending proposal in {proposal['section']}: {proposal['text']}",
                    proposal["line"])
    for entry in course.unsupported_boundaries:
        report.warn("boundary-unsupported", name,
                    f"protected boundary {entry['span']!r} cannot be enforced ({entry['reason']})", entry.get("line"))
    return linked


def check_plans(report: Report, legacy_html, course_parser, plan_md, course_present: bool, linked: set[Path],
                plan_cache: dict) -> None:
    specs = report.root / "specs"
    if not specs.is_dir():
        return
    candidates = [*specs.glob("*.html"), *specs.glob("*" + plan_md.SUFFIX)]
    completed_dir = specs / "completed"
    completed_resolved = completed_dir.resolve() if completed_dir.is_dir() else None
    if completed_resolved is not None:
        candidates += [*completed_dir.glob("*" + plan_md.SUFFIX)]
    for path in sorted(candidates):
        path = path.resolve()
        name = report.rel(path)
        markdown = is_markdown(plan_md, path)
        in_completed = completed_resolved is not None and path.parent == completed_resolved
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            report.fail("spec-unreadable", name, f"cannot read plan: {exc}")
            continue
        if markdown:
            parsed, evaluation = get_cached_plan(path, True, legacy_html, plan_md, plan_cache, source)
            kind = classify_markdown(plan_md, parsed, evaluation)
        else:
            parser, _ = get_cached_plan(path, False, legacy_html, plan_md, plan_cache, source)
            kind = classify(legacy_html, parser)
        entry = {"file": name, "classification": kind, "errors": 0, "warnings": 0}
        report.plans.append(entry)
        if not markdown:
            report.warn("legacy-html-plan", name,
                        "HTML plan; convert it and update references to it as planf3's Convert legacy plans section says: "
                        f"python3 {Path(plan_md.__file__)} convert {name}")

        if kind == "legacy":
            reason = "pre-engineering plan: no #acceptance, #coverage, .criterion, or .task"
            report.skipped.append({"file": name, "classification": kind, "reason": reason})
            report.warn("legacy-format", name, f"skipped {reason}")
            continue

        repo_root = report.root if kind == "active" else None
        diagnostics = plan_md.validate(parsed, None, repo_root, include_warnings=True) if markdown else []
        if kind == "retired":
            where = "Status marks" if markdown else "forward refs mark"
            report.skipped.append({"file": name, "classification": kind,
                                   "reason": f"{where} the plan retired or superseded"})
            report.warn("retired-plan", name, f"skipped strict checks: {where} the plan retired or superseded")
            for item in diagnostics:
                report.warn(item.code, name, f"(retired plan, {item.severity}) {item.message}", item.line)
                entry["warnings"] += 1
            continue

        for item in diagnostics:
            if item.severity == "error":
                report.fail(item.code, name, item.message, item.line)
                entry["errors"] += 1
            else:
                report.warn(item.code, name, item.message, item.line)
                entry["warnings"] += 1
        if in_completed and kind == "active":
            ev_state = evaluation["state"]
            report.fail("archived-plan-unfinished", name,
                        f"plan in specs/completed/ is not complete (state={ev_state})")
            entry["errors"] += 1
        if kind != "active":
            continue

        refs = [("Refs", parsed.header.get("refs", ("", 0))[0])] if markdown else \
            [(key, parser.metadata.get(key, "")) for key in ("back refs", "forward refs")]
        for key, value in refs:
            for token in course_parser.path_tokens(value):
                if resolve(token, report.root, path.parent) is None:
                    report.warn("ref-path-missing", name, f"{key} names {token!r}, which does not exist")
                    entry["warnings"] += 1
        if course_present and path not in linked:
            report.warn("unlinked-active-spec", name, f"active plan is not linked from any {COURSE_PATH.as_posix()} Milestone")
            entry["warnings"] += 1


def parse_gitignore_dirs(root: Path) -> tuple[set[str], set[str]]:
    """Parse simple directory ignore rules from root/.gitignore without running git."""
    dir_names: set[str] = set()
    rel_dirs: set[str] = set()
    gitignore = root / ".gitignore"
    if not gitignore.is_file():
        return dir_names, rel_dirs
    try:
        lines = gitignore.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return dir_names, rel_dirs
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("!"):
            continue
        if not line.endswith("/"):
            continue
        anchored = line.startswith("/")
        cleaned = line.lstrip("/").rstrip("/")
        if cleaned.startswith("**/"):
            tail = cleaned[3:]
            if tail and not any(ch in tail for ch in "*?["):
                dir_names.add(tail)
        elif cleaned and not any(ch in cleaned for ch in "*?["):
            if not anchored and "/" not in cleaned:
                dir_names.add(cleaned)
            else:
                rel_dirs.add(cleaned)
    return dir_names, rel_dirs


def has_upgrade_trigger(body: str) -> bool:
    cleaned = re.sub(r"(?:\*/|-->)\s*$", "", body).strip()
    for sep in (";", ","):
        if sep in cleaned:
            left, right = cleaned.split(sep, 1)
            if len(re.findall(r"[A-Za-z0-9]", left)) >= 2 and len(re.findall(r"[A-Za-z0-9]", right)) >= 2:
                return True
    return bool(TRIGGER_WORD_RE.search(cleaned))


def complexity_targets(root: Path, area_paths: list[Path]) -> list[Path]:
    """Return sorted candidate code files for --complexity, skipping vendor/generated and gitignored dirs."""
    gi_names, gi_rels = parse_gitignore_dirs(root)
    skip_names = SKIP_DIRS | gi_names
    seen: set[Path] = set()
    targets: list[Path] = []
    roots = area_paths if area_paths else [root]

    def within_root(path: Path) -> Path | None:
        try:
            resolved = path.resolve()
            resolved.relative_to(root)
        except (OSError, ValueError):
            return None
        return resolved

    def is_ignored_path(resolved: Path, is_file: bool) -> bool:
        rel_parts = resolved.relative_to(root).parts
        dir_parts = rel_parts[:-1] if is_file else rel_parts
        prefix = ""
        for part in dir_parts:
            if part.startswith(".") or part in skip_names:
                return True
            prefix = f"{prefix}/{part}" if prefix else part
            if prefix in gi_rels:
                return True
        return False

    def is_ignored_dir(path: Path) -> bool:
        resolved = within_root(path)
        return resolved is None or is_ignored_path(resolved, is_file=False)

    def add_file(path: Path) -> None:
        resolved = within_root(path)
        if resolved is None or resolved in seen or not resolved.is_file():
            return
        if is_ignored_path(resolved, is_file=True):
            return
        name = resolved.name.lower()
        if name in LOCKFILES or ".min." in name or resolved.suffix.lower() not in CODE_EXTENSIONS:
            return
        seen.add(resolved)
        targets.append(resolved)

    for entry in roots:
        if entry.is_file():
            add_file(entry)
            continue
        if not entry.is_dir() or is_ignored_dir(entry):
            continue
        for current, dirs, files in os.walk(entry):
            cur_path = Path(current)
            dirs[:] = sorted(d for d in dirs if not is_ignored_dir(cur_path / d))
            for filename in sorted(files):
                add_file(cur_path / filename)
    return sorted(targets)


def check_complexity(report: Report, area_paths: list[Path], max_lines: int) -> None:
    """Emit Certain warnings for oversized files and simplicity:/ponytail: shortcut markers."""
    for path in complexity_targets(report.root, area_paths):
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        if b"\x00" in raw[:8192]:
            continue
        try:
            lines = raw.decode("utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        rel = report.rel(path)
        if max_lines > 0 and len(lines) > max_lines:
            report.warn("oversized-file", rel, f"file has {len(lines)} lines (threshold {max_lines})")
        for idx, line in enumerate(lines, 1):
            match = SHORTCUT_RE.match(line)
            if not match:
                continue
            marker, body = match.group(1).lower(), match.group(2).strip()
            if has_upgrade_trigger(body):
                report.warn("shortcut-marker", rel, f"{marker} shortcut: {body}", idx)
            else:
                report.warn("shortcut-no-trigger", rel, f"{marker} shortcut has no upgrade trigger: {body}", idx)


def run(root: Path, siblings: Path = SIBLINGS, complexity: bool = False, max_lines: int = 1000) -> tuple[int, dict]:
    """Audit the repository at root and return (exit code, JSON-ready result)."""
    legacy_html, course_parser, plan_md = load_siblings(siblings)
    root = root.expanduser().resolve()
    if not root.is_dir():
        raise InputError(f"repo root is not a readable directory: {root}")
    if max_lines < 0:
        raise InputError("--max-lines must be >= 0")
    report = Report(root)
    plan_cache: dict = {}
    course_file = root / COURSE_PATH
    linked: set[Path] = set()
    area_paths: list[Path] = []
    course_present = course_file.is_file()
    if course_present:
        try:
            text = course_file.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise InputError(f"cannot read {course_file}: {exc}") from exc
        course = course_parser.parse_course(text, repo_root=root)
        linked = check_course(report, course, course_file, legacy_html, plan_md, plan_cache)
        for row in course.area_map:
            for token in row["paths"]:
                resolved = resolve(token, root, course_file.parent)
                if resolved is not None:
                    area_paths.append(resolved)
    check_plans(report, legacy_html, course_parser, plan_md, course_present, linked, plan_cache)
    if complexity:
        check_complexity(report, area_paths, max_lines)

    counts: dict[str, int] = {}
    for plan in report.plans:
        counts[plan["classification"]] = counts.get(plan["classification"], 0) + 1
    result = {
        "ok": not report.failures,
        "course_file": COURSE_PATH.as_posix() if course_present else None,
        "certain": {"failures": report.failures, "warnings": report.warnings, "skipped": report.skipped},
        "summary": {"failures": len(report.failures), "warnings": len(report.warnings),
                    "skipped": len(report.skipped), "plan_counts": counts, "plans": report.plans},
    }
    return (1 if report.failures else 0), result


def render_text(result: dict) -> str:
    lines = []
    for title, key in (("FAILURES", "failures"), ("WARNINGS", "warnings")):
        items = result["certain"][key]
        if items:
            lines.append(f"{title} ({len(items)}):")
            for item in items:
                where = f"{item['file']}:{item['line']}" if item.get("line") else item["file"]
                lines.append(f"  {item['code']} {where}: {item['message']}")
    if result["certain"]["skipped"]:
        lines.append(f"SKIPPED ({len(result['certain']['skipped'])}):")
        for item in result["certain"]["skipped"]:
            lines.append(f"  {item['file']} [{item['classification']}]: {item['reason']}")
    summary = result["summary"]
    plans = ", ".join(f"{count} {kind}" for kind, count in sorted(summary["plan_counts"].items())) or "no plans"
    verdict = "PASS" if result["ok"] else "FAIL"
    lines.append(f"{verdict}: {summary['failures']} failure(s), {summary['warnings']} warning(s), "
                 f"{summary['skipped']} skipped; plans: {plans}; course: {result['course_file'] or 'none'}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo-root", type=Path, default=Path("."),
                        help="repository to audit (default: current directory); reads <root>/specs/COURSE.md")
    parser.add_argument("--complexity", action="store_true",
                        help="also emit Certain warnings for oversized files and simplicity:/ponytail: shortcut markers")
    parser.add_argument("--max-lines", type=int, default=1000,
                        help="line threshold for --complexity oversized-file warnings (default: 1000; 0 disables)")
    parser.add_argument("--json", action="store_true", dest="json_output", help="print the JSON result")
    args = parser.parse_args(argv)
    try:
        code, result = run(args.repo_root, complexity=args.complexity, max_lines=args.max_lines)
    except InputError as exc:
        print(f"check_drift: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2) if args.json_output else render_text(result))
    return code


if __name__ == "__main__":
    raise SystemExit(main())

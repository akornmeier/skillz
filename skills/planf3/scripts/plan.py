#!/usr/bin/env python3
"""Plan F3 Markdown plans (specs/<name>.plan.md): parse, validate, keep task state, render, convert.

  validate  check the completion contract; exit 1 on any error
  next      print the goal and the first open task with the criteria it serves
  status    summarize progress; --built and --complete exit 1 until done
  set       record a result: x with evidence, or f with a reason
  reset     reopen a task; --stale marks its evidence stale
  archive   move a completed plan to specs/completed/<name>.plan.md
  render    write the HTML review view (--target file, t3 or artifact)
  view      write the review view and open it in the browser
  convert   turn legacy HTML plans into <stem>.plan.md, keeping any that is not a plan or would not validate
  start, finish, gate   mark a build in the transcript; gate is a Claude Code Stop hook

Exit 0 ok, 1 failed check or refused edit, 2 bad input. A valid plan is well formed, not proof
that its criteria pass. Standard library only.
"""

from __future__ import annotations

import argparse
import fnmatch
import html
import json
import posixpath
import re
import subprocess
import sys
import tempfile
import webbrowser
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
VIEW = HERE.parent / "templates" / "view.html"
SUFFIX = ".plan.md"
TAGS = ("agent", "ci", "owner", "post-merge")
MARKERS = {" ": "Open", "x": "Done", "f": "Failed"}
UNPROVEN = ("not run", "pending", "deferred:")
MAX_PLAN_LINES = 200
DATE_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2}(?:[T ][\d:.Z+-]+)?\s*[:,-]?\s*")
FAIL_PREFIX = re.compile(r"^(?:fail|failed|error)(?:\b|[:\s-])", re.I)
UPPER_FAIL = re.compile(r"\bFAIL(?:ED|URES?)?\b")
NONZERO_FAILED_COUNT = re.compile(r"\b[1-9]\d*\s+(?:tests?\s+)?fail(?:ed|ures?)\b", re.I)
EXIT_CODE = re.compile(r"\b(?:exit(?:ed|s)?(?:\s+(?:code|status|with\s+(?:code|status)))?|rc\s*=)\s*:?\s*(\d+)\b", re.I)
RETRY_BEFORE = re.compile(r"\b(?:before\s+(?:fix|repair|edit\w*)|first\s+run|initially|prior\s+run)\b", re.I)
RETRY_AFTER = re.compile(r"(?:^|[;,]\s*|\bthen\s+)(?:(?:the|it)\s+)?(?:after\s+(?:fix|repair|rmdir|add\w*|edit\w*|updating)|rerun|re-run|now\s+\w+)\b", re.I)
PASSED_COUNT = re.compile(r"\b[1-9]\d*\s+(?:tests?\s+)?passed\b", re.I)
ZERO_FAILED = re.compile(r"\b0\s+fail(?:ed|ures?)\b", re.I)
PROSE_EXIT_PREFIX = re.compile(r"\b(?:cover|covers|verif(?:y|ies)|propagate\s+to)\s+$", re.I)
EXPECTED_NO_MATCH = re.compile(r"\b(?:no\s+match(?:es)?|matches\s+nothing|zero\s+matches|0\s+matches)\b", re.I)
START, FINISH = "[planf3:build-start]", "[planf3:build-finish]"

TITLE = re.compile(r"^# Plan:\s*(\S.*?)\s*$")
SECTION = re.compile(r"^## +(\S.*?)\s*$")
PHASE = re.compile(r"^Phase (\d+):\s*(\S.*)$")
TASK = re.compile(r"^### \[([^\]]*)\] (task-[^\s:]+):\s*(\S.*?)\s*$")
CRITERION = re.compile(r"^- \[(ac-[^\s\]]+)\]\s+(\S.*)$")
CRITERION_ID = re.compile(r"(?<![\w-])ac-[\w-]+")
FIELD = re.compile(r"^- (Serves|Depends|Files|Check|Expect|Evidence|Blocked)(?: \(([^)]*)\))?:\s*(.*)$")
HEADER = re.compile(r"^- ([A-Za-z][\w ]*?):\s*(.*)$")
PLAN_FIELD = re.compile(r"^(Non-goals|Constraints|Open decisions):\s*(.*)$")
STATUS_VALUE = re.compile(r"^(active|retired:\s*\S.*|superseded by\s+\S.*)$", re.I)
PATH_TOKEN = re.compile(r"`([^`]+)`(\s*\(new\))?")
AMEND_DATE = re.compile(r"^\s*\d{4}-\d{2}-\d{2}\S*")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
MARKER_LINE = re.compile(r"^\[planf3:build-(start|finish)\] (/[^\n]*?\.plan\.md)[ \t]*$", re.M)
PLAN_CALL = re.compile(r"plan\.py\S*\s+(?:start|finish)\b")


@dataclass(order=True)
class Diagnostic:
    line: int
    code: str
    message: str
    severity: str = "error"


@dataclass
class Check:
    tag: str
    command: str
    line: int
    expect: str | None = None
    evidence: str | None = None
    evidence_line: int = 0
    evidence_cont_lines: list = field(default_factory=list)

    @property
    def proven(self) -> bool:
        return proven(self.evidence, self.expect)


@dataclass
class Task:
    id: str
    title: str
    marker: str
    line: int
    phase: int
    serves: list = field(default_factory=list)
    depends: list | None = None
    files: str = ""
    actions: list = field(default_factory=list)
    checks: list = field(default_factory=list)
    blocked: str | None = None
    blocked_line: int = 0
    first_field: int = 0
    end: int = 0


@dataclass
class Phase:
    number: int
    name: str
    line: int
    description: list = field(default_factory=list)
    tasks: list = field(default_factory=list)


@dataclass
class Plan:
    lines: list
    title: str = ""
    header: dict = field(default_factory=dict)  # lowercased key -> (value, line)
    goal: list = field(default_factory=list)
    criteria: dict = field(default_factory=dict)  # ac id -> text
    criterion_lines: dict = field(default_factory=dict)
    fields: dict = field(default_factory=dict)
    phases: list = field(default_factory=list)
    validation: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    amendments: list = field(default_factory=list)  # [text, line]
    sections: set = field(default_factory=set)
    problems: list = field(default_factory=list)

    @property
    def tasks(self) -> list:
        return [task for phase in self.phases for task in phase.tasks]

    @property
    def checks(self) -> list:
        return [check for task in self.tasks for check in task.checks] + self.validation

    @property
    def status(self) -> str:
        return self.header.get("status", ("active", 0))[0].strip()

    @property
    def active(self) -> bool:
        return self.status.lower() == "active"

    def task(self, identifier: str) -> Task | None:
        return next((task for task in self.tasks if task.id == identifier), None)


def fence_step(fence: str, line: str) -> tuple:
    """(new fence, is fence line): open on ``` or ~~~, close on the same character at least as long."""
    match = FENCE.match(line)
    if not fence:
        return (match.group(1), True) if match else ("", False)
    closes = match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence) and not match.group(2).strip()
    return ("" if closes else fence), True


def normalize(text: str) -> str:
    return " ".join(text.split())


def _split_clauses(text: str) -> list[str]:
    clauses, start, depth = [], 0, 0
    for i, ch in enumerate(text):
        depth += 1 if ch == "(" else (-1 if ch == ")" and depth > 0 else 0)
        if depth == 0 and (ch in ";\n" or (ch == "." and text[i + 1:i + 2] == " ")):
            clauses.append(text[start:i + 1].strip())
            start = i + 1
    if text[start:].strip():
        clauses.append(text[start:].strip())
    return clauses or [text]


def _clause_passed(clause: str, prior_zero: bool = False) -> bool:
    if re.search(r"\b(?:pending|not run|not|never|didn'?t)\b", clause, re.I) or NONZERO_FAILED_COUNT.search(clause):
        return False
    if re.search(r"\bfail(?:ed|s|ure)?\b", clause, re.I) and not ZERO_FAILED.search(clause):
        return False
    codes = [int(m.group(1)) for m in EXIT_CODE.finditer(clause) if clause[:m.start()].count("(") <= clause[:m.start()].count(")")]
    return (0 in codes and all(c == 0 for c in codes)) or (not codes and (bool(PASSED_COUNT.search(clause)) or prior_zero))


def check_state(text: str | None, expect: str | None = None) -> str:
    """Pure-filesystem check state: pending | passed | failed | blocked | waived | stale."""
    value = (text or "").strip()
    if not value:
        return "pending"
    low = value.lower()
    for prefix, state in (("stale:", "stale"), ("blocked:", "blocked"), ("waived:", "waived"), ("waiver:", "waived")):
        if low.startswith(prefix):
            return state
    if low.startswith(UNPROVEN):
        return "pending"
    if FAIL_PREFIX.match(DATE_PREFIX.sub("", value)) or UPPER_FAIL.search(value):
        return "failed"
    expected_codes, clauses = {int(m.group(1)) for m in EXIT_CODE.finditer(expect or "")}, _split_clauses(value)
    in_p = lambda s, p: s[:p].count("(") > s[:p].count(")")
    any_zero = any(int(m.group(1)) == 0 and not in_p(c, m.start()) for c in clauses for m in EXIT_CODE.finditer(c))
    for idx, clause in enumerate(clauses):
        c_zero = any(int(m.group(1)) == 0 and not in_p(clause, m.start()) for m in EXIT_CODE.finditer(clause))
        no_match, retry = bool(EXPECTED_NO_MATCH.search(clause)), RETRY_BEFORE.search(clause)
        after = RETRY_AFTER.search(clause, retry.end()) if retry else None
        prior_zero = any(int(m.group(1)) == 0 and not in_p(c, m.start()) for c in clauses[:idx] for m in EXIT_CODE.finditer(c))
        retry_ok = bool(retry and (bool(after and _clause_passed(clause[after.start():], prior_zero)) or any(RETRY_AFTER.match(c) and _clause_passed(c, prior_zero) for c in clauses[idx + 1:])))
        retry_end = after.start() if after else len(clause)
        for m in EXIT_CODE.finditer(clause):
            code = int(m.group(1))
            if code == 0 or code in expected_codes or (code == 1 and no_match) or (c_zero and in_p(clause, m.start())) or (any_zero and PROSE_EXIT_PREFIX.search(clause[:m.start()])) or (retry_ok and retry.start() <= m.start() < retry_end):
                continue
            return "failed"
        if any(not (retry_ok and retry.start() <= m.start() < retry_end) for m in NONZERO_FAILED_COUNT.finditer(clause)):
            return "failed"
    return "passed"


def proven(text: str | None, expect: str | None = None) -> bool:
    return check_state(text, expect) in ("passed", "waived")


# ---------------------------------------------------------------- parse

def field_line(task: Task | None, checks: list, line: str, number: int, problem):
    """Parse one bullet inside a task (or Validation); return a continuation callback or None."""
    match = FIELD.match(line)
    if task is not None and not task.first_field and line.startswith("- "):
        task.first_field = number
    if not match:
        if task is not None and line.startswith("- "):
            index = len(task.actions)
            task.actions.append(line[2:].strip())
            return lambda more: task.actions.__setitem__(index, f"{task.actions[index]} {more}")
        return None
    key, tag, value = match.group(1), match.group(2), match.group(3).strip()
    if key == "Check":
        tag = (tag or "agent").strip().lower()
        if tag not in TAGS:
            problem(number, "PF3_CHECK_TAG", f"check tag {tag!r} is not one of {', '.join(TAGS)}")
        check = Check(tag, value, number)
        checks.append(check)
        return lambda more: setattr(check, "command", f"{check.command} {more}".strip())
    if key in ("Expect", "Evidence"):
        if not checks:
            problem(number, "PF3_CHECK_FIELD", f"{key} must follow a Check line")
            return None
        check, attribute = checks[-1], key.lower()
        if getattr(check, attribute) is not None:
            problem(number, "PF3_CHECK_FIELD", f"a check has two {key} lines")
        setattr(check, attribute, value)
        if key == "Evidence":
            check.evidence_line = number
            cb = lambda more: setattr(check, attribute, f"{getattr(check, attribute)} {more}".strip())
            cb._ev_check = check
            return cb
        return lambda more: setattr(check, attribute, f"{getattr(check, attribute)} {more}".strip())
    if task is None:
        return None
    if key == "Serves":
        task.serves = [item for item in re.split(r"[,\s]+", value) if item]
        return lambda more: task.serves.extend(item for item in re.split(r"[,\s]+", more) if item)
    if key == "Depends":
        task.depends = [] if value.strip().lower() in {"none", "n/a", "—", "-"} else [item for item in re.split(r"[,\s]+", value) if item]
        return lambda more: task.depends.extend(item for item in re.split(r"[,\s]+", more) if item)
    if key == "Files":
        task.files = value
        return lambda more: setattr(task, "files", f"{task.files} {more}")
    task.blocked, task.blocked_line = value, number
    return lambda more: setattr(task, "blocked", f"{task.blocked} {more}")


def parse(text: str) -> Plan:
    plan = Plan([ln.removesuffix("\r") for ln in (text.removesuffix("\n").split("\n") if text else [])])
    section, phase, task, cont, fence = None, None, None, None, ""
    headings, ids = [], {}

    def problem(number: int, code: str, message: str) -> None:
        plan.problems.append(Diagnostic(number, code, message))

    def register(identifier: str, number: int) -> None:
        if identifier in ids:
            problem(number, "PF3_DUPLICATE_ID", f"duplicate id {identifier!r}")
        else:
            ids[identifier] = number

    for number, raw in enumerate(plan.lines, 1):
        line, stripped = raw.rstrip(), raw.strip()
        fence, fenced = fence_step(fence, line)
        if fenced:
            if section == "notes":
                plan.notes.append(line)
            continue
        if section is None:
            match = TITLE.match(line)
            if match:
                plan.title, section = match.group(1), "header"
                continue
            if stripped:
                section = "header"
        heading = SECTION.match(line)
        if heading:
            headings.append(number)
            task, cont = None, None
            match = PHASE.match(heading.group(1))
            if match:
                phase = Phase(int(match.group(1)), match.group(2), number)
                plan.phases.append(phase)
                section = "phase"
            else:
                section, phase = heading.group(1).lower(), None
            plan.sections.add(section)
            continue
        if section == "phase" and line.startswith("### "):
            headings.append(number)
            cont, match = None, TASK.match(line)
            if not match:
                task = None
                problem(number, "PF3_TASK_HEADING", "task headings look like '### [ ] task-key: title'")
                continue
            marker, identifier, title = match.groups()
            if marker not in MARKERS:
                problem(number, "PF3_MARKER_UNKNOWN", f"{identifier} has marker [{marker}]; use [ ], [x] or [f]")
            register(identifier, number)
            task = Task(identifier, title, marker, number, phase.number)
            phase.tasks.append(task)
            continue
        if cont and stripped and raw[:1] in (" ", "\t"):
            cont(stripped)
            if (evc := getattr(cont, "_ev_check", None)) is not None:
                evc.evidence_cont_lines.append(number)
            continue
        cont = None
        if section == "header":
            match = HEADER.match(line)
            if match:
                plan.header[match.group(1).strip().lower()] = (match.group(2).strip(), number)
        elif section == "goal":
            if stripped:
                plan.goal.append(stripped)
        elif section == "acceptance criteria":
            match, other = CRITERION.match(line), PLAN_FIELD.match(line)
            if match:
                key = match.group(1)
                register(key, number)
                plan.criteria[key], plan.criterion_lines[key] = match.group(2), number
                cont = lambda more, key=key: plan.criteria.__setitem__(key, f"{plan.criteria[key]} {more}")
            elif other:
                key = other.group(1)
                plan.fields[key] = other.group(2)
                cont = lambda more, key=key: plan.fields.__setitem__(key, f"{plan.fields[key]} {more}")
            elif line.startswith("- "):
                problem(number, "PF3_CRITERION_FORMAT", "criteria look like '- [ac-key] observable outcome'")
        elif section == "phase":
            if task is None:
                if stripped:
                    phase.description.append(stripped)
            else:
                cont = field_line(task, task.checks, line, number, problem)
        elif section == "validation":
            cont = field_line(None, plan.validation, line, number, problem)
        elif section == "notes":
            plan.notes.append(line)
        elif section == "amendments" and line.startswith("- "):
            entry = [line[2:].strip(), number]
            plan.amendments.append(entry)
            cont = lambda more, entry=entry: entry.__setitem__(0, f"{entry[0]} {more}")

    for task in plan.tasks:
        later = [number for number in headings if number > task.line]
        end = later[0] - 1 if later else len(plan.lines)
        while end > task.line and not plan.lines[end - 1].strip():
            end -= 1
        task.end = end
    return plan


# ---------------------------------------------------------------- validate

def valid_date(value: str) -> bool:
    try:
        datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def existing_paths(plan: Plan) -> list:
    """(task, path) pairs for listed paths that should already exist; a path marked (new) anywhere is new everywhere."""
    created = {token for task in plan.tasks for token, new in PATH_TOKEN.findall(task.files) if new}
    return [(task, token) for task in plan.tasks for token, _ in PATH_TOKEN.findall(task.files)
            if token not in created and not any(mark in token for mark in "*<>{}~") and not token.startswith("/")]


def compare_previous(plan: Plan, previous: Plan, diagnostics: list) -> None:
    old = [text for text, _ in previous.amendments]
    new = [text for text, _ in plan.amendments]
    if new[:len(old)] != old:
        diagnostics.append(Diagnostic(1, "PF3_AMENDMENT_REWRITTEN",
                                      "earlier amendments must stay unchanged and in order; append new ones at the bottom"))
    appended = [AMEND_DATE.sub("", text) for text in new[len(old):]]
    for key, text in previous.criteria.items():
        current = plan.criteria.get(key)
        if current is not None and normalize(current) == normalize(text):
            continue
        token = re.compile(rf"(?<![\w-]){re.escape(key)}(?![\w-])")
        if not any(token.search(entry) and re.search(r"[A-Za-z0-9]", CRITERION_ID.sub("", entry)) for entry in appended):
            change = "removed" if current is None else "changed"
            diagnostics.append(Diagnostic(plan.criterion_lines.get(key, 1), "PF3_AC_MUTATED",
                                          f"{key} {change} without a new amendment naming it with a reason"))


def validate(plan: Plan, previous: Plan | None = None, repo_root: Path | None = None,
             include_warnings: bool = False) -> list[Diagnostic]:
    diagnostics = list(plan.problems)

    def add(line: int, code: str, message: str) -> None:
        diagnostics.append(Diagnostic(line, code, message))

    if not plan.title:
        add(1, "PF3_TITLE_MISSING", "the first line must be '# Plan: <title>'")
    created, status = plan.header.get("created"), plan.header.get("status")
    if not created:
        add(1, "PF3_HEADER_MISSING", "add a '- Created: YYYY-MM-DD' header bullet")
    elif not valid_date(created[0]):
        add(created[1], "PF3_CREATED_INVALID", "Created must be an ISO date")
    if not status:
        add(1, "PF3_HEADER_MISSING", "add a '- Status: active' header bullet")
    elif not STATUS_VALUE.match(status[0]):
        add(status[1], "PF3_STATUS_INVALID", "Status is 'active', 'retired: <reason>' or 'superseded by <ref>'")

    if plan.active:
        for name in ("goal", "acceptance criteria"):
            if name not in plan.sections:
                add(1, "PF3_SECTION_MISSING", f"missing '## {name.capitalize()}' section")
        if not plan.criteria:
            add(1, "PF3_CRITERIA_MISSING", "add at least one '- [ac-key] outcome' under Acceptance criteria")
        if not plan.tasks:
            add(1, "PF3_TASKS_MISSING", "add at least one '### [ ] task-key: title' under a '## Phase N: name' section")
        served, seen_tasks = set(), set()
        for task in plan.tasks:
            if not task.serves:
                add(task.line, "PF3_TASK_UNCOVERED", f"{task.id} needs '- Serves: ac-...'")
            for key in task.serves:
                served.add(key)
                if key not in plan.criteria:
                    add(task.line, "PF3_SERVES_UNKNOWN", f"{task.id} serves unknown criterion {key!r}")
            for dep in (task.depends or ()):
                if dep not in seen_tasks:
                    add(task.line, "PF3_DEPENDS_INVALID", f"{task.id} depends on {dep!r}, which must name an earlier task")
            seen_tasks.add(task.id)
            if not task.checks:
                add(task.line, "PF3_TASK_CHECK", f"{task.id} needs at least one '- Check (tag): ...'")
            if task.marker == "x" and any(c.tag == "agent" and not c.proven for c in task.checks):
                add(task.line, "PF3_DONE_WITHOUT_EVIDENCE", f"{task.id} is [x] but an agent check has no evidence")
            if task.marker == "f" and not (task.blocked or "").strip():
                add(task.line, "PF3_FAILED_WITHOUT_REASON", f"{task.id} is [f] without '- Blocked: <reason>'")
        for key, line in plan.criterion_lines.items():
            if key not in served:
                add(line, "PF3_CRITERION_UNCOVERED", f"{key} is not served by any task")
        for check in plan.checks:
            if not check.command.strip():
                add(check.line, "PF3_CHECK_FIELD", "a Check needs a command or procedure")
            if not (check.expect or "").strip():
                add(check.line, "PF3_CHECK_FIELD", "a Check needs '- Expect: ...'")
            if not (check.evidence or "").strip():
                add(check.line, "PF3_CHECK_FIELD", "a Check needs '- Evidence: ...' (start with 'Not run.')")
        if include_warnings and len(plan.lines) > MAX_PLAN_LINES:
            diagnostics.append(Diagnostic(1, "PF3_PLAN_LONG",
                                          f"plan has {len(plan.lines)} lines (recommended <= {MAX_PLAN_LINES})",
                                          severity="warning"))
        if repo_root is not None and not any(task.marker == "x" for task in plan.tasks):
            root = repo_root.resolve()
            for task, token in existing_paths(plan):
                target = (root / token).resolve()
                if root not in target.parents or not target.exists():
                    add(task.line, "PF3_EXISTING_FILE_MISSING", f"{task.id} lists {token!r}, which does not exist")
    if previous is not None:
        compare_previous(plan, previous, diagnostics)
    return sorted(diagnostics)


def previous_from_git(path: Path) -> str | None:
    """Committed HEAD version of a tracked plan, or None."""
    try:
        top = subprocess.run(["git", "-C", str(path.parent), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, check=True).stdout.strip()
        relative = path.resolve().relative_to(Path(top).resolve()).as_posix()
        shown = subprocess.run(["git", "-C", top, "show", f"HEAD:{relative}"], capture_output=True, text=True)
    except (OSError, subprocess.CalledProcessError, ValueError):
        return None
    return shown.stdout if shown.returncode == 0 else None


# ---------------------------------------------------------------- state

def evaluate_plan(plan: Plan) -> dict:
    """Pure-filesystem (zero-git) unified completion evaluator for plan.py, check_drift.py, and finish-line."""
    task_results = []
    for task in plan.tasks:
        checks = [{"tag": c.tag, "command": c.command, "state": check_state(c.evidence, c.expect)} for c in task.checks]
        a_st = [item["state"] for item in checks if item["tag"] == "agent"]
        t_st = ("blocked" if task.marker == "f" else "failed" if "failed" in a_st else "stale" if "stale" in a_st
                else "blocked" if "blocked" in a_st else ("waived" if "waived" in a_st else "passed")
                if (task.marker == "x" and all(s in ("passed", "waived") for s in a_st)) else "pending")
        task_results.append({"id": task.id, "marker": task.marker, "state": t_st, "checks": checks})

    val_results = [{"tag": c.tag, "command": c.command, "state": check_state(c.evidence, c.expect)} for c in plan.validation]
    enforced = ([t["state"] for t in task_results] + [c["state"] for t in task_results for c in t["checks"] if c["tag"] in ("agent", "ci")]
                + [c["state"] for c in val_results if c["tag"] in ("agent", "ci")])
    handoff = [(t, c) for t in plan.tasks for c in t.checks if c.tag in ("owner", "post-merge")] + [(None, c) for c in plan.validation if c.tag in ("owner", "post-merge")]
    open_val = [c for c in plan.validation if c.tag == "agent" and not c.proven]
    ci_open = [c for c in plan.checks if c.tag == "ci" and not c.proven]
    checks_built = bool(plan.tasks) and all(t["state"] in ("passed", "waived") for t in task_results) and not open_val
    checks_complete = checks_built and not ci_open
    valid = not any(item.severity == "error" for item in validate(plan))
    overall = ("failed" if "failed" in enforced else "blocked" if "blocked" in enforced else "stale" if "stale" in enforced
               else ("waived" if "waived" in enforced else "passed") if (valid and checks_complete) else "pending")
    return {"state": overall, "valid": valid, "built": valid and checks_built, "complete": valid and checks_complete,
            "tasks": task_results, "validation": val_results, "open_validation": open_val, "ci_open": ci_open, "handoff": handoff}


def one_line(text: str) -> str:
    return normalize(text.replace("\n", " "))


def apply(lines: list, ops: dict) -> str:
    out = []
    for index, line in enumerate(lines):
        out.extend(ops.get(index, [line]))
    return "\n".join(out)


def drop_continuation(lines: list, index: int, ops: dict) -> None:
    following = index + 1
    while following < len(lines) and lines[following][:1] in (" ", "\t") and lines[following].strip():
        ops[following] = []
        following += 1


def save_if_clean(path: Path, before: str, after: str) -> int:
    known = {(item.code, item.message) for item in validate(parse(before)) if item.severity == "error"}
    fresh = [item for item in validate(parse(after)) if item.severity == "error" and (item.code, item.message) not in known]
    if fresh:
        for item in fresh:
            print(f"{item.code} {path}:{item.line} {item.severity}: {item.message}", file=sys.stderr)
        print(f"REFUSED: {path} left unchanged", file=sys.stderr)
        return 1
    path.write_text(after, encoding="utf-8")
    return 0


def evidence_ops(lines: list, pairs: list, ops: dict) -> None:
    for check, value in pairs:
        index = check.evidence_line - 1
        indent = re.match(r"\s*", lines[index]).group(0)
        ops[index] = [f"{indent}- Evidence: {value}"]
        drop_continuation(lines, index, ops)


# ---------------------------------------------------------------- render

def inline(text: str) -> str:
    out = html.escape(text, quote=True)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', out)
    return out


def blocks(lines: list) -> str:
    out, para, items, code, lang, fence = [], [], [], None, "", ""

    def flush() -> None:
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()
        if items:
            out.append("<ul>" + "".join(f"<li>{inline(item)}</li>" for item in items) + "</ul>")
            items.clear()

    for line in lines:
        stripped = line.strip()
        fence, fenced = fence_step(fence, line)
        if fenced:
            if code is None:
                flush()
                code, lang = [], stripped.lstrip("`~").strip()
            elif fence:
                code.append(line)
            else:
                body = html.escape("\n".join(code))
                out.append(f'<pre class="mermaid">{body}</pre>' if lang == "mermaid" else f"<pre><code>{body}</code></pre>")
                code = None
        elif code is not None:
            code.append(line)
        elif line.startswith("#"):
            flush()
            out.append(f"<h3>{inline(line.lstrip('#').strip())}</h3>")
        elif line.startswith("- "):
            if para:
                flush()
            items.append(line[2:])
        elif stripped and line[:1] in (" ", "\t") and items:
            items[-1] += f" {stripped}"
        elif not stripped:
            flush()
        else:
            if items:
                flush()
            para.append(stripped)
    if code is not None:
        out.append(f"<pre><code>{html.escape(chr(10).join(code))}</code></pre>")
    flush()
    return "\n".join(out)


EV_CLASS = {"passed": "done", "waived": "done", "stale": "stale", "failed": "failed", "blocked": "failed", "pending": "pending"}


def render_checks(checks: list) -> str:
    rows = []
    for check in checks:
        state = EV_CLASS[check_state(check.evidence, check.expect)]
        rows.append(f'<div class="check"><div class="check-head"><span class="pill">{html.escape(check.tag)}</span>'
                    f'<span class="cmd">{inline(check.command)}</span></div><dl>'
                    f'<dt>Expect</dt><dd>{inline(check.expect or "")}</dd>'
                    f'<dt>Evidence</dt><dd class="ev ev-{state}">{inline(check.evidence or "Not run.")}</dd></dl></div>')
    return "".join(rows)


T3_CSS = """
:root{--pf-bg:transparent;--pf-card:var(--card);--pf-text:var(--foreground);--pf-muted:var(--muted-foreground);--pf-ok:var(--success);--pf-danger:var(--destructive);--pf-accent:var(--primary);--pf-line:var(--border);--pf-mono:var(--font-mono)}
body{background:none;font-family:var(--font-sans)}
.band{padding-left:0;padding-right:0}
.fig-n,.criteria li,.task{border-radius:var(--radius)}
"""
MERMAID = ('<script src="https://cdnjs.cloudflare.com/ajax/libs/mermaid/10.9.1/mermaid.min.js"></script>'
           '<script>window.mermaid&&mermaid.initialize({startOnLoad:true})</script>')
STATE_CLASS = {" ": "open", "x": "done", "f": "failed"}
NEW_TAG = '<span class="tag">new</span>'


def short(value: str, prefix: str) -> str:
    return value[len(prefix):] if value.startswith(prefix) else value


def render(plan: Plan, target: str = "file", today: str | None = None) -> str:
    tasks = plan.tasks
    served = {key: [task for task in tasks if key in task.serves] for key in plan.criteria}
    serving = {key: {task.id for task in value} for key, value in served.items()}
    state = evaluate_plan(plan)
    done = sum(task.marker == "x" for task in tasks)
    failed = sum(task.marker == "f" for task in tasks)
    agent = sum(check.tag == "agent" for check in plan.checks)
    ci = sum(check.tag == "ci" for check in plan.checks)
    firsts = {phase.tasks[0].id for phase in plan.phases if phase.tasks}

    meta = "".join(f"<div><dt>{html.escape(key.capitalize())}</dt><dd>{inline(value)}</dd></div>"
                   for key, (value, _) in plan.header.items())
    failed_note = f", {failed} failed" if failed else ""
    ci_note = f", {ci} ci" if ci else ""
    figures = (f'<div class="fig-n"><b>{done} of {len(tasks)}</b><span>tasks done{failed_note}</span></div>'
               f'<div class="fig-n"><b>{sum(1 for v in served.values() if v)} of {len(plan.criteria)}</b>'
               f'<span>criteria covered by a task</span></div>'
               f'<div class="fig-n"><b>{agent}</b><span>agent checks gate done{ci_note}; '
               f'{len(state["handoff"])} handed off</span></div>'
               f'<p class="asof">Plan state as of {today or date.today().isoformat()}</p>')

    head_phase = "".join(f'<th colspan="{len(phase.tasks)}" class="ph">Phase {phase.number}</th>'
                         for phase in plan.phases if phase.tasks)
    head_tasks = "".join(f'<th class="tk{" pstart" if task.id in firsts else ""}"><span>{html.escape(short(task.id, "task-"))}</span></th>'
                         for task in tasks)
    rows = []
    for key, text in plan.criteria.items():
        cells = []
        for task in tasks:
            css = "c pstart" if task.id in firsts else "c"
            dot = (f'<span class="dot st-{STATE_CLASS.get(task.marker, "open")}" '
                   f'title="{html.escape(task.id)}: {MARKERS.get(task.marker, "Open")}"></span>') if task.id in serving[key] else ""
            cells.append(f'<td class="{css}">{dot}</td>')
        rows.append(f'<tr><th class="cr"><a href="#{html.escape(key)}"><code>{html.escape(short(key, "ac-"))}</code></a>'
                    f'<span class="ctext">{inline(text)}</span></th>{"".join(cells)}</tr>')

    def link(identifier: str) -> str:
        return f'<a href="#{html.escape(identifier)}">{html.escape(identifier)}</a>'

    criteria = "".join(
        f'<li id="{html.escape(key)}"><code class="key">{html.escape(key)}</code><p>{inline(text)}</p><p class="by">Served by '
        + (", ".join(link(task.id) for task in served[key]) or '<b class="bad">no task</b>') + "</p></li>"
        for key, text in plan.criteria.items())
    fields = "".join(f"<div><dt>{key}</dt><dd>{inline(value)}</dd></div>" for key, value in plan.fields.items())

    phases = []
    for phase in plan.phases:
        count, finished = len(phase.tasks), sum(task.marker == "x" for task in phase.tasks)
        cards = []
        for task in phase.tasks:
            serves = ", ".join(f'<a href="#{html.escape(key)}">{html.escape(short(key, "ac-"))}</a>' for key in task.serves)
            actions = "".join(f"<li>{inline(action)}</li>" for action in task.actions)
            blocked = f'<p class="blocked">Blocked: {inline(task.blocked)}</p>' if task.blocked else ""
            expanded = "" if task.marker == "x" else " open"
            cards.append(f'<details class="task" id="{html.escape(task.id)}"{expanded}><summary>'
                         f'<span class="state st-{STATE_CLASS.get(task.marker, "open")}">{MARKERS.get(task.marker, "Open")}</span>'
                         f'<h3>{inline(task.title)}</h3><code class="key">{html.escape(task.id)}</code></summary>'
                         f'<div class="task-body">{blocked}'
                         f'<dl class="kv"><div><dt>Serves</dt><dd class="mono">{serves}</dd></div>'
                         f'<div><dt>Files</dt><dd>{inline(task.files).replace("(new)", NEW_TAG)}</dd></div></dl>'
                         f'<ul class="actions">{actions}</ul><div class="checks">{render_checks(task.checks)}</div></div></details>')
        description = f'<p class="pdesc">{inline(" ".join(phase.description))}</p>' if phase.description else ""
        percent = round(100 * finished / count) if count else 0
        phases.append(f'<section class="band phase"><div class="wrap"><div class="phead">'
                      f'<h2>Phase {phase.number}: {inline(phase.name)}</h2><div class="prog">'
                      f'<span>{finished} of {count} tasks done</span><i><b style="width:{percent}%"></b></i></div></div>'
                      f'{description}{"".join(cards)}</div></section>')

    handoff = "".join(f'<li><span class="pill">{html.escape(check.tag)}</span> {inline(check.command)} '
                      f'{link(task.id) if task else "(validation)"}</li>' for task, check in state["handoff"])
    amendments = "".join(f"<li>{inline(text)}</li>" for text, _ in plan.amendments) or "<li>None</li>"
    tools = ('<div class="band tools" hidden><div class="wrap"><button type="button" data-open="1">Expand all tasks</button>'
             '<button type="button" data-open="0">Collapse all tasks</button></div></div>\n') if tasks else ""
    body = f"""<section class="band top"><div class="wrap intro">
<div class="lead"><h1>{inline(plan.title)}</h1><dl class="meta">{meta}</dl><p class="goal">{inline(" ".join(plan.goal))}</p></div>
<div class="figs">{figures}</div></div></section>
<section class="band"><div class="wrap"><h2>Coverage</h2>
<p class="legend"><span><i class="dot st-open"></i>open</span><span><i class="dot st-done"></i>done</span><span><i class="dot st-failed"></i>failed</span></p>
<div class="scroll"><table class="matrix" style="--pf-cols:{len(tasks) * 30 + 56}px"><thead><tr><th class="corner" rowspan="2">Criterion</th>{head_phase}</tr><tr>{head_tasks}</tr></thead>
<tbody>{"".join(rows)}</tbody></table></div></div></section>
<section class="band"><div class="wrap"><h2>Acceptance criteria</h2><ol class="criteria">{criteria}</ol><dl class="kv fields">{fields}</dl></div></section>
{tools}{"".join(phases)}
<section class="band"><div class="wrap"><h2>Validation</h2><div class="checks">{render_checks(plan.validation)}</div>
<h2>Handoff</h2><ul class="handoff">{handoff or "<li>None</li>"}</ul></div></section>
<section class="band notes"><div class="wrap"><h2>Notes</h2>{blocks(plan.notes)}
<h2>Amendments</h2><ul>{amendments}</ul></div></section>
"""
    head, _, tail = VIEW.read_text(encoding="utf-8").partition("{{body}}")
    head = head.replace("{{title}}", html.escape(plan.title))
    if target == "t3":
        head = head.replace("</style>", T3_CSS + "</style>", 1)
    if target == "artifact":
        return head + body + tail
    script = MERMAID if any(re.match(r"^ {0,3}(`{3,}|~{3,})\s*mermaid\s*$", line) for line in plan.notes) else ""
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n{head}</head><body>\n'
            f"{body}{tail}{script}</body></html>\n")


# ---------------------------------------------------------------- convert

def convert_html(source: str) -> str:
    """Markdown for a legacy HTML plan; criterion text, task markers and evidence carry over verbatim."""
    sys.path.insert(0, str(HERE))
    import legacy_html as legacy  # noqa: E402  (sibling HTML reader)

    parser = legacy.PlanParser()
    parser.feed(source)
    parser.close()
    if not parser.metadata:
        raise ValueError("it is not a planf3 HTML plan (no <details class=\"meta\"> metadata)")
    elements = parser.elements
    by_id = {element.attrs["id"]: element for element in elements if element.attrs.get("id")}
    text = legacy.normalize_text

    def inside(element, ancestor) -> bool:
        return ancestor is not None and element.within(ancestor)

    def strip_marker(value: str) -> str:
        return re.sub(r"^\[(?:|wip|x|f)\]\s*", "", value, flags=re.I).strip()

    def marker(status: str) -> str:
        return status if status in ("x", "f") else " "

    def action(value: str) -> str:
        return f"- Step: {value}" if FIELD.match(f"- {value}") else f"- {value}"

    title = text("".join(parser.title_parts))
    title = title[len("Plan:"):].strip() if title.lower().startswith("plan:") else title
    meta = parser.metadata
    refs, status = [], "active"
    for key in ("back refs", "forward refs"):
        for part in (piece.strip() for piece in meta.get(key, "").split(";")):
            lowered = part.lower()
            if lowered.startswith("retired:"):
                status = "retired: " + part.split(":", 1)[1].strip()
            elif lowered.startswith("superseded by"):
                status = "superseded by " + part[len("superseded by"):].strip(" :")
            elif part and lowered not in ("none", "none."):
                refs.append(part)
    out = [f"# Plan: {title}", "", f"- Created: {meta.get('created', '') or date.today().isoformat()}",
           f"- Refs: {', '.join(refs) or 'none'}"]

    criteria = [element for element in elements if "criterion" in element.classes]
    tasks = [element for element in elements if "task" in element.classes]
    if not criteria or not tasks:
        status = "retired: pre-criteria plan converted from HTML for history"
    out += [f"- Status: {status}", "", "## Goal", ""]
    for name in ("purpose", "problem", "solution"):
        section = by_id.get(name)
        paragraphs = [text(e.text) for e in elements if e.tag == "p" and inside(e, section)]
        if paragraphs:
            out += [" ".join(paragraphs), ""]

    serves: dict = {}
    links = [e for e in elements if e.tag == "a" and e.attrs.get("href", "").startswith("#")]
    for row in (e for e in elements if e.tag == "tr" and inside(e, by_id.get("coverage"))):
        targets = [link.attrs["href"][1:] for link in links if link.within(row)]
        for task_id in (t for t in targets if t.startswith("task-")):
            serves.setdefault(task_id, []).extend(t for t in targets if t.startswith("ac-") and t not in serves[task_id])

    out += ["## Acceptance criteria", ""]
    out += [f"- [{e.attrs.get('id', '')}] {e.text}" for e in criteria]
    for e in elements:
        if e.tag == "p" and inside(e, by_id.get("acceptance")):
            match = re.match(r"(Non-goals|Constraints|Open decisions):\s*(.*)", e.text)
            if match:
                out += ["", f"{match.group(1)}: {match.group(2)}"]
    out.append("")

    checklist = [e for e in elements if e.tag == "li" and e.parent is not None and "checklist" in e.parent.classes]
    validation = []

    def as_check(item) -> list:
        status = legacy.own_status(parser, item)
        value = strip_marker(text("".join(item.text_parts[:item.nested_list_at])))
        command, _, proves = value.partition(" — ")
        evidence = "Converted: marked [x] in the HTML plan." if status == "x" else "Not run."
        return [f"- Check (agent): {command.strip()}", f"- Expect: {proves.strip() or 'Passes.'}", f"- Evidence: {evidence}"]

    for number, phase in enumerate((e for e in elements if "phase" in e.classes), 1):
        heading = legacy.first_descendant(parser, phase, "h3")
        name = strip_marker(heading.text if heading else f"Phase {number}")
        name = re.sub(r"^Phase\s+\d+\s*:\s*", "", name)
        out += [f"## Phase {number}: {name}", ""]
        description = [text(e.text) for e in elements if e.tag == "p" and e.parent is phase]
        if description:
            out += [" ".join(description), ""]
        for task in (t for t in tasks if t.within(phase)):
            identifier = task.attrs.get("id", "")
            status = legacy.task_status(parser, task)
            heading = legacy.first_descendant(parser, task, "h4")
            name = re.sub(r"^\d+\.\s*", "", strip_marker(heading.text if heading else identifier))
            out += [f"### [{marker(status)}] {identifier}: {name}", ""]
            blocked_at = len(out)
            out.append(f"- Serves: {', '.join(serves.get(identifier, []))}")
            files = next((e.text for e in elements if e.tag == "p" and inside(e, task) and e.text.startswith("Files:")), "")
            if files:
                out.append(f"- Files: {files[len('Files:'):].strip()}")
            verifications = [v for v in elements if "verification" in v.classes and v.within(task)]
            for item in (i for i in checklist if i.within(task) and not any(i.within(v) for v in verifications)):
                out.append(action(strip_marker(text("".join(item.text_parts[:item.nested_list_at])))))
            for interface in (e for e in elements if e.tag == "dl" and "interfaces" in e.classes and e.within(task)):
                terms = [e for e in elements if e.tag in ("dt", "dd") and e.within(interface)]
                out += [action(f"{dt.text}: {dd.text}") for dt, dd in zip(terms[::2], terms[1::2])]
            blocked = ""
            for verification in verifications:
                values = {name: next((e.text for e in elements if e.tag == "dd" and name in e.classes
                                      and e.within(verification)), "") for name in ("cases", "command", "expected", "evidence")}
                evidence = values["evidence"] or "Not run."
                blocked = blocked or (values["evidence"] if status == "f" else "")
                expect = values["expected"] + (f" Cases: {values['cases']}" if values["cases"] else "")
                out += [f"- Check (agent): {values['command']}", f"- Expect: {expect}", f"- Evidence: {evidence}"]
            if status == "f":
                out.insert(blocked_at, f"- Blocked: {blocked or 'converted from [f]'}")
            out.append("")
        validation += [line for item in checklist if item.within(phase) and not any(item.within(t) for t in tasks)
                       for line in as_check(item)]
    validation += [line for item in checklist if inside(item, by_id.get("validation")) for line in as_check(item)]
    if validation:
        out += ["## Validation", ""] + validation + [""]

    notes = by_id.get("notes")
    blocks_tags = {"p", "li", "h2", "h3", "h4", "h5", "pre", "tr", "dt", "dd", "blockquote", "summary"}
    out += ["## Notes", ""]
    for e in elements:
        if e.tag not in blocks_tags or not inside(e, notes):
            continue
        ancestor, skip = e.parent, False
        while ancestor is not None and ancestor is not notes:
            if ancestor.tag in blocks_tags or ancestor.tag in ("figure", "svg"):
                skip = True
            ancestor = ancestor.parent
        if skip:
            continue
        if e.tag == "pre":
            body = "".join(e.text_parts).strip("\n")
            ticks = "`" * max([3] + [len(run) + 1 for run in re.findall(r"`{3,}", body)])
            out += [ticks, body, ticks, ""]
        elif e.tag == "tr":
            cells = [c.text for c in elements if c.tag in ("td", "th") and c.parent is e]
            out.append("- " + " | ".join(cells))
        elif e.tag in ("h2", "h3", "h4", "h5", "summary"):
            out += ["", f"### {e.text}", ""]
        elif e.tag in ("li", "dt"):
            out.append(f"- {e.text}")
        elif e.text:
            out += [e.text, ""]
    out += ["", "## Amendments", ""]
    out += [f"- {header}: {body.strip()}" if body.strip() else f"- {header}"
            for _, header, body in legacy.amendment_entries(parser)]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"


# ---------------------------------------------------------------- commands

def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        print(f"plan.py: cannot read {path}: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc


def fail(message: str) -> int:
    print(f"plan.py: {message}", file=sys.stderr)
    return 2


def report(path: Path, diagnostics: list, as_json: bool) -> int:
    failed = any(item.severity == "error" for item in diagnostics)
    if as_json:
        print(json.dumps({"ok": not failed, "plan": str(path), "diagnostics": [asdict(d) for d in diagnostics]}, indent=2))
    else:
        for item in diagnostics:
            print(f"{item.code} {path}:{item.line} {item.severity}: {item.message}", file=sys.stderr)
        if not failed:
            print(f"VALID: {path} (well formed; criteria still need their checks run)")
    return 1 if failed else 0


def cmd_validate(args) -> int:
    path = args.plan.resolve()
    text = read(path)
    previous = read(args.previous) if args.previous else previous_from_git(path)
    root = args.repo_root.resolve() if args.repo_root else None
    return report(path, validate(parse(text), parse(previous) if previous else None, root, include_warnings=True), args.json)


def cmd_next(args) -> int:
    plan = parse(read(args.plan))
    out = [f"# Plan: {plan.title}", "", "Goal: " + " ".join(plan.goal)]
    out += [f"{key}: {value}" for key, value in plan.fields.items()]
    task = next((t for t in plan.tasks if t.marker == " "), None)
    if task is None:
        state = evaluate_plan(plan)
        out += ["", "No open tasks."]
        if state["open_validation"]:
            out += ["Validation checks without evidence (record with: set <plan> validation x --check N --evidence ...):"]
            out += [f"{plan.validation.index(c) + 1}. {c.command}" for c in state["open_validation"]]
        print("\n".join(out))
        return 0
    out += ["", f"Next task (Phase {task.phase}). Criteria it serves:"]
    out += [f"- [{key}] {plan.criteria.get(key, '(unknown criterion)')}" for key in task.serves]
    out += [""] + plan.lines[task.line - 1:task.end]
    print("\n".join(out))
    return 0


def _norm_file_tok(tok: str) -> str:
    """Normalize a Files: token without stripping leading dots on dotfiles/dotdirs like .github/."""
    t = tok.strip()
    is_dir = t.endswith("/")
    n = posixpath.normpath(t).lstrip("/").rstrip("/")
    if n == ".":
        return ""
    return f"{n}/" if is_dir and n else n


def _paths_overlap(a: str, b: str) -> bool:
    ab, bb = a.rstrip("/"), b.rstrip("/")
    if not ab or not bb or ab == bb or ab.startswith(bb + "/") or bb.startswith(ab + "/"):
        return True
    ag, bg = any(c in ab for c in "*?["), any(c in bb for c in "*?[")
    if not (ag or bg):
        return False
    if fnmatch.fnmatchcase(bb, ab) or fnmatch.fnmatchcase(ab, bb):
        return True
    if (ag and bg) or a.endswith("/") or b.endswith("/"):
        ap_raw, bp_raw = re.split(r"[*?\[]", a, 1)[0], re.split(r"[*?\[]", b, 1)[0]
        return not ap_raw or not bp_raw or ap_raw.startswith(bp_raw) or bp_raw.startswith(ap_raw)
    return False


def ready_tasks(plan: Plan, all_phases: bool = False) -> dict:
    """Return unblocked open tasks and Files: overlap conflicts for safe parallel worktree fan-out."""
    tasks = plan.tasks
    done = {t.id for t in tasks if t.marker == "x"}
    first_open = next((t for t in tasks if t.marker == " "), None)
    active_phase = first_open.phase if first_open is not None else None
    ready, file_sets = [], {}
    for idx, task in enumerate(tasks):
        if task.marker != " ":
            continue
        if not all_phases and active_phase is not None and task.phase != active_phase:
            continue
        deps = ([tasks[idx - 1].id] if idx > 0 else []) if task.depends is None else task.depends
        if all(dep in done for dep in deps):
            toks = [_norm_file_tok(tok) for tok, _ in PATH_TOKEN.findall(task.files) if tok.strip()]
            file_sets[task.id] = toks
            ready.append({"id": task.id, "phase": task.phase, "title": task.title, "depends": list(deps), "files": toks})
    conflicts = []
    for i in range(len(ready)):
        for j in range(i + 1, len(ready)):
            t1, t2 = ready[i]["id"], ready[j]["id"]
            f1, f2 = file_sets[t1], file_sets[t2]
            if not f1 or not f2:
                conflicts.append({"tasks": [t1, t2], "paths": ["<undeclared>"]})
            else:
                hits = [(a, b) for a in f1 for b in f2 if _paths_overlap(a, b)]
                if hits:
                    conflicts.append({"tasks": [t1, t2], "paths": [f"{a} <-> {b}" for a, b in hits]})
    return {"phase": active_phase, "all_phases": all_phases, "ready": ready, "conflicts": conflicts, "parallel_safe": len(ready) > 1 and not conflicts}


def cmd_ready(args) -> int:
    plan = parse(read(args.plan))
    info = dict(plan=str(args.plan), **ready_tasks(plan, all_phases=args.all_phases))
    if args.json:
        print(json.dumps(info, indent=2))
    else:
        if not info["ready"]:
            print("No ready open tasks.")
        else:
            for item in info["ready"]:
                print(f"- {item['id']} (Phase {item['phase']}): {item['title']} [{', '.join(item['files']) or 'no files'}]")
            print(f"Parallel safe: {'yes' if info['parallel_safe'] else 'no'}" + (f" ({len(info['conflicts'])} conflict(s))" if info["conflicts"] else ""))
    return 0


def cmd_status(args) -> int:
    plan = parse(read(args.plan))
    state = evaluate_plan(plan)
    tasks = plan.tasks
    summary = {
        "plan": str(args.plan), "status": plan.status, "state": state["state"],
        "phases": [{"phase": p.number, "name": p.name, "done": sum(t.marker == "x" for t in p.tasks), "tasks": len(p.tasks)}
                   for p in plan.phases],
        "tasks": {t["id"]: t["state"] for t in state["tasks"]},
        "open": [t.id for t in tasks if t.marker == " "],
        "failed": {t.id: t.blocked for t in tasks if t.marker == "f"},
        "validation_open": [c.command for c in state["open_validation"]],
        "ci_open": [c.command for c in state["ci_open"]],
        "handoff": [{"tag": c.tag, "check": c.command, "task": t.id if t else "validation"} for t, c in state["handoff"]],
        "built": state["built"], "complete": state["complete"],
    }
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        lines = [f"{plan.title} ({plan.status})"]
        lines += [f"Phase {p['phase']}: {p['name']}: {p['done']} of {p['tasks']} done" for p in summary["phases"]]
        lines += [f"Open: {', '.join(summary['open']) or 'none'}"]
        lines += [f"Failed: {key}: {why}" for key, why in summary["failed"].items()]
        lines += [f"Validation without evidence: {c}" for c in summary["validation_open"]]
        lines += [f"CI pending: {c}" for c in summary["ci_open"]]
        lines += [f"Handoff ({h['tag']}, {h['task']}): {h['check']}" for h in summary["handoff"]]
        lines += [f"Built: {'yes' if state['built'] else 'no'}; complete: {'yes' if state['complete'] else 'no'}; state: {state['state']}"]
        print("\n".join(lines))
    if args.complete:
        return 0 if state["complete"] else 1
    if args.built:
        return 0 if state["built"] else 1
    return 0


def cmd_set(args) -> int:
    path = args.plan.resolve()
    text = read(path)
    plan, lines = parse(text), text.split("\n")
    evidence = [one_line(value) for value in args.evidence or []]
    if args.task == "validation":
        task, checks = None, plan.validation
        if args.state != "x" or not evidence:
            return fail("validation checks take x with --evidence")
    else:
        task = plan.task(args.task)
        if task is None:
            return fail(f"no task {args.task!r} in {path}")
        checks = task.checks
    if args.check is not None:
        if len(evidence) != 1 or not 1 <= args.check <= len(checks):
            return fail(f"--check takes one --evidence and a number from 1 to {len(checks)}")
        pairs = [(checks[args.check - 1], evidence[0])]
    else:
        waiting = [check for check in checks if check.tag == "agent" and not check.proven]
        if len(evidence) > len(waiting):
            return fail(f"{len(evidence)} --evidence values for {len(waiting)} agent checks without evidence; use --check N")
        pairs = list(zip(waiting, evidence))
    if any(not check.evidence_line for check, _ in pairs):
        return fail("a target check has no Evidence line to update")
    if args.state == "f" and not (args.reason or "").strip():
        return fail("f needs --reason")
    ops: dict = {}
    evidence_ops(lines, pairs, ops)
    if task is not None:
        heading = re.sub(r"^### \[[^\]]*\]", f"### [{args.state}]", lines[task.line - 1], count=1)
        ops[task.line - 1] = [heading]
        if args.state == "x" and task.blocked_line:
            ops[task.blocked_line - 1] = []
            drop_continuation(lines, task.blocked_line - 1, ops)
        if args.state == "f":
            blocked = f"- Blocked: {one_line(args.reason)}"
            if task.blocked_line:
                ops[task.blocked_line - 1] = [blocked]
                drop_continuation(lines, task.blocked_line - 1, ops)
            elif task.first_field:
                index = task.first_field - 1
                ops[index] = [blocked] + ops.get(index, [lines[index]])
            else:
                ops[task.line - 1] = [heading, "", blocked]
    status = save_if_clean(path, text, apply(lines, ops))
    if status == 0:
        print(f"{args.task}: {'[' + args.state + ']' if task else 'validation'} recorded in {path}")
    return status


def cmd_reset(args) -> int:
    path = args.plan.resolve()
    text = read(path)
    plan, lines = parse(text), text.split("\n")
    task = plan.task(args.task)
    if task is None:
        return fail(f"no task {args.task!r} in {path}")
    ops = {task.line - 1: [re.sub(r"^### \[[^\]]*\]", "### [ ]", lines[task.line - 1], count=1)]}
    if task.blocked_line:
        ops[task.blocked_line - 1] = []
        drop_continuation(lines, task.blocked_line - 1, ops)
    if args.stale:
        evidence_ops(lines, [(c, f"Stale: {one_line(c.evidence)}") for c in task.checks if c.proven], ops)
    path.write_text(apply(lines, ops), encoding="utf-8")
    print(f"{task.id}: reopened{' with stale evidence' if args.stale else ''} in {path}")
    return 0


def _rewrite_course_milestone_spec(course_path: Path, filename: str, new_rel: str) -> bool:
    """Update only Milestone table Spec cells resolving to specs/<filename> without touching Notes or governed sections."""
    if not course_path.is_file() or course_path.is_symlink():
        return False
    pat = re.compile(rf"(?<![\w/.-])(?:\./)?(?:specs/)?{re.escape(filename)}(?![\w/.-])")
    lines = course_path.read_bytes().decode("utf-8").splitlines(keepends=True)
    in_ms, spec_col, changed, out = False, None, False, []
    for line in lines:
        s = line.strip()
        if s.startswith("## "):
            in_ms, spec_col = "milestone" in s.lower(), None
        elif in_ms and s.startswith("|"):
            nl = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else "")
            parts = re.split(r"(?<!\\)\|", line.rstrip("\r\n"))
            if spec_col is None:
                spec_col = next((i for i, c in enumerate(parts) if c.strip().strip("`*_ ").lower().startswith("spec")), -1)
            elif 0 < spec_col < len(parts) and not re.fullmatch(r"[\s:-]+", parts[spec_col]):
                updated = pat.sub(new_rel, parts[spec_col])
                if updated != parts[spec_col]:
                    parts[spec_col], changed = updated, True
                    line = "|".join(parts) + nl
        out.append(line)
    if changed:
        course_path.write_bytes("".join(out).encode("utf-8"))
    return changed


def cmd_archive(args) -> int:
    raw = args.plan
    if raw.is_symlink() or raw.parent.is_symlink() or not raw.name.endswith(SUFFIX):
        return fail(f"{raw}: archive requires a non-symlink {SUFFIX} plan")
    specs_dir = raw.parent.resolve()
    if specs_dir.name == "completed":
        return fail(f"{raw} is already archived in completed/")
    if specs_dir.name != "specs":
        return fail(f"{raw}: archive requires a direct specs/<name>{SUFFIX} path")
    path = specs_dir / raw.name
    if path.is_symlink():
        return fail(f"{path}: refusing to archive a symlink")
    state = evaluate_plan(parse(read(path)))
    if not state["complete"]:
        print(f"REFUSED: {path} is not complete (state={state['state']}; built={state['built']}, complete={state['complete']})", file=sys.stderr)
        return 1
    completed_dir = specs_dir / "completed"
    dest = completed_dir / path.name
    if completed_dir.is_symlink() or dest.exists() or dest.is_symlink():
        return fail(f"{dest}: destination already exists or completed/ is a symlink")
    completed_dir.mkdir(exist_ok=True)
    if completed_dir.resolve() != specs_dir / "completed":
        return fail(f"{completed_dir}: destination escapes specs/completed/")
    path.rename(dest)
    old_rel, new_rel = f"specs/{path.name}", f"specs/completed/{path.name}"
    updated = _rewrite_course_milestone_spec(specs_dir / "COURSE.md", path.name, new_rel)
    print(f"ARCHIVED: {path} -> {dest}")
    if updated:
        print(f"UPDATED: specs/COURSE.md ({old_rel} -> {new_rel})")
    return 0


def cmd_render(args) -> int:
    print(write_view(args.plan.resolve(), args.target, args.out))
    return 0


def cmd_view(args) -> int:
    out = write_view(args.plan.resolve(), "file", None)
    print(out)
    if not webbrowser.open(out.as_uri()):
        print("plan.py: could not open a browser; open the file above", file=sys.stderr)
    return 0


def write_view(path: Path, target: str, out: Path | None) -> Path:
    out = out or Path(tempfile.gettempdir()) / f"{path.name[:-len(SUFFIX)] if path.name.endswith(SUFFIX) else path.stem}-{target}.html"
    out.write_text(render(parse(read(path)), target), encoding="utf-8")
    return out


def cmd_convert(args) -> int:
    return max([convert_one(path.resolve(), args.keep) for path in args.plans])


def convert_one(path: Path, keep: bool) -> int:
    if path.suffix != ".html":
        return fail(f"{path}: convert takes a legacy .html plan")
    target = path.with_name(path.stem + SUFFIX)
    if target.exists():
        return fail(f"{target} already exists")
    try:
        markdown = convert_html(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as exc:
        return fail(f"{path} kept; cannot read it: {exc}")
    except ValueError as exc:
        return fail(f"{path} kept; {exc}")
    diagnostics = validate(parse(markdown))
    if any(item.severity == "error" for item in diagnostics):
        report(target, diagnostics, False)
        print(f"REFUSED: {path} kept; conversion does not validate", file=sys.stderr)
        return 1
    size = path.stat().st_size
    target.write_text(markdown, encoding="utf-8")
    if not keep:
        path.unlink()
    print(f"CONVERTED: {path.name} ({size} bytes) -> {target.name} ({len(markdown.encode())} bytes)")
    return 0


def cmd_start(args) -> int:
    path = args.plan.resolve()
    diagnostics = validate(parse(read(path)))
    if any(item.severity == "error" for item in diagnostics):
        return report(path, diagnostics, False)
    print(f"{START} {path}")
    return 0


def cmd_finish(args) -> int:
    path = args.plan.resolve()
    args.json = args.built = args.complete = False
    cmd_status(args)
    print(f"{FINISH} {path}")
    return 0


def build_markers(transcript: str) -> list:
    """(kind, path) per marker line printed by a `plan.py start` or `finish` tool call in a Claude Code
    transcript (JSONL). Markers quoted in chat or in other tools' output do not count."""
    if START not in transcript:
        return []
    records = []
    for line in transcript.splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        message = record.get("message") if isinstance(record, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if isinstance(content, list):
            records.append((record.get("type"), [item for item in content if isinstance(item, dict)]))
    calls = {item.get("id") for kind, items in records if kind == "assistant" for item in items
             if item.get("type") == "tool_use" and isinstance(item.get("input"), dict)
             and PLAN_CALL.search(str(item["input"].get("command", "")))}
    markers = []
    for kind, items in records:
        for item in items:
            if kind != "user" or item.get("type") != "tool_result" or item.get("tool_use_id") not in calls:
                continue
            body = item.get("content")
            for part in [body] if isinstance(body, str) else body if isinstance(body, list) else []:
                text = part if isinstance(part, str) else part.get("text", "") if isinstance(part, dict) else ""
                markers += [(match.group(1), match.group(2)) for match in MARKER_LINE.finditer(str(text))]
    return markers


def cmd_gate(_args) -> int:
    """Claude Code Stop hook: block while this session's active build has open tasks; fail open."""
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        transcript = Path(str(payload["transcript_path"])).expanduser().read_text(encoding="utf-8", errors="replace")
        markers = build_markers(transcript)
        starts = [index for index, (kind, _) in enumerate(markers) if kind == "start"]
        if not starts or ("finish", markers[starts[-1]][1]) in markers[starts[-1] + 1:]:
            return 0
        plan_path = Path(markers[starts[-1]][1])
        plan = parse(plan_path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001  (a broken hook must never trap a session)
        return 0
    waiting = [task.id for task in plan.tasks if task.marker == " "]
    if not waiting:
        return 0
    print(f"planf3 build of {plan_path} still has {len(waiting)} open task(s): {', '.join(waiting)}. "
          f"Continue with `plan.py next {plan_path}`. If a task cannot be finished, record why with "
          f"`plan.py set {plan_path} <task> f --reason \"...\"`. When every task is [x] or [f], run "
          f"`plan.py finish {plan_path}`.", file=sys.stderr)
    return 2


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name: str, handler, plan: bool = True):
        sub = commands.add_parser(name)
        if plan:
            sub.add_argument("plan", type=Path)
        sub.set_defaults(handler=handler)
        return sub

    sub = command("validate", cmd_validate)
    sub.add_argument("--previous", type=Path, help="earlier version to compare (default: git HEAD when tracked)")
    sub.add_argument("--repo-root", type=Path, help="check listed existing files until the first task is done")
    sub.add_argument("--json", action="store_true")
    command("next", cmd_next)
    sub = command("ready", cmd_ready)
    sub.add_argument("--all-phases", action="store_true", help="include unblocked tasks from later phases")
    sub.add_argument("--json", action="store_true")
    sub = command("status", cmd_status)
    sub.add_argument("--built", action="store_true", help="exit 1 until every task is [x] and agent validation has evidence")
    sub.add_argument("--complete", action="store_true", help="--built plus every ci check has evidence")
    sub.add_argument("--json", action="store_true")
    sub = command("set", cmd_set)
    sub.add_argument("task", help="task id, or 'validation' for plan-level checks")
    sub.add_argument("state", choices=("x", "f"))
    sub.add_argument("--evidence", action="append", help="observed result; repeat for several agent checks")
    sub.add_argument("--check", type=int, help="1-based check number within the task")
    sub.add_argument("--reason", help="why the task is blocked (with f)")
    sub = command("reset", cmd_reset)
    sub.add_argument("task")
    sub.add_argument("--stale", action="store_true", help="prefix recorded evidence with 'Stale:'")
    command("archive", cmd_archive)
    sub = command("render", cmd_render)
    sub.add_argument("--out", type=Path)
    sub.add_argument("--target", choices=("file", "t3", "artifact"), default="file")
    command("view", cmd_view)
    sub = command("convert", cmd_convert, plan=False)
    sub.add_argument("plans", nargs="+", type=Path, metavar="plan", help="legacy .html plans, e.g. specs/*.html")
    sub.add_argument("--keep", action="store_true", help="keep the HTML file")
    command("start", cmd_start)
    command("finish", cmd_finish)
    command("gate", cmd_gate, plan=False)
    args = parser.parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())

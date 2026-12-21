"""Unit tests for check_drift.py using temporary repositories; standard library only."""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_drift.py"
SPEC = importlib.util.spec_from_file_location("check_drift", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
check_drift = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = check_drift
SPEC.loader.exec_module(check_drift)
_, course_parser, _ = check_drift.load_siblings()


def status(mark: str | None) -> str:
    return "" if mark is None else f'<code class="status">[{mark}]</code> '


def plan(tasks=("",), back: str = "None", forward: str = "None", files: str = "src/app.py",
         amendments: str = "", drop: str | None = None) -> str:
    """Compact modern plan; tasks lists each task's h4 status ('', 'wip', 'x', 'f', or None for unmarked)."""
    task_html, task_links, verify_links = [], [], []
    for index, mark in enumerate(tasks, 1):
        evidence = "Ran it; exit 0." if mark == "x" else "Not run."
        task_html.append(
            f'<div class="task" id="task-{index}"><h4>{status(mark)}Task {index}</h4>'
            f'<div class="verification" id="verify-{index}"><dl>'
            f'<dt>Cases</dt><dd class="cases">Case {index}.</dd>'
            f'<dt>Command</dt><dd class="command">make test</dd>'
            f'<dt>Expected</dt><dd class="expected">Exit 0.</dd>'
            f'<dt>Evidence</dt><dd class="evidence">{evidence}</dd></dl></div></div>')
        task_links.append(f'<a href="#task-{index}">T{index}</a>')
        verify_links.append(f'<a href="#verify-{index}">V{index}</a>')
    source = f"""<!doctype html><html lang="en"><head><title>Fixture</title>
<style>:root {{ --bg: #000; --paper-2: #000; --ink: #fff; --muted: #fff;
--soft: #fff; --rule: #fff; --accent: #fff; --accent-tint: #000; }}</style>
</head><body><details class="meta"><summary>Metadata</summary><dl>
<dt>created</dt><dd>2026-01-01T00:00:00Z</dd><dt>modified</dt><dd>None</dd>
<dt>commits</dt><dd>None</dd><dt>agent name</dt><dd>Fixture</dd>
<dt>session id</dt><dd>Fixture</dd><dt>back refs</dt><dd>{back}</dd>
<dt>forward refs</dt><dd>{forward}</dd></dl></details>
<section id="purpose">Purpose.</section><section id="problem">Problem.</section>
<section id="solution">Solution.</section>
<section id="acceptance"><ul><li class="criterion" id="ac-main">It works.</li></ul></section>
<section id="coverage"><table><tbody><tr><td><a href="#ac-main">AC</a></td>
<td>{' '.join(task_links)}</td><td>{' '.join(verify_links)}</td></tr></tbody></table></section>
<section id="files"><ul><li><span class="tag existing">existing</span> <code>{files}</code></li></ul></section>
<section id="phases"><div class="phase"><h3>Phase 1</h3>{''.join(task_html)}</div></section>
<section id="validation">make test</section><section id="notes">None.</section>
<section id="amendments">{amendments}</section></body></html>"""
    if drop:
        source = source.replace(f'id="{drop}"', f'id="removed-{drop}"')
    return source


def md_plan(markers=(" ",), status: str = "active", refs: str = "none", files: str = "src/app.py",
            criteria: bool = True) -> str:
    """Compact Markdown plan; markers lists each task's marker (' ', 'x' or 'f')."""
    tasks = []
    for index, mark in enumerate(markers, 1):
        blocked = "- Blocked: waiting on access.\n" if mark == "f" else ""
        evidence = "Ran it; exit 0." if mark == "x" else "Not run."
        tasks.append(f"### [{mark}] task-{index}: Task {index}\n\n{blocked}- Serves: ac-main\n- Files: `{files}`\n"
                     f"- Check (agent): `make test`\n- Expect: Exit 0.\n- Evidence: {evidence}\n")
    criterion = "- [ac-main] It works.\n" if criteria else ""
    return (f"# Plan: Fixture\n\n- Created: 2026-01-01\n- Refs: {refs}\n- Status: {status}\n\n## Goal\n\nPurpose.\n\n"
            f"## Acceptance criteria\n\n{criterion}\n## Phase 1: Build\n\n" + "\n".join(tasks)
            + "\n## Notes\n\nNone.\n\n## Amendments\n")


LEGACY = """<!doctype html><html><head><title>Old plan</title><style>body {}</style></head>
<body><h1>Old plan</h1><section id="summary"><p>Do the thing.</p></section>
<ol><li>Step one</li><li>Step two</li></ol></body></html>"""

COURSE = """# Course

## North Star
Keep fixtures honest.

## Milestones
| Milestone | Status | Spec | Notes |
|---|---|---|---|
{milestones}

## Area & Verification Map
| Area | Paths | Verification | Invariants |
|---|---|---|---|
{areas}

## Decision Log
| ID | Date | Status | Decision | ADR |
|---|---|---|---|---|
{decisions}

## Proposals
{proposals}
"""


def amendment(summary: str, body: str) -> str:
    return f"<details><summary>{summary}</summary><p>{body}</p></details>"


class Repo:
    def __init__(self, directory: str) -> None:
        self.root = Path(directory)
        (self.root / "src").mkdir()
        (self.root / "src" / "app.py").write_text("", encoding="utf-8")
        (self.root / "specs").mkdir()

    def spec(self, name: str, source: str) -> None:
        (self.root / "specs" / name).write_text(source, encoding="utf-8")

    def course(self, milestones: str = "| M1 | Active | specs/active.html | — |",
               areas: str = "| Core | `src/` | `make test` | — |",
               decisions: str = "| D-001 | 2026-01-01 | Accepted | Use src | — |",
               proposals: str = "None yet.") -> None:
        text = COURSE.format(milestones=milestones, areas=areas, decisions=decisions, proposals=proposals)
        (self.root / "specs" / "COURSE.md").write_text(text, encoding="utf-8")


class CheckDriftTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Repo(self.tmp.name)

    def run_check(self) -> tuple[int, dict]:
        return check_drift.run(self.repo.root)

    @staticmethod
    def codes(result: dict, bucket: str) -> list[str]:
        return [item["code"] for item in result["certain"][bucket]]

    def classification(self, result: dict, name: str) -> str:
        return next(plan["classification"] for plan in result["summary"]["plans"] if plan["file"] == f"specs/{name}")

    def test_healthy_repo_with_course_and_active_plan(self) -> None:
        self.repo.spec("active.html", plan())
        self.repo.course()
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertTrue(result["ok"])
        self.assertEqual(result["course_file"], "specs/COURSE.md")
        self.assertEqual(result["certain"]["failures"], [])
        self.assertEqual(self.codes(result, "warnings"), ["legacy-html-plan"])
        self.assertEqual(result["certain"]["skipped"], [])

    def test_repo_without_course(self) -> None:
        self.repo.spec("active.html", plan())
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertIsNone(result["course_file"])
        self.assertNotIn("unlinked-active-spec", self.codes(result, "warnings"))

    def test_repo_without_specs_directory(self) -> None:
        shutil.rmtree(self.repo.root / "specs")
        self.assertEqual(self.run_check()[0], 0)

    def test_legacy_plan_skipped_with_warning(self) -> None:
        self.repo.spec("legacy.html", LEGACY)
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual(self.codes(result, "warnings"), ["legacy-html-plan", "legacy-format"])
        self.assertEqual(result["certain"]["skipped"][0]["classification"], "legacy")

    def test_html_plan_is_classified_not_validated(self) -> None:
        self.repo.spec("broken.html", plan(drop="coverage"))
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual(self.classification(result, "broken.html"), "active")
        self.assertEqual(self.codes(result, "warnings"), ["legacy-html-plan"])
        self.assertEqual(result["certain"]["skipped"], [])

    def test_completed_plan_with_moved_files_passes(self) -> None:
        self.repo.spec("done.html", plan(tasks=("x", "x"), files="src/moved_away.py",
                                         back="old/history.md"))
        self.repo.spec("active.html", plan())
        self.repo.course()
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual(self.classification(result, "done.html"), "completed")
        self.assertEqual(self.codes(result, "warnings"), ["legacy-html-plan", "legacy-html-plan"])

    def test_completed_plan_missing_criteria_fails(self) -> None:
        self.repo.spec("done.plan.md", md_plan(markers=("x",), criteria=False))
        self.repo.course(milestones="| M1 | Done | specs/done.plan.md | — |")
        code, result = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(self.classification(result, "done.plan.md"), "active")
        self.assertIn("PF3_CRITERIA_MISSING", self.codes(result, "failures"))
        self.assertIn("milestone-done-mismatch", self.codes(result, "warnings"))

    def test_retired_plan_via_appended_forward_refs(self) -> None:
        self.repo.spec("old.html", plan(forward="None; Retired: replaced by the new flow",
                                        files="src/gone.py", drop="coverage"))
        self.repo.course()
        self.repo.spec("active.html", plan())
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual(self.classification(result, "old.html"), "retired")
        self.assertIn("retired-plan", self.codes(result, "warnings"))
        self.assertNotIn("unlinked-active-spec", self.codes(result, "warnings"))

    def test_retired_plan_shaped_like_file_pr_haiku(self) -> None:
        forward = ('PR https://example.test/skillz/pull/5; repair evidence /tmp/repair.log; '
                   'superseded by skills/file-pr/SKILL.md "Bug review" (branch refactor/file-pr-simple-review)')
        self.repo.spec("file-pr-haiku-local-review.html", plan(tasks=("x",) * 7 + ("f",), forward=forward,
                                                               back="missing/pilot.html"))
        self.repo.course()
        self.repo.spec("active.html", plan())
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual(self.classification(result, "file-pr-haiku-local-review.html"), "retired")
        self.assertEqual(self.codes(result, "failures"), [])
        self.assertNotIn("unlinked-active-spec", self.codes(result, "warnings"))
        self.assertNotIn("ref-path-missing", self.codes(result, "warnings"))

    def test_amendments_mentioning_retirement_stay_active(self) -> None:
        entries = (
            amendment("2026-10-27: Superseded test fixture", "Replaced the fixture."),
            amendment("2026-10-28", "Retired the ac-old-flow criterion."),
            amendment("Retired: ac-old-flow", "The criterion no longer applies, so it is retired."),
        )
        for entry in entries:
            with self.subTest(entry=entry):
                self.repo.spec("active.html", plan(amendments=entry))
                code, result = self.run_check()
                self.assertEqual(code, 0)
                self.assertEqual(self.classification(result, "active.html"), "active")

    def test_forward_refs_without_standalone_retirement_segment_stay_active(self) -> None:
        for forward in ("PR #4, retired: later maybe", "Superseded by", "notes; not superseded by anything"):
            with self.subTest(forward=forward):
                self.repo.spec("active.html", plan(forward=forward))
                self.assertEqual(self.classification(self.run_check()[1], "active.html"), "active")

    def test_failed_task_keeps_plan_active(self) -> None:
        self.repo.spec("active.html", plan(tasks=("x", "x", "f")))
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual(self.classification(result, "active.html"), "active")

    def test_unmarked_or_wip_task_keeps_plan_active(self) -> None:
        for tasks in (("x", None), ("x", "wip")):
            with self.subTest(tasks=tasks):
                self.repo.spec("active.html", plan(tasks=tasks))
                self.assertEqual(self.classification(self.run_check()[1], "active.html"), "active")

    def test_unstarted_plan_with_missing_existing_file_fails(self) -> None:
        self.repo.spec("active.plan.md", md_plan(files="src/missing.py"))
        code, result = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("PF3_EXISTING_FILE_MISSING", self.codes(result, "failures"))

    def test_started_plan_stops_checking_existing_files(self) -> None:
        self.repo.spec("active.plan.md", md_plan(markers=("x", " "), files="src/missing.py"))
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertNotIn("PF3_EXISTING_FILE_MISSING", self.codes(result, "failures") + self.codes(result, "warnings"))

    def test_milestone_multi_spec_missing_path_fails(self) -> None:
        self.repo.spec("active.html", plan())
        self.repo.course(milestones="| M1 | Active | specs/active.html, specs/missing.html | — |")
        code, result = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(self.codes(result, "failures"), ["milestone-spec-missing"])
        self.assertIn("specs/missing.html", result["certain"]["failures"][0]["message"])

    def test_milestone_done_with_unfinished_or_failed_tasks_warns(self) -> None:
        for tasks in (("x", "f"), ("x", ""), ("x", "wip"), ("x", None)):
            with self.subTest(tasks=tasks):
                self.repo.spec("active.html", plan(tasks=tasks))
                self.repo.course(milestones="| M1 | Done | specs/active.html | — |")
                code, result = self.run_check()
                self.assertEqual(code, 0)
                self.assertIn("milestone-done-mismatch", self.codes(result, "warnings"))

    def test_milestone_active_with_all_tasks_done_warns(self) -> None:
        self.repo.spec("done.html", plan(tasks=("x", "x")))
        self.repo.course(milestones="| M1 | Active | specs/done.html | — |")
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertIn("milestone-open-mismatch", self.codes(result, "warnings"))

    def test_milestone_unknown_status_warns(self) -> None:
        self.repo.spec("active.html", plan())
        self.repo.course(milestones="| M1 | Someday | specs/active.html | — |")
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertIn("milestone-status-unknown", self.codes(result, "warnings"))

    def test_area_map_missing_path_fails(self) -> None:
        self.repo.spec("active.html", plan())
        self.repo.course(areas="| Core | `src/`, `lib/missing.py` | `make test` | — |")
        code, result = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(self.codes(result, "failures"), ["area-path-missing"])

    def test_area_map_ignores_verification_column_and_external_paths(self) -> None:
        self.repo.spec("active.html", plan())
        areas = ("| Core | `src/app.py` C:/temp/a.py ~/notes/x.md /etc/hosts.txt https://x.test/a.md "
                 "| `pytest --cov=lib/ tests/missing_test.py` | Keep docs/missing.md intact |")
        self.repo.course(areas=areas)
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual(result["certain"]["failures"], [])

    def test_duplicate_decision_id_fails(self) -> None:
        self.repo.spec("active.html", plan())
        self.repo.course(decisions="| D-001 | 2026-01-01 | Accepted | One | — |\n"
                                   "| D-001 | 2026-01-02 | Accepted | Two | — |")
        code, result = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(self.codes(result, "failures"), ["decision-id-duplicate"])

    def test_broken_superseded_by_fails(self) -> None:
        self.repo.spec("active.html", plan())
        self.repo.course(decisions="| D-001 | 2026-01-01 | Superseded by D-009 | One | — |")
        code, result = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(self.codes(result, "failures"), ["decision-superseded-missing"])

    def test_valid_superseded_by_passes(self) -> None:
        self.repo.spec("active.html", plan())
        self.repo.course(decisions="| D-001 | 2026-01-01 | Superseded by D-002 | One | — |\n"
                                   "| D-002 | 2026-01-02 | Accepted | Two | — |")
        self.assertEqual(self.run_check()[0], 0)

    def test_broken_adr_link_fails(self) -> None:
        self.repo.spec("active.html", plan())
        self.repo.course(decisions="| D-001 | 2026-01-01 | Accepted | One | [ADR](docs/adr/0001-one.md) |")
        code, result = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(self.codes(result, "failures"), ["decision-link-missing"])
        (self.repo.root / "docs" / "adr").mkdir(parents=True)
        (self.repo.root / "docs" / "adr" / "0001-one.md").write_text("Status: Accepted\n", encoding="utf-8")
        self.assertEqual(self.run_check()[0], 0)

    def test_milestone_spec_path_keeps_underscores(self) -> None:
        self.repo.spec("add_login.html", plan())
        self.repo.spec("_draft.html", plan())
        self.repo.course(milestones="| M1 | Active | `specs/add_login.html`, **specs/_draft.html** | — |")
        code, result = self.run_check()
        self.assertEqual(code, 0, result["certain"]["failures"])
        self.assertNotIn("unlinked-active-spec", self.codes(result, "warnings"))

    def test_relative_adr_links_resolve_to_repo_paths(self) -> None:
        self.repo.spec("active.html", plan())
        self.repo.course(decisions="| D-001 | 2026-01-01 | Accepted | One | [ADR](../docs/adr/0001-one.md) |\n"
                                   "| D-002 | 2026-01-02 | Accepted | Two | `./docs/adr/0002-two.md` |")
        (self.repo.root / "docs" / "adr").mkdir(parents=True)
        for name in ("0001-one.md", "0002-two.md"):
            (self.repo.root / "docs" / "adr" / name).write_text("Status: Accepted\n", encoding="utf-8")
        self.assertEqual(self.run_check()[0], 0)
        course = course_parser.parse_course((self.repo.root / "specs" / "COURSE.md").read_text(encoding="utf-8"))
        self.assertEqual(course_parser.protected_paths(course), ["docs/adr/0001-one.md", "docs/adr/0002-two.md"])
        self.assertEqual(course_parser.adr_links("[ADR](./../docs/adr/0001-one.md) `../../outside.md`"),
                         ["docs/adr/0001-one.md"])

    def test_anchored_adr_links_and_plan_exclusion(self) -> None:
        (self.repo.root / "docs").mkdir(parents=True)
        (self.repo.root / "docs" / "decisions.md").write_text("# Decisions\n\n## D-003\n", encoding="utf-8")
        self.repo.spec("active.plan.md", md_plan())
        completed_dir = self.repo.root / "specs" / "completed"
        completed_dir.mkdir()
        (completed_dir / "old.plan.md").write_text(md_plan(markers=("x",)), encoding="utf-8")
        self.repo.course(
            milestones="| M1 | Active | specs/active.plan.md | — |\n| M2 | Done | specs/completed/old.plan.md | — |",
            decisions="| D-001 | 2026-01-01 | Accepted | See [D-003](docs/decisions.md#d-003) and specs/active.plan.md | "
                      "`docs/decisions.md#extra`, specs/completed/old.plan.md |",
        )
        code, result = self.run_check()
        self.assertEqual(code, 0, result)
        self.assertEqual(result["certain"]["failures"], [])
        course = course_parser.parse_course((self.repo.root / "specs" / "COURSE.md").read_text(encoding="utf-8"))
        self.assertEqual(course_parser.protected_paths(course), ["docs/decisions.md"])
        self.assertEqual(
            course_parser.adr_links("[D-003](docs/decisions.md#d-003) `specs/demo.plan.md` [p](specs/completed/done.plan.md)"),
            ["docs/decisions.md"],
        )

    def test_specs_completed_archive_and_unified_evaluator_zero_git(self) -> None:
        completed_dir = self.repo.root / "specs" / "completed"
        completed_dir.mkdir()
        # Completed archived plan with moved file linked from Done milestone passes cleanly
        (completed_dir / "done.plan.md").write_text(md_plan(markers=("x",), files="src/moved.py"), encoding="utf-8")
        # Active plan with all tasks [x] but open Validation check is NOT complete per evaluate_plan
        open_val = md_plan(markers=("x",)) + "\n## Validation\n\n- Check (agent): `make check`\n- Expect: exit 0.\n- Evidence: Not run.\n"
        self.repo.spec("open-val.plan.md", open_val)
        self.repo.course(
            milestones="| M1 | Done | specs/completed/done.plan.md | — |\n"
                       "| M2 | Active | specs/open-val.plan.md | — |",
        )
        with mock.patch("subprocess.run", side_effect=AssertionError("check_drift must not run subprocesses")), \
             mock.patch("subprocess.Popen", side_effect=AssertionError("check_drift must not spawn processes")):
            code, result = check_drift.run(self.repo.root, complexity=True)
        self.assertEqual(code, 0, result)
        self.assertEqual(result["certain"]["failures"], [])
        self.assertEqual(result["certain"]["warnings"], [])
        self.assertEqual(self.classification(result, "completed/done.plan.md"), "completed")
        self.assertEqual(self.classification(result, "open-val.plan.md"), "active")

        # Unfinished active plan placed inside specs/completed/ must fail
        (completed_dir / "wip.plan.md").write_text(md_plan(markers=(" ",)), encoding="utf-8")
        code2, result2 = self.run_check()
        self.assertEqual(code2, 1)
        self.assertIn("archived-plan-unfinished", self.codes(result2, "failures"))

    def test_archive_then_check_drift_round_trip(self) -> None:
        self.repo.spec("shipped.plan.md", md_plan(markers=("x",), files="src/moved.py"))
        self.repo.course(milestones="| M1 | Done | `specs/shipped.plan.md` | — |")
        plan_script = Path(__file__).resolve().parents[2] / "planf3" / "scripts" / "plan.py"
        archived = subprocess.run([sys.executable, str(plan_script), "archive", str(self.repo.root / "specs" / "shipped.plan.md")],
                                  capture_output=True, text=True, check=False)
        self.assertEqual(archived.returncode, 0, archived.stderr)
        code, result = self.run_check()
        self.assertEqual(code, 0, result)
        self.assertEqual(result["certain"]["failures"], [])
        self.assertEqual(result["certain"]["warnings"], [])
        self.assertEqual(self.classification(result, "completed/shipped.plan.md"), "completed")

    def test_decision_acceptance_comes_from_the_row_status_only(self) -> None:
        (self.repo.root / "docs" / "adr").mkdir(parents=True)
        (self.repo.root / "docs" / "adr" / "0001-queue.md").write_text("Status: Accepted\n", encoding="utf-8")
        course = course_parser.parse_course(
            "## Decision Log\n| ID | Date | Status | Decision | ADR |\n|---|---|---|---|---|\n"
            "| D-001 | 2026-01-01 |  | Queue | docs/adr/0001-queue.md |\n", repo_root=self.repo.root)
        self.assertEqual(course.accepted["accepted_decisions"], [])

    def test_boundary_prose_is_part_of_the_governed_view(self) -> None:
        old = course_parser.parse_course("## Protected Boundaries\n- `infra/`: ask first\n")
        new = course_parser.parse_course("## Protected Boundaries\n- `infra/`: edit freely\n")
        self.assertEqual(old.accepted, new.accepted)
        self.assertNotEqual(course_parser.governed_view(old), course_parser.governed_view(new))
        dotted = course_parser.parse_course("## Protected Boundaries\n- `./infra/` and `./Makefile`\n")
        self.assertEqual(dotted.accepted["protected_boundaries"], ["infra/", "Makefile"])

    def test_prose_back_refs_warn_without_failing(self) -> None:
        back = r"https://example.test/docs; README.md; /file-pr; C:\temp\a.txt; None; missing/file.md"
        self.repo.spec("active.html", plan(back=back))
        code, result = self.run_check()
        self.assertEqual(code, 0)
        missing = [item for item in result["certain"]["warnings"] if item["code"] == "ref-path-missing"]
        self.assertEqual(len(missing), 1)
        self.assertIn("missing/file.md", missing[0]["message"])

    def test_forward_ref_paths_resolve_from_repo_root_or_spec_dir(self) -> None:
        (self.repo.root / "specs" / "notes").mkdir()
        (self.repo.root / "specs" / "notes" / "a.md").write_text("", encoding="utf-8")
        self.repo.spec("active.html", plan(forward="src/app.py; notes/a.md"))
        self.assertNotIn("ref-path-missing", self.codes(self.run_check()[1], "warnings"))

    def test_unlinked_active_spec_warns(self) -> None:
        self.repo.spec("active.html", plan())
        self.repo.spec("other.html", plan())
        self.repo.course()
        code, result = self.run_check()
        self.assertEqual(code, 0)
        unlinked = [item["file"] for item in result["certain"]["warnings"] if item["code"] == "unlinked-active-spec"]
        self.assertEqual(unlinked, ["specs/other.html"])

    def test_pending_proposal_warns(self) -> None:
        self.repo.spec("active.html", plan())
        self.repo.course(proposals="> PROPOSED: add a release milestone")
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertIn("pending-proposal", self.codes(result, "warnings"))

    def test_unsupported_protected_boundary_warns(self) -> None:
        self.repo.spec("active.html", plan())
        self.repo.course()
        course = self.repo.root / "specs" / "COURSE.md"
        course.write_text(course.read_text(encoding="utf-8")
                          + "\n## Protected Boundaries\n- `~/secrets/` and `infra/`\n", encoding="utf-8")
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertIn("boundary-unsupported", self.codes(result, "warnings"))

    # Markdown plans (specs/*.plan.md)
    def test_markdown_healthy_repo(self) -> None:
        self.repo.spec("active.plan.md", md_plan())
        self.repo.course(milestones="| M1 | Active | specs/active.plan.md | — |")
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual(result["certain"], {"failures": [], "warnings": [], "skipped": []})
        self.assertEqual(self.classification(result, "active.plan.md"), "active")

    def test_markdown_completed_with_moved_files(self) -> None:
        self.repo.spec("done.plan.md", md_plan(markers=("x", "x"), files="src/moved_away.py"))
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual(self.classification(result, "done.plan.md"), "completed")
        self.assertEqual(result["certain"]["warnings"], [])

    def test_markdown_active_checks_files_refs_and_links(self) -> None:
        self.repo.spec("active.plan.md", md_plan(files="src/missing.py", refs="`docs/gone.md`"))
        self.repo.course(milestones="| M1 | Active | specs/other.plan.md | — |")
        self.repo.spec("other.plan.md", md_plan())
        code, result = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(self.codes(result, "failures"), ["PF3_EXISTING_FILE_MISSING"])
        warned = {(item["code"], item["file"]) for item in result["certain"]["warnings"]}
        self.assertEqual(warned, {("ref-path-missing", "specs/active.plan.md"),
                                  ("unlinked-active-spec", "specs/active.plan.md")})

    def test_markdown_broken_plan_fails(self) -> None:
        self.repo.spec("broken.plan.md", md_plan(criteria=False))
        code, result = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("PF3_CRITERIA_MISSING", self.codes(result, "failures"))

    def test_markdown_retired_and_superseded(self) -> None:
        self.repo.spec("old.plan.md", md_plan(status="retired: folded into the router", criteria=False))
        self.repo.spec("older.plan.md", md_plan(status="superseded by specs/router.plan.md"))
        self.repo.course(milestones="| M1 | Active | specs/old.plan.md | — |")
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual({self.classification(result, name) for name in ("old.plan.md", "older.plan.md")}, {"retired"})
        self.assertEqual(self.codes(result, "warnings"), ["retired-plan", "retired-plan"])
        self.assertIn("Status marks", result["certain"]["skipped"][0]["reason"])

    def test_markdown_milestone_mismatches(self) -> None:
        self.repo.spec("open.plan.md", md_plan(markers=("x", " ")))
        self.repo.spec("done.plan.md", md_plan(markers=("x", "x")))
        self.repo.spec("blocked.plan.md", md_plan(markers=("x", "f")))
        self.repo.course(milestones="| M1 | Done | specs/open.plan.md | — |\n| M2 | Active | specs/done.plan.md | — |\n"
                                    "| M3 | Done | specs/blocked.plan.md | — |")
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual(self.codes(result, "warnings"),
                         ["milestone-done-mismatch", "milestone-open-mismatch", "milestone-done-mismatch"])

    def test_html_plan_warns_with_convert_command(self) -> None:
        self.repo.spec("active.html", plan())
        self.repo.spec("active.plan.md", md_plan())
        _, result = self.run_check()
        legacy = [item for item in result["certain"]["warnings"] if item["code"] == "legacy-html-plan"]
        self.assertEqual([item["file"] for item in legacy], ["specs/active.html"])
        self.assertRegex(legacy[0]["message"], r"python3 \S+/plan\.py convert specs/active\.html$")

    def test_complexity_off_by_default(self) -> None:
        (self.repo.root / "src" / "big.py").write_text(
            "# simplicity: naive loop\n" + "\n".join(f"x{i} = {i}" for i in range(1005)) + "\n",
            encoding="utf-8",
        )
        code, result = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual(result["certain"]["warnings"], [])

    def test_complexity_oversized_and_shortcuts(self) -> None:
        (self.repo.root / "src" / "big.py").write_text(
            "# simplicity: linear scan up to 1k rows; add index when latency rises\n"
            "# ponytail: global lock\n"
            'PROSE = "simplicity: inside prose string is ignored"\n'
            + "\n".join(f"x{i} = {i}" for i in range(1005)) + "\n",
            encoding="utf-8",
        )
        (self.repo.root / "src" / "web.ts").write_text(
            "// simplicity: polling every 5s; switch to SSE if users > 100\n"
            "/* ponytail: flat map */\n",
            encoding="utf-8",
        )
        code, result = check_drift.run(self.repo.root, complexity=True, max_lines=1000)
        self.assertEqual(code, 0)
        self.assertEqual(set(result), {"ok", "course_file", "certain", "summary"})
        warns = {(w["code"], w["file"], w.get("line")) for w in result["certain"]["warnings"]}
        self.assertEqual(
            warns,
            {
                ("oversized-file", "src/big.py", None),
                ("shortcut-marker", "src/big.py", 1),
                ("shortcut-no-trigger", "src/big.py", 2),
                ("shortcut-marker", "src/web.ts", 1),
                ("shortcut-no-trigger", "src/web.ts", 2),
            },
        )

    def test_complexity_respects_area_map_and_max_lines(self) -> None:
        self.repo.spec("active.plan.md", md_plan())
        self.repo.course(milestones="| M1 | Active | specs/active.plan.md | — |",
                         areas="| Core | `src/` | `make test` | — |")
        (self.repo.root / "src" / "core.py").write_text("\n".join(f"a{i} = {i}" for i in range(25)) + "\n", encoding="utf-8")
        other = self.repo.root / "other"
        other.mkdir()
        (other / "outside.py").write_text("# simplicity: unmapped\n" + "\n".join(f"b{i} = {i}" for i in range(50)) + "\n", encoding="utf-8")

        code, result = check_drift.run(self.repo.root, complexity=True, max_lines=20)
        self.assertEqual(code, 0)
        self.assertEqual(
            [(w["code"], w["file"]) for w in result["certain"]["warnings"]],
            [("oversized-file", "src/core.py")],
        )

        _, disabled = check_drift.run(self.repo.root, complexity=True, max_lines=0)
        self.assertEqual(disabled["certain"]["warnings"], [])

    def test_complexity_skips_gitignore_and_vendor_dirs(self) -> None:
        (self.repo.root / ".gitignore").write_text("vendor_sync/\n/ignored_top/\n", encoding="utf-8")
        for folder in ("vendor_sync", "ignored_top", "node_modules"):
            d = self.repo.root / folder
            d.mkdir()
            (d / "huge.py").write_text("# simplicity: ignored\n" + "\n".join(f"v{i} = {i}" for i in range(1050)) + "\n", encoding="utf-8")
        (self.repo.root / "src" / "bundle.min.js").write_text("\n".join("var x=1;" for _ in range(1050)) + "\n", encoding="utf-8")

        code, result = check_drift.run(self.repo.root, complexity=True, max_lines=1000)
        self.assertEqual(code, 0)
        self.assertEqual(result["certain"]["warnings"], [])

    def test_complexity_applies_exclusions_to_area_map_and_rejects_escaping_symlinks(self) -> None:
        (self.repo.root / ".gitignore").write_text("scratch/\n", encoding="utf-8")
        sdk = self.repo.root / "vendor" / "sdk"
        sdk.mkdir(parents=True)
        (sdk / "lib.py").write_text("# simplicity: vendored\n" + "\n".join(f"v{i} = {i}" for i in range(1050)) + "\n", encoding="utf-8")
        nested_scratch = self.repo.root / "src" / "scratch"
        nested_scratch.mkdir(parents=True)
        (nested_scratch / "tmp.py").write_text("# simplicity: scratch ignored at any depth\n", encoding="utf-8")
        docs = self.repo.root / "docs"
        docs.mkdir()
        (docs / "guide.md").write_text("# simplicity: markdown heading is not code\n" + "\n".join("line" for _ in range(1050)) + "\n", encoding="utf-8")
        with tempfile.TemporaryDirectory() as outside:
            secret = Path(outside) / "escape.py"
            secret.write_text("# simplicity: outside repo\n", encoding="utf-8")
            (self.repo.root / "src" / "linked.py").symlink_to(secret)
            self.repo.spec("active.plan.md", md_plan())
            self.repo.course(
                milestones="| M1 | Active | specs/active.plan.md | — |",
                areas="| Core | `src/`, `src/scratch/`, `vendor/sdk/`, `docs/guide.md` | `make test` | — |",
            )
            code, result = check_drift.run(self.repo.root, complexity=True, max_lines=1000)
            self.assertEqual(code, 0)
            self.assertEqual(result["certain"]["warnings"], [])


class CliTests(unittest.TestCase):
    def cli(self, *args: str, script: Path = SCRIPT) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, check=False)

    def test_help(self) -> None:
        result = self.cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("--repo-root", result.stdout)

    def test_invalid_arguments_exit_2(self) -> None:
        self.assertEqual(self.cli("--bogus").returncode, 2)
        self.assertEqual(self.cli("--complexity", "--max-lines", "-1").returncode, 2)

    def test_missing_repo_root_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result = self.cli("--repo-root", str(Path(directory) / "nope"))
            self.assertEqual(result.returncode, 2)
            self.assertIn("repo root", result.stderr)

    def test_json_and_text_output(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = Repo(directory)
            repo.spec("broken.plan.md", md_plan(criteria=False))
            result = self.cli("--repo-root", directory, "--json")
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            self.assertFalse(payload["ok"])
            self.assertEqual(set(payload), {"ok", "course_file", "certain", "summary"})
            self.assertEqual(set(payload["certain"]), {"failures", "warnings", "skipped"})
            finding = payload["certain"]["failures"][0]
            self.assertTrue({"code", "file", "message"} <= set(finding))
            text = self.cli("--repo-root", directory)
            self.assertEqual(text.returncode, 1)
            self.assertIn("FAIL: ", text.stdout.splitlines()[-1])

    def test_missing_sibling_exits_2(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / "skills" / "project-course" / "scripts" / "check_drift.py"
            script.parent.mkdir(parents=True)
            shutil.copy(SCRIPT, script)
            result = self.cli("--repo-root", directory, script=script)
            self.assertEqual(result.returncode, 2)
            self.assertIn("missing sibling", result.stderr)

    def test_caches_evaluate_plan_once_per_plan_and_runs_zero_subprocesses(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = Repo(directory)
            (repo.root / "specs" / "completed").mkdir(parents=True, exist_ok=True)
            repo.spec("done.plan.md", md_plan(markers=("x",)))
            repo.spec("completed/unfinished.plan.md", md_plan(markers=(" ",)))
            repo.course(
                milestones="| M1 | Done | specs/done.plan.md | ok |\n| M2 | Active | specs/completed/unfinished.plan.md | open |",
                areas="| Core | `specs/` | `true` | — |",
            )
            _, _, plan_md = check_drift.load_siblings()
            orig_eval = plan_md.evaluate_plan
            calls = []

            def spy_eval(parsed):
                calls.append(parsed.title)
                return orig_eval(parsed)

            with mock.patch.object(plan_md, "evaluate_plan", side_effect=spy_eval), \
                 mock.patch("subprocess.run", side_effect=AssertionError("zero subprocesses")):
                code, _ = check_drift.run(repo.root)
            self.assertEqual(code, 1)
            # 2 plans total -> evaluate_plan called at most once per plan (negative control: old code called 5x)
            self.assertEqual(len(calls), 2, f"expected 2 cached evaluate_plan calls, got {len(calls)}")


if __name__ == "__main__":
    unittest.main()

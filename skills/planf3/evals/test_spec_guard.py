"""Unit tests for stateless spec_guard.py (merge-base check + git patch-id --verbatim receipts)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spec_guard.py"

COURSE_BASE = """# Project Course

## North Star
Keep skills lean and portable.

## Milestones
| Milestone | Status | Spec | Notes |
| --- | --- | --- | --- |
| M1 | Active | `specs/demo.plan.md` | in progress |

## Non-Goals
- No third-party dependencies.

## Protected Boundaries
- `src/protected.py` — core invariants.

## Decision Log
| ID | Date | Status | Decision & Why |
| --- | --- | --- | --- |
| D-001 | 2026-01-01 | Accepted | See `docs/adr.md`. |
"""

PLAN_BASE = """# Plan: Demo

- Created: 2026-01-01
- Status: active

## Goal

Ship demo.

## Acceptance criteria

- [ac-one] First outcome works.
- [ac-two] Second outcome holds.

## Phase 1: Core

### [ ] task-a: Build

- Serves: ac-one, ac-two
- Files: `src/app.py`
- Check (agent): `true`
- Expect: exit 0.
- Evidence: Not run.

## Notes

None.

## Amendments
"""


class GitRepo:
    def __init__(self, directory: str) -> None:
        self.root = Path(directory)
        self.git("init", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")

    def git(self, *args: str) -> str:
        proc = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True, check=True)
        return proc.stdout.strip()

    def write(self, rel: str, content: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def write_bytes(self, rel: str, data: bytes) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def commit_all(self, msg: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-m", msg)
        return self.git("rev-parse", "HEAD")


class SpecGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = GitRepo(self._tmp.name)
        self.repo.write("specs/COURSE.md", COURSE_BASE)
        self.repo.write("specs/demo.plan.md", PLAN_BASE)
        self.repo.write("docs/adr.md", "# ADR\n")
        self.repo.write("src/protected.py", "SAFE = True\n")
        self.repo.write("src/app.py", "def run():\n    return 1\n")
        self.repo.write("config.yaml", "key:\n  nested: true\n")
        self.repo.write("tests/test_app.py", "def test_ok():\n    assert True\n")
        self.repo.write_bytes("assets/blob.bin", b"\x00\x01\x02\x03\xff")
        self.repo.write("obsolete.txt", "remove me\n")
        self.base = self.repo.commit_all("base")
        self.repo.git("checkout", "-b", "feat")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_guard(self, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True, text=True, input=stdin, check=False,
        )

    def patch_id(self, base: str = "main", head: str = "HEAD") -> str:
        proc = self.run_guard("patch-id", "--repo-root", str(self.repo.root), "--base", base, "--head", head)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout.strip()

    def check(self, *extra: str, base: str = "main", stdin: str | None = None) -> tuple[int, dict]:
        proc = self.run_guard("check", "--repo-root", str(self.repo.root), "--base", base, "--json", *extra, stdin=stdin)
        return proc.returncode, json.loads(proc.stdout)

    def test_empty_diff_mode_only_binary_and_deleted_file_patch_ids(self) -> None:
        # Empty diff -> deterministic "empty"
        self.assertEqual(self.patch_id(), "empty")
        body = f"Empty PR.\n\nReview: approved patch-id=empty head={self.base[:7]} by gpt-6.3-astra (run 1, 1 round; written by Google).\n"
        code, data = self.check("--pr-body", "-", stdin=body)
        self.assertEqual(code, 0, data)
        self.assertEqual(data["review_receipt"]["status"], "ok")

        # Mode-only change (0644 -> 0755) changes patch-id and invalidates "empty" receipt
        os.chmod(self.repo.root / "src/app.py", 0o755)
        mode_sha = self.repo.commit_all("chmod app.py")
        pid_mode = self.patch_id()
        self.assertNotEqual(pid_mode, "empty")
        self.assertEqual(len(pid_mode), 40)
        code_stale, stale = self.check("--pr-body", "-", stdin=body)
        self.assertEqual(code_stale, 1)
        self.assertEqual(stale["review_receipt"]["status"], "stale")
        ok_body = f"Mode fix.\n\nReview: approved patch-id={pid_mode} head={mode_sha} by gpt-6.3-astra (run 1, 1 round; written by Google).\n"
        self.assertEqual(self.check("--pr-body", "-", stdin=ok_body)[0], 0)

        # Binary file edit changes patch-id
        self.repo.write_bytes("assets/blob.bin", b"\x00\x01\x02\x99\xff")
        self.repo.commit_all("update binary")
        pid_bin = self.patch_id()
        self.assertNotEqual(pid_bin, pid_mode)
        self.assertEqual(len(pid_bin), 40)

        # Deleted file changes patch-id
        (self.repo.root / "obsolete.txt").unlink()
        self.repo.commit_all("delete obsolete")
        pid_del = self.patch_id()
        self.assertNotEqual(pid_del, pid_bin)
        self.assertEqual(len(pid_del), 40)

    def test_indent_only_python_and_yaml_edits_invalidate_verbatim_patch_id(self) -> None:
        # Negative control: --verbatim MUST detect whitespace/indentation-only changes
        self.repo.write("src/app.py", "def run():\n    return 2\n")
        self.repo.write("config.yaml", "key:\n  nested: false\n")
        rev_sha = self.repo.commit_all("logic change")
        pid_before = self.patch_id()
        body = f"Review: approved patch-id={pid_before} head={rev_sha} by claude-opus-5-5 (run 1, 1 round; written by Google).\n"
        self.assertEqual(self.check("--pr-body", "-", stdin=body)[0], 0)

        # Indent-only edit in Python
        self.repo.write("src/app.py", "def run():\n        return 2\n")
        self.repo.commit_all("python indent only")
        pid_py_indent = self.patch_id()
        self.assertNotEqual(pid_py_indent, pid_before)
        code, data = self.check("--pr-body", "-", stdin=body)
        self.assertEqual(code, 1)
        self.assertEqual(data["review_receipt"]["status"], "stale")

        # Indent-only edit in YAML
        self.repo.write("config.yaml", "key:\n    nested: false\n")
        self.repo.commit_all("yaml indent only")
        pid_yaml_indent = self.patch_id()
        self.assertNotEqual(pid_yaml_indent, pid_py_indent)

    def test_clean_rebase_preserves_patch_id_while_pono_526_post_review_test_edit_fails(self) -> None:
        self.repo.write("src/app.py", "def run():\n    return 42\n")
        reviewed_sha = self.repo.commit_all("feature")
        pid = self.patch_id()
        body_file = self.repo.root / "pr_body.md"
        body_file.write_text(
            f"Feature.\n\nReview: approved patch-id={pid} head={reviewed_sha} by gpt-6.3-astra (run 1, 1 round; written by Google).\n",
            encoding="utf-8",
        )
        code0, data0 = self.check("--pr-body", str(body_file))
        self.assertEqual(code0, 0, data0)
        self.assertFalse(data0["review_receipt"]["rebased"])

        # Advance main on an unrelated file and cleanly rebase feat
        self.repo.git("checkout", "main")
        self.repo.write("README.md", "# Unrelated upstream commit\n")
        self.repo.commit_all("upstream unrelated")
        self.repo.git("checkout", "feat")
        self.repo.git("rebase", "main")
        rebased_sha = self.repo.git("rev-parse", "HEAD")
        self.assertNotEqual(rebased_sha, reviewed_sha)
        self.assertEqual(self.patch_id(), pid)
        code_reb, data_reb = self.check("--pr-body", str(body_file))
        self.assertEqual(code_reb, 0, data_reb)
        self.assertEqual(data_reb["review_receipt"]["status"], "ok")
        self.assertTrue(data_reb["review_receipt"]["rebased"])

        # pono #526 regression: post-review edit to a test file invalidates coverage
        self.repo.write("tests/test_app.py", "def test_ok():\n    assert 1 == 1\n")
        self.repo.commit_all("post-review test tweak")
        code_526, data_526 = self.check("--pr-body", str(body_file))
        self.assertEqual(code_526, 1)
        self.assertEqual(data_526["review_receipt"]["status"], "stale")
        self.assertIn("review_receipt", data_526["violations"])

    def test_protected_paths_governed_course_and_specs_completed_archive_exemption(self) -> None:
        # Complete the plan, archive it to specs/completed/, and update COURSE.md Milestone Spec/Status -> clean (exit 0)
        done_plan = PLAN_BASE.replace("### [ ] task-a", "### [x] task-a").replace("- Evidence: Not run.", "- Evidence: exit 0, ok.")
        (self.repo.root / "specs/demo.plan.md").unlink()
        self.repo.write("specs/completed/demo.plan.md", done_plan)
        self.repo.write("specs/COURSE.md", COURSE_BASE.replace("| M1 | Active | `specs/demo.plan.md` |", "| M1 | Done | `specs/completed/demo.plan.md` |"))
        self.repo.commit_all("archive demo plan")
        code_arc, data_arc = self.check("--spec", "specs/demo.plan.md")
        self.assertEqual(code_arc, 0, data_arc)
        self.assertEqual(data_arc["governed_course_changes"], [])
        self.assertEqual(data_arc["bound_spec_deletions"], [])
        self.assertEqual(data_arc["accepted_criteria_changed"], [])

        # Silently mutating an ac-* criterion inside the archived plan MUST still fail
        self.repo.write("specs/completed/demo.plan.md", done_plan.replace("First outcome works.", "First outcome weakened."))
        self.repo.commit_all("mutate archived criterion")
        code_mut, data_mut = self.check("--spec", "specs/demo.plan.md")
        self.assertEqual(code_mut, 1)
        self.assertEqual([c["criterion"] for c in data_mut["accepted_criteria_changed"]], ["ac-one"])

        # Protected boundary + governed COURSE.md edit + accepted ADR hit all fail (exit 1)
        self.repo.git("reset", "--hard", self.base)
        self.repo.write("src/protected.py", "SAFE = False\n")
        self.repo.write("docs/adr.md", "# ADR rewritten\n")
        self.repo.write("specs/COURSE.md", COURSE_BASE.replace("Keep skills lean and portable.", "Anything goes."))
        self.repo.commit_all("touch protected and governed course")
        code_prot, data_prot = self.check()
        self.assertEqual(code_prot, 1)
        self.assertEqual(data_prot["protected_path_hits"], ["docs/adr.md", "src/protected.py"])
        self.assertIn("north_star", data_prot["governed_course_changes"])

        # R1-5: Protected boundary & accepted ADR added on base tip AFTER branch diverged are caught before rebase
        self.repo.git("reset", "--hard", self.base)
        self.repo.write("src/billing.py", "RATE = 2\n")
        self.repo.write("docs/billing-adr.md", "# Changed\n")
        self.repo.commit_all("branch edits before upstream protection")
        self.repo.git("checkout", "main")
        self.repo.write(
            "specs/COURSE.md",
            COURSE_BASE.replace(
                "- `src/protected.py` — core invariants.\n",
                "- `src/protected.py` — core invariants.\n- `src/billing.py` — added upstream.\n",
            )
            + "| D-002 | 2026-12-15 | Accepted | Billing ADR at `docs/billing-adr.md`. |\n",
        )
        self.repo.commit_all("upstream protects billing")
        self.repo.git("checkout", "feat")
        code_tip, data_tip = self.check()
        self.assertEqual(code_tip, 1)
        self.assertEqual(data_tip["protected_path_hits"], ["docs/billing-adr.md", "src/billing.py"])
        self.assertEqual(data_tip["governed_course_changes"], [])

    def test_bound_spec_deletion_receipt_variants_and_bad_inputs(self) -> None:
        (self.repo.root / "specs/demo.plan.md").unlink()
        self.repo.commit_all("delete bound spec")
        code_del, data_del = self.check("--spec", "specs/demo.plan.md")
        self.assertEqual(code_del, 1)
        self.assertEqual(data_del["bound_spec_deletions"], ["specs/demo.plan.md"])

        # Receipt edge cases: fenced example ignored, duplicate/missing/unreviewed/legacy-waived fail, patch-id waiver passes
        self.repo.git("reset", "--hard", self.base)
        self.repo.write("src/app.py", "def run():\n    return 9\n")
        sha = self.repo.commit_all("change")
        pid = self.patch_id()
        fenced_body = (
            "Example:\n```markdown\nReview: approved patch-id=0000000000000000000000000000000000000000 head=1234567\n```\n\n"
            f"Review: approved patch-id={pid} head={sha} by claude-opus-5-5 (run 1, 1 round; written by Google).\n"
        )
        self.assertEqual(self.check("--pr-body", "-", stdin=fenced_body)[0], 0)
        self.assertEqual(self.check("--pr-body", "-", stdin=f"Review: waived by user patch-id={pid} head={sha} (run 1; declined).\n")[0], 0)
        # R1-6/R2-3: legacy SHA-only waiver rejected
        self.assertEqual(self.check("--pr-body", "-", stdin=f"Review: waived by user at {sha} (run 1; legacy).\n")[1]["review_receipt"]["status"], "invalid")
        self.assertEqual(self.check("--pr-body", "-", stdin="No review line.\n")[1]["review_receipt"]["status"], "missing")
        # R1-4/R2-1: unreviewed exits 1 with status=unreviewed when --pr-body is passed; draft check omits --pr-body
        code_unrev, data_unrev = self.check("--pr-body", "-", stdin="Review: unreviewed (offline).\n")
        self.assertEqual(code_unrev, 1)
        self.assertEqual(data_unrev["review_receipt"]["status"], "unreviewed")
        self.assertEqual(self.check()[0], 0)
        dup = f"Review: approved patch-id={pid} head={sha}\nReview: approved patch-id={pid} head={sha}\n"
        self.assertEqual(self.check("--pr-body", "-", stdin=dup)[1]["review_receipt"]["status"], "invalid")

        # R1-1/R2-2: Review: none requires matching patch-id AND plain-doc diff only (fails on docs->code or SKILL.md)
        self.repo.git("reset", "--hard", self.base)
        self.repo.write("docs/notes.md", "# Docs only\n")
        self.repo.commit_all("docs only")
        doc_pid = self.patch_id()
        none_body = f"Review: none patch-id={doc_pid} (non-behavior change).\n"
        self.assertEqual(self.check("--pr-body", "-", stdin=none_body)[0], 0)
        self.assertEqual(self.check("--pr-body", "-", stdin="Review: none (non-behavior change).\n")[1]["review_receipt"]["status"], "invalid")
        # Transition docs-only -> adds production code: both stale receipt AND fresh receipt with code fail closed
        self.repo.write("src/app.py", "def run():\n    return 10\n")
        self.repo.commit_all("add prod code after docs")
        self.assertEqual(self.check("--pr-body", "-", stdin=none_body)[0], 1)
        code_pid = self.patch_id()
        code_inelig, data_inelig = self.check("--pr-body", "-", stdin=f"Review: none patch-id={code_pid} (non-behavior change).\n")
        self.assertEqual(code_inelig, 1)
        self.assertEqual(data_inelig["review_receipt"]["status"], "invalid")
        # Agent instruction markdown & executable MDX are behavior, never eligible for Review: none
        self.repo.git("reset", "--hard", self.base)
        self.repo.write("skills/demo/SKILL.md", "# Rule\n")
        self.repo.commit_all("edit skill")
        skill_pid = self.patch_id()
        self.assertEqual(self.check("--pr-body", "-", stdin=f"Review: none patch-id={skill_pid} (non-behavior change).\n")[0], 1)
        self.repo.git("reset", "--hard", self.base)
        self.repo.write("docs/page.mdx", "import Widget from './Widget'\n\n<Widget />\n")
        self.repo.commit_all("add mdx")
        mdx_pid = self.patch_id()
        self.assertEqual(self.check("--pr-body", "-", stdin=f"Review: none patch-id={mdx_pid} (non-behavior change).\n")[0], 1)

        # Bad CLI inputs exit 2 (including R1-7 nonexistent explicit --spec)
        self.assertEqual(self.run_guard("check", "--repo-root", str(self.repo.root), "--base", "no-such-ref").returncode, 2)
        self.assertEqual(self.run_guard("check", "--repo-root", str(self.repo.root), "--base", "main", "--spec", "specs/missing.plan.md").returncode, 2)
        self.assertEqual(self.run_guard("check", "--repo-root", str(self.repo.root), "--base", "main", "--pr-body", "/no/such/file").returncode, 2)
        self.assertEqual(self.run_guard("patch-id", "--repo-root", "/no/such/dir", "--base", "main").returncode, 2)

    def test_plan_evidence_canonical_patch_id_all_edge_cases(self) -> None:
        # (f) Diff touching NO .plan.md must be byte-identical to raw `git patch-id --verbatim`
        self.repo.write("src/app.py", "def run():\n    return 5\n")
        self.repo.commit_all("code only")
        pid_no_plan = self.patch_id()
        raw_diff = subprocess.run(
            ["git", "-C", str(self.repo.root), "-c", "diff.noprefix=false", "diff",
             "--no-ext-diff", "--no-color", "--no-renames", "--binary", "--full-index", f"{self.base}..HEAD"],
            capture_output=True, check=True,
        ).stdout
        raw_pid = subprocess.run(
            ["git", "-C", str(self.repo.root), "patch-id", "--verbatim"],
            input=raw_diff, capture_output=True, check=True,
        ).stdout.decode("utf-8").strip().split()[0]
        self.assertEqual(pid_no_plan, raw_pid)

        # (c) Plan file whose ONLY change is Evidence + [ ]->[x] gives same patch-id as no plan change at all
        # (d) Plan file is NOT the last file in the diff (specs/demo.plan.md sorts before src/z_tail.py)
        self.repo.write("src/z_tail.py", "Z = 1\n")
        self.repo.commit_all("add z_tail")
        pid_before_plan_ev = self.patch_id()
        self.repo.write(
            "specs/demo.plan.md",
            PLAN_BASE.replace("### [ ] task-a", "### [x] task-a").replace("- Evidence: Not run.", "- Evidence: pytest exit 0, 5 passed."),
        )
        self.repo.commit_all("record evidence and check box")
        self.assertEqual(self.patch_id(), pid_before_plan_ev)

        # (b) Multi-line Evidence continuation added post-review preserves patch-id
        self.repo.write(
            "specs/demo.plan.md",
            PLAN_BASE.replace("### [ ] task-a", "### [x] task-a").replace(
                "- Evidence: Not run.",
                "- Evidence: pytest exit 0, 5 passed.\n  continued on second line\n  and third line.",
            ),
        )
        self.repo.commit_all("multiline evidence")
        self.assertEqual(self.patch_id(), pid_before_plan_ev)

        # (a) Evidence edit inside a reviewed hunk right next to a real plan edit preserves patch-id
        plan_with_real_edit = PLAN_BASE.replace("- Expect: exit 0.", "- Expect: exit 0 and fast.")
        self.repo.write("specs/demo.plan.md", plan_with_real_edit)
        self.repo.commit_all("real expect edit before review")
        pid_reviewed_plan = self.patch_id()
        self.assertNotEqual(pid_reviewed_plan, pid_before_plan_ev)
        self.repo.write(
            "specs/demo.plan.md",
            plan_with_real_edit.replace("- Evidence: Not run.", "- Evidence: observed fast exit 0."),
        )
        self.repo.commit_all("evidence edit adjacent to reviewed expect")
        self.assertEqual(self.patch_id(), pid_reviewed_plan)

        # (e) Negative control (R18): changing ONLY [ ] -> [f] (no Blocked line) MUST change patch-id
        self.repo.write(
            "specs/demo.plan.md",
            plan_with_real_edit.replace("### [ ] task-a", "### [f] task-a"),
        )
        self.repo.commit_all("mark failed marker only")
        self.assertNotEqual(self.patch_id(), pid_reviewed_plan)

        # Negative control (R12/R25): editing `- Evidence:` inside ## Notes MUST change patch-id
        self.repo.write(
            "specs/demo.plan.md",
            plan_with_real_edit.replace("## Notes\n\nNone.", "## Notes\n\n- Evidence: sneaky prose edit."),
        )
        self.repo.commit_all("evidence bullet inside notes")
        pid_notes_ev1 = self.patch_id()
        self.repo.write(
            "specs/demo.plan.md",
            plan_with_real_edit.replace("## Notes\n\nNone.", "## Notes\n\n- Evidence: mutated prose edit."),
        )
        self.repo.commit_all("mutate evidence bullet inside notes")
        self.assertNotEqual(self.patch_id(), pid_notes_ev1)

        # Negative control (R13): mode change 100644 -> 100755 on a newly added .plan.md MUST change patch-id
        self.repo.write("specs/added.plan.md", PLAN_BASE)
        self.repo.commit_all("add new plan 0644")
        pid_added_0644 = self.patch_id()
        os.chmod(self.repo.root / "specs/added.plan.md", 0o755)
        self.repo.commit_all("chmod new plan 0755")
        self.assertNotEqual(self.patch_id(), pid_added_0644)

        # Negative control (R113): isolated Check mutation compared against immediate pre-mutation baseline
        self.repo.write("specs/demo.plan.md", plan_with_real_edit)
        self.repo.commit_all("reset demo plan before isolated check mutation")
        pid_before_check = self.patch_id()
        self.repo.write(
            "specs/demo.plan.md",
            plan_with_real_edit.replace("- Check (agent): `true`", "- Check (agent): `echo ok`"),
        )
        self.repo.commit_all("mutate check only")
        self.assertNotEqual(self.patch_id(), pid_before_check)

        # Negative control (R115): indented fenced code block right after Evidence is NOT a continuation; edits change patch-id
        fenced_v1 = plan_with_real_edit.replace(
            "- Evidence: Not run.\n",
            "- Evidence: Not run.\n  ```python\n  secret_val = 1\n  ```\n",
        )
        fenced_v2 = fenced_v1.replace("secret_val = 1", "secret_val = 2")
        self.repo.write("specs/demo.plan.md", fenced_v1)
        self.repo.commit_all("add fenced block after evidence")
        pid_fenced_v1 = self.patch_id()
        self.repo.write("specs/demo.plan.md", fenced_v2)
        self.repo.commit_all("mutate fenced code after evidence")
        self.assertNotEqual(self.patch_id(), pid_fenced_v1)

        # Negative control (R117): terminal newline removal and Unicode separator replacement outside Evidence MUST change patch-id
        self.repo.write("specs/demo.plan.md", plan_with_real_edit)
        self.repo.commit_all("restore trailing lf")
        pid_with_lf = self.patch_id()
        self.repo.write("specs/demo.plan.md", plan_with_real_edit.rstrip("\n"))
        self.repo.commit_all("drop trailing lf")
        self.assertNotEqual(self.patch_id(), pid_with_lf)
        uni_v1 = plan_with_real_edit.replace("## Notes\n\nNone.", "## Notes\n\nNone.\u2028tail")
        uni_v2 = plan_with_real_edit.replace("## Notes\n\nNone.", "## Notes\n\nNone.\ntail")
        self.repo.write("specs/demo.plan.md", uni_v1)
        self.repo.commit_all("unicode sep in notes")
        pid_uni_v1 = self.patch_id()
        self.repo.write("specs/demo.plan.md", uni_v2)
        self.repo.commit_all("replace unicode sep with lf")
        self.assertNotEqual(self.patch_id(), pid_uni_v1)

    def test_prepare_subcommand_requires_reviewed_head_and_handles_draft(self) -> None:
        self.repo.write("src/app.py", "def run():\n    return 11\n")
        reviewed_sha = self.repo.commit_all("reviewed commit")
        ext_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(ext_tmp.cleanup)
        ext = Path(ext_tmp.name)
        body_in, body_out = ext / "in.md", ext / "out.md"
        body_in.write_text("Fix run().\n\nFootprint: +1/-1, 1 file.\nCreated with Gemini in T3 Code.\n", encoding="utf-8")

        # Missing --reviewed-head for approved receipt exits 2
        proc_missing = self.run_guard(
            "prepare", "--repo-root", str(self.repo.root), "--base", "main",
            "--body-in", str(body_in), "--body-out", str(body_out),
            "--review-line", "approved by claude-opus-5-5 (run 1, 1 round; written by Google).",
        )
        self.assertEqual(proc_missing.returncode, 2)

        # Valid prepare at reviewed_sha stamps patch-id, writes body_out, and passes
        proc_ok = self.run_guard(
            "prepare", "--repo-root", str(self.repo.root), "--base", "main",
            "--reviewed-head", reviewed_sha, "--body-in", str(body_in), "--body-out", str(body_out),
            "--review-line", "approved by claude-opus-5-5 (run 1, 1 round; written by Google).", "--json",
        )
        self.assertEqual(proc_ok.returncode, 0, proc_ok.stderr + proc_ok.stdout)
        data_ok = json.loads(proc_ok.stdout)
        self.assertEqual(data_ok["status"], "ok")
        out_text = body_out.read_text(encoding="utf-8")
        self.assertIn(f"Review: approved patch-id={data_ok['patch_id']} head={reviewed_sha} by claude-opus-5-5", out_text)
        self.assertLess(out_text.index("Review:"), out_text.index("Created with Gemini"))

        # Evidence-only plan commit after reviewed_sha STILL passes prepare and stamps current HEAD (R17)!
        self.repo.write(
            "specs/demo.plan.md",
            PLAN_BASE.replace("### [ ] task-a", "### [x] task-a").replace("- Evidence: Not run.", "- Evidence: exit 0."),
        )
        ev_head_sha = self.repo.commit_all("post-review evidence")
        proc_ev = self.run_guard(
            "prepare", "--repo-root", str(self.repo.root), "--base", "main",
            "--reviewed-head", reviewed_sha, "--body-in", str(body_in), "--body-out", str(body_out),
            "--review-line", "approved by claude-opus-5-5 (run 1, 1 round; written by Google).", "--json",
        )
        self.assertEqual(proc_ev.returncode, 0, proc_ev.stderr + proc_ev.stdout)
        self.assertIn(f"head={ev_head_sha}", body_out.read_text(encoding="utf-8"))

        # Negative control: changing ONE code line after reviewed_sha MUST make prepare exit 1 and NOT overwrite body_out
        self.repo.write("src/app.py", "def run():\n    return 999\n")
        self.repo.commit_all("unreviewed post-review code edit")
        body_out_fail = ext / "out_fail.md"
        proc_stale = self.run_guard(
            "prepare", "--repo-root", str(self.repo.root), "--base", "main",
            "--reviewed-head", reviewed_sha, "--body-in", str(body_in), "--body-out", str(body_out_fail),
            "--review-line", "approved by claude-opus-5-5 (run 1, 1 round; written by Google).", "--json",
        )
        self.assertEqual(proc_stale.returncode, 1)
        data_stale = json.loads(proc_stale.stdout)
        self.assertEqual(data_stale["review_receipt"]["status"], "stale")
        self.assertFalse(body_out_fail.exists())

        # Draft vs ready exit codes for unreviewed receipt (--draft only on prepare, not check: R27)
        self.assertEqual(self.run_guard("check", "--repo-root", str(self.repo.root), "--base", "main", "--draft").returncode, 2)
        body_draft = ext / "out_draft.md"
        proc_draft = self.run_guard(
            "prepare", "--repo-root", str(self.repo.root), "--base", "main",
            "--body-in", str(body_in), "--body-out", str(body_draft),
            "--review-line", "unreviewed (in review).", "--draft", "--json",
        )
        self.assertEqual(proc_draft.returncode, 0, proc_draft.stderr + proc_draft.stdout)
        self.assertIn("Review: unreviewed (in review).", body_draft.read_text(encoding="utf-8"))
        proc_ready_unrev = self.run_guard(
            "prepare", "--repo-root", str(self.repo.root), "--base", "main",
            "--body-in", str(body_in), "--review-line", "unreviewed (in review).", "--json",
        )
        self.assertEqual(proc_ready_unrev.returncode, 1)


if __name__ == "__main__":
    unittest.main()

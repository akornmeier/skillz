"""Unit tests for sol-loop's footprint.py using temporary git repositories; standard library only."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "footprint.py"
SPEC = importlib.util.spec_from_file_location("footprint", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
footprint = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = footprint
SPEC.loader.exec_module(footprint)


class GitRepo:
    def __init__(self, directory: str) -> None:
        self.root = Path(directory)
        self.git("init")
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

    def commit_all(self, message: str = "init") -> str:
        self.git("add", "-A")
        self.git("commit", "-m", message)
        return self.git("rev-parse", "HEAD")


class FootprintTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = GitRepo(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, check=False)

    def test_clean_diff_and_untracked_file(self) -> None:
        self.repo.write("src/app.py", "a = 1\nb = 2\nc = 3\n")
        base = self.repo.commit_all("base")
        self.repo.write("src/app.py", "a = 1\nb = 20\n")
        self.repo.write("src/new.py", "x = 1\ny = 2\n")

        res = footprint.compute_footprint(self.repo.root, base)
        self.assertEqual(res["added"], 3)
        self.assertEqual(res["deleted"], 2)
        self.assertEqual(res["net"], 1)
        self.assertEqual(res["files_changed"], 2)
        self.assertEqual(res["new_files"], ["src/new.py"])
        self.assertEqual(res["tripwires"], [])
        self.assertEqual(res["line"], "Footprint: +3/-2 (net +1), 2 files (1 new), 0 new deps; tripwires: none")

    def test_runtime_dependencies_across_manifests(self) -> None:
        self.repo.write("package.json", json.dumps({"dependencies": {"react": "^18"}, "devDependencies": {"vitest": "^1"}}))
        self.repo.write("pyproject.toml", '[project]\nname = "demo"\ndependencies = ["httpx>=0.27"]\n')
        self.repo.write("requirements.txt", "flask==3.0.0\n# comment\n")
        self.repo.write("Cargo.toml", '[package]\nname = "demo"\n[dependencies]\nserde = "1"\n')
        self.repo.write("go.mod", "module example.com/demo\n\ngo 1.22\n\nrequire (\n\tgithub.com/pkg/errors v0.9.1\n)\n")
        base = self.repo.commit_all("base")

        self.repo.write(
            "package.json",
            json.dumps({"dependencies": {"react": "^18", "lodash": "^4"}, "devDependencies": {"vitest": "^1", "eslint": "^9"}}),
        )
        self.repo.write("pyproject.toml", '[project]\nname = "demo"\ndependencies = ["httpx>=0.27", "pydantic>=2"]\n')
        self.repo.write("requirements.txt", "flask==3.0.0\nrequests>=2.32\n-r base.txt\n")
        self.repo.write("Cargo.toml", '[package]\nname = "demo"\n[dependencies]\nserde = "1"\ntokio = "1"\n')
        self.repo.write(
            "go.mod",
            "module example.com/demo\n\ngo 1.22\n\nrequire\t(\n\tgithub.com/pkg/errors v0.9.1\n"
            "\tgithub.com/spf13/cobra v1.8.0\n\tgolang.org/x/sys v0.18.0 // indirect\n)\n"
            "require\tgithub.com/google/uuid v1.6.0\n",
        )

        res = footprint.compute_footprint(self.repo.root, base)
        added_names = {(d["manifest"], d["name"]) for d in res["new_deps"]}
        self.assertEqual(
            added_names,
            {
                ("package.json", "lodash"),
                ("pyproject.toml", "pydantic"),
                ("requirements.txt", "requests"),
                ("Cargo.toml", "tokio"),
                ("go.mod", "github.com/spf13/cobra"),
                ("go.mod", "github.com/google/uuid"),
            },
        )
        self.assertTrue(all(t["pause"] for t in res["tripwires"] if t["kind"] == "new-dep"))
        self.assertIn("+6 deps", res["line"])

    def test_toml_fallback_parser(self) -> None:
        pyproject = '[project]\nname = "demo"\ndependencies = [\n  "requests>=2",\n  "Click[extra]",\n]\n[tool.poetry.dependencies]\npython = "^3.9"\nmy_pkg = "^1.0"\n'
        cargo = '[dependencies]\nserde = "1.0"\n"dash-crate" = { version = "0.2" }\n[dev-dependencies]\ninsta = "1"\n'
        proj, poetry, _ = footprint.parse_toml_fallback(pyproject)
        _, _, cargo_deps = footprint.parse_toml_fallback(cargo)
        self.assertEqual(proj, {"requests", "click"})
        self.assertEqual(poetry, {"my-pkg"})
        self.assertEqual(cargo_deps, {"serde", "dash-crate"})

    def test_oversized_crossing_growth_and_skips(self) -> None:
        self.repo.write("src/auth.py", "\n".join(f"x{i} = {i}" for i in range(995)) + "\n")
        self.repo.write("src/big.py", "\n".join(f"y{i} = {i}" for i in range(1005)) + "\n")
        self.repo.write("src/shrinking.py", "\n".join(f"z{i} = {i}" for i in range(1020)) + "\n")
        base = self.repo.commit_all("base")

        # auth crosses 1000, big grows further above 1000, shrinking stays >1000 but gets shorter (no tripwire)
        self.repo.write("src/auth.py", "\n".join(f"x{i} = {i}" for i in range(1010)) + "\n")
        self.repo.write("src/big.py", "\n".join(f"y{i} = {i}" for i in range(1012)) + "\n")
        self.repo.write("src/shrinking.py", "\n".join(f"z{i} = {i}" for i in range(1005)) + "\n")
        # lockfile, minified asset, and planf3 spec should all be skipped
        self.repo.write("package-lock.json", "\n".join("{}" for _ in range(1200)) + "\n")
        self.repo.write("dist/app.min.js", "\n".join("var a=1;" for _ in range(1200)) + "\n")
        self.repo.write("specs/demo.plan.md", "\n".join("# line" for _ in range(1200)) + "\n")

        res = footprint.compute_footprint(self.repo.root, base)
        self.assertEqual(
            res["oversized_files"],
            [
                {"file": "src/auth.py", "before": 995, "after": 1010, "kind": "crossed"},
                {"file": "src/big.py", "before": 1005, "after": 1012, "kind": "grew"},
            ],
        )
        size_trips = {t["detail"]: t["pause"] for t in res["tripwires"] if t["kind"] == "over-1000"}
        self.assertEqual(
            size_trips,
            {
                "src/auth.py: 995->1010": True,
                "src/big.py: 1005->1012": False,
            },
        )
        self.assertIn("over-1000(src/auth.py: 995->1010)", res["line"])

    def test_oversized_exact_boundaries(self) -> None:
        self.repo.write("src/at_limit.py", "\n".join(f"a{i} = {i}" for i in range(999)) + "\n")
        self.repo.write("src/cross.py", "\n".join(f"b{i} = {i}" for i in range(1000)) + "\n")
        self.repo.write("src/grow_ok.py", "\n".join(f"c{i} = {i}" for i in range(1001)) + "\n")
        self.repo.write("src/grow_pause.py", "\n".join(f"d{i} = {i}" for i in range(1001)) + "\n")
        base = self.repo.commit_all("base")

        self.repo.write("src/at_limit.py", "\n".join(f"a{i} = {i}" for i in range(1000)) + "\n")
        self.repo.write("src/cross.py", "\n".join(f"b{i} = {i}" for i in range(1001)) + "\n")
        self.repo.write("src/grow_ok.py", "\n".join(f"c{i} = {i}" for i in range(1151)) + "\n")
        self.repo.write("src/grow_pause.py", "\n".join(f"d{i} = {i}" for i in range(1152)) + "\n")

        res = footprint.compute_footprint(self.repo.root, base)
        trips = {t["detail"]: t["pause"] for t in res["tripwires"] if t["kind"] == "over-1000"}
        self.assertEqual(
            trips,
            {
                "src/cross.py: 1000->1001": True,
                "src/grow_ok.py: 1001->1151": False,
                "src/grow_pause.py: 1001->1152": True,
            },
        )

    def test_shortcut_markers_with_and_without_trigger(self) -> None:
        self.repo.write("src/cache.py", "CACHE = {}\n")
        base = self.repo.commit_all("base")
        self.repo.write(
            "src/cache.py",
            "++i\n"
            "# simplicity: dict scan up to 1k keys; add LRU when memory grows\n"
            "# ponytail: global lock, split per tenant when contention hits\n"
            "# simplicity: naive retry\n"
            'NOTE = "simplicity: prose inside string is not a comment"\n'
            "CACHE = {}\n",
        )
        res = footprint.compute_footprint(self.repo.root, base)
        self.assertEqual(len(res["shortcuts"]), 3)
        self.assertEqual([s["line"] for s in res["shortcuts"]], [2, 3, 4])
        self.assertTrue(res["shortcuts"][0]["has_trigger"])
        self.assertTrue(res["shortcuts"][1]["has_trigger"])
        self.assertFalse(res["shortcuts"][2]["has_trigger"])
        self.assertIn("shortcut-no-trigger(src/cache.py:4)", res["line"])

    def test_paths_scoping_and_json_cli(self) -> None:
        self.repo.write("src/a.py", "a = 1\n")
        self.repo.write("src/b.py", "b = 1\n")
        base = self.repo.commit_all("base")
        self.repo.write("src/a.py", "a = 2\n")
        self.repo.write("src/b.py", "b = 2\n")
        self.repo.write("other/c.py", "c = 3\n")

        proc = self.run_cli("--repo-root", str(self.repo.root), "--base", base, "--paths", "src/a.py", "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["files_changed"], 1)
        self.assertEqual(payload["added"], 1)
        self.assertEqual(payload["deleted"], 1)
        self.assertIn("Footprint: +1/-1 (net 0), 1 file (0 new)", payload["line"])

    def test_invalid_base_and_bad_args_exit_2(self) -> None:
        self.repo.write("a.txt", "hi\n")
        self.repo.commit_all("base")
        bad_base = self.run_cli("--repo-root", str(self.repo.root), "--base", "does-not-exist")
        self.assertEqual(bad_base.returncode, 2)
        self.assertIn("footprint:", bad_base.stderr)
        bad_max = self.run_cli("--repo-root", str(self.repo.root), "--base", "HEAD", "--max-lines", "-5")
        self.assertEqual(bad_max.returncode, 2)
        missing_root = self.run_cli("--repo-root", str(self.repo.root / "nope"), "--base", "HEAD")
        self.assertEqual(missing_root.returncode, 2)
        missing_plan = self.run_cli("--repo-root", str(self.repo.root), "--base", "HEAD", "--plan", "specs/nope.plan.md")
        self.assertEqual(missing_plan.returncode, 2)

    def test_course_area_map_unmapped_and_protected_hits(self) -> None:
        self.repo.write(
            "specs/COURSE.md",
            "# Project Course\n\n## North Star\nKeep billing lean.\n\n"
            "## Protected Boundaries\n- `src/billing/core.py` — ledger invariants.\n\n"
            "## Area & Verification Map\n"
            "| Area | Paths | Verification | Invariants |\n"
            "| --- | --- | --- | --- |\n"
            "| Billing | `src/billing/` | `pytest` | none |\n"
            "| UI | `src/ui/` | `npm test` | none |\n",
        )
        self.repo.write("src/billing/core.py", "a = 1\n")
        self.repo.write("src/ui/view.ts", "export const x = 1;\n")
        base = self.repo.commit_all("base")

        self.repo.write("src/billing/core.py", "a = 1\nb = 2\nc = 3\n")
        self.repo.write("src/ui/view.ts", "export const x = 2;\n")
        self.repo.write("misc/extra.py", "z = 9\n")

        res = footprint.compute_footprint(self.repo.root, base)
        self.assertIsNotNone(res["course"])
        self.assertEqual(res["course"]["north_star"], "Keep billing lean.")
        self.assertEqual(res["course"]["protected_hits"], ["src/billing/core.py"])
        self.assertEqual(res["course"]["unmapped_files"], ["misc/extra.py"])
        areas_by_name = {a["area"]: (a["added"], a["deleted"], a["files"]) for a in res["areas"]}
        self.assertEqual(areas_by_name["Billing"], (2, 0, 1))
        self.assertEqual(areas_by_name["UI"], (1, 1, 1))

    def test_no_course_fallback_and_plan_unplanned_files(self) -> None:
        self.repo.write("src/a.py", "a = 1\n")
        self.repo.write(
            "specs/demo.plan.md",
            "# Plan: Demo\n\n- Created: 2026-12-09\n- Status: active\n"
            "- Course fit: serves M1\n\n## Goal\nDemo.\n\n"
            "## Acceptance criteria\n\n- [ac-a] A works.\n\n"
            "## Phase 1: Build\n\n### [ ] task-a: Edit a\n- Serves: ac-a\n- Files: `src/a.py`\n"
            "- Check (agent): `true`\n- Expect: exit 0\n- Evidence: Not run.\n\n"
            "## Notes\n\n```markdown\n- Files: `src/sneaky.py`\n```\n",
        )
        base = self.repo.commit_all("base")
        self.repo.write("src/a.py", "a = 2\n")
        self.repo.write("src/sneaky.py", "s = 1\n")
        self.repo.write("specs/demo.plan.md", (self.repo.root / "specs/demo.plan.md").read_text(encoding="utf-8") + "\n")

        res = footprint.compute_footprint(self.repo.root, base, plan_path=Path("specs/demo.plan.md"))
        self.assertIsNone(res["course"])
        self.assertEqual(res["areas"][0]["area"], "src/")
        self.assertEqual(res["plan_drift"]["unplanned_files"], ["src/sneaky.py"])
        self.assertEqual(res["plan_drift"]["course_fit"], "serves M1")

        # Standalone fallback (plan.py absent): indented field after - Files: must not mark files planned
        self.repo.write(
            "specs/fallback.plan.md",
            "# Plan: Fallback\n- Created: 2026-12-09\n- Status: active\n\n## Phase 1: Build\n\n"
            "### [ ] task-a: Edit a\n- Files: `src/a.py`\n  - Check (agent): `src/sneaky.py`\n",
        )
        fb = footprint.compute_plan_drift(
            self.repo.root, Path("specs/fallback.plan.md"), ["src/a.py", "src/sneaky.py"],
            plan_parser_path=Path("/nonexistent/plan.py"),
        )
        self.assertEqual(fb["unplanned_files"], ["src/sneaky.py"])

    def test_markdown_and_render_t3_html_escaping_and_layout(self) -> None:
        self.repo.write(
            "specs/COURSE.md",
            "# Project Course\n\n## North Star\nKeep core <lean>.\n\n"
            "## Area & Verification Map\n| Area | Paths | Verification | Invariants |\n"
            "| --- | --- | --- | --- |\n| PR & Review Suite | `src/core/` | `pytest` | none |\n",
        )
        self.repo.write("misc/app.py", "x = 1\n")
        self.repo.write("src/core/ok.py", "y = 1\n")
        base = self.repo.commit_all("base")
        self.repo.write("misc/app.py", "x = 2\ny = 3\n")

        out_html = self.repo.root / "out" / "drift.html"
        md_proc = self.run_cli(
            "--repo-root", str(self.repo.root), "--base", base,
            "--reviewer", "gpt-6.2-sol|APPROVE|ok (touches <OrderService> cleanly)",
            "--reviewer", "claude-opus-5-5|APPROVE|ok (stays in misc/)",
            "--fixes", "fixed <tag> nit",
            "--markdown",
        )
        self.assertEqual(md_proc.returncode, 0, md_proc.stderr)
        self.assertIn("<details>", md_proc.stdout)
        self.assertIn("Architecture &amp; Course Drift: ok", md_proc.stdout)
        self.assertIn("`gpt-6.2-sol` (APPROVE): ok (touches &lt;OrderService&gt; cleanly)", md_proc.stdout)
        self.assertIn("fixed &lt;tag&gt; nit", md_proc.stdout)
        self.assertIn("Keep core &lt;lean&gt;.", md_proc.stdout)

        # Also verify code-span area names with '&' are NOT double-escaped inside backticks
        self.repo.write("src/core/ok.py", "y = 2\n")
        md_area = self.run_cli("--repo-root", str(self.repo.root), "--base", base, "--markdown")
        self.assertEqual(md_area.returncode, 0, md_area.stderr)
        self.assertIn("`PR & Review Suite`", md_area.stdout)
        self.assertNotIn("`PR &amp; Review Suite`", md_area.stdout)

        # Verify newlines in code spans are escaped so they cannot break out of Markdown <details>
        weird_res = dict(footprint.compute_footprint(self.repo.root, base))
        weird_res["course"] = {"north_star": "Clean", "areas": [], "unmapped_files": ["bad\n\n<b>x</b>"], "protected_hits": []}
        weird_md = footprint.render_markdown(weird_res)
        self.assertIn("`bad\\n\\n<b>x</b>`", weird_md)
        self.assertNotIn("bad\n\n", weird_md)

        # Reset src/core/ok.py so only unmapped misc/app.py changed for the empty-mapped-areas HTML check
        self.repo.write("src/core/ok.py", "y = 1\n")
        html_proc = self.run_cli(
            "--repo-root", str(self.repo.root), "--base", base,
            "--reviewer", 'gpt-6.2-sol|CHANGES|warn: <script>alert(1)</script> drift',
            "--course-fit", "<b>Custom & Fit</b>",
            "--render-t3", str(out_html),
        )
        self.assertEqual(html_proc.returncode, 0, html_proc.stderr)
        self.assertTrue(out_html.is_file())
        rendered = out_html.read_text(encoding="utf-8")
        self.assertIn("DRIFT WARN", rendered)
        self.assertIn("No mapped areas touched.", rendered)
        self.assertNotIn("No files changed.", rendered)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", rendered)
        self.assertNotIn("<script>alert(1)</script>", rendered)
        self.assertIn("&lt;b&gt;Custom &amp; Fit&lt;/b&gt;", rendered)
        self.assertIn("var(--card)", rendered)
        self.assertNotRegex(rendered, r"height\s*:\s*100%|[0-9]+vh\b")

    def test_plain_plan_files_annotations_and_dir_prefixes(self) -> None:
        self.repo.write("convex/schema.ts", "export default {};\n")
        self.repo.write("convex/old.ts", "export const old = 1;\n")
        self.repo.write("postgres/migrations/0003_init.sql", "select 1;\n")
        self.repo.write(
            "specs/plain.plan.md",
            "# Plan: Plain\n\n- Created: 2026-12-12\n- Status: active\n\n## Goal\nPlain paths.\n\n"
            "## Acceptance criteria\n\n- [ac-a] A works.\n\n"
            "## Phase 1: Build\n\n### [ ] task-a: Edit plain\n- Serves: ac-a\n"
            "- Files: convex/schema.ts, convex/old.ts (deleted, legacy), convex/new.ts (new), postgres/migrations/\n"
            "- Check (agent): true\n- Expect: exit 0\n- Evidence: Not run.\n\n"
            "### [ ] task-b: Owner step\n- Serves: ac-a\n- Files: none (owner-run reset)\n"
            "- Check (agent): true\n- Expect: exit 0\n- Evidence: Not run.\n",
        )
        base = self.repo.commit_all("base")
        self.repo.write("convex/schema.ts", "export default { ok: true };\n")
        (self.repo.root / "convex/old.ts").unlink()
        self.repo.write("convex/new.ts", "export const added = 1;\n")
        self.repo.write("postgres/migrations/0004_next.sql", "select 2;\n")

        res = footprint.compute_footprint(self.repo.root, base, plan_path=Path("specs/plain.plan.md"))
        self.assertEqual(res["plan_drift"]["declared_count"], 4)
        self.assertEqual(res["plan_drift"]["unplanned_files"], [])
        self.assertEqual(footprint.overall_status(res, []), "ok")

        # Unplanned docs/specs files (including code snippets under docs/ and specs/) stay caution
        self.repo.write("docs/extra.md", "# Note\n")
        self.repo.write("docs/example.py", "print('hi')\n")
        self.repo.write("specs/demo.ts", "export const demo = 1;\n")
        res_doc = footprint.compute_footprint(self.repo.root, base, plan_path=Path("specs/plain.plan.md"))
        self.assertEqual(res_doc["plan_drift"]["unplanned_files"], ["docs/example.py", "docs/extra.md", "specs/demo.ts"])
        self.assertEqual(res_doc["unplanned_code"], [])
        self.assertEqual(footprint.overall_status(res_doc, []), "caution")

        # Unplanned new code module fires pause-class unplanned-code tripwire -> warn
        self.repo.write("src/surprise.ts", "export const x = 1;\n")
        res2 = footprint.compute_footprint(self.repo.root, base, plan_path=Path("specs/plain.plan.md"))
        self.assertEqual(res2["plan_drift"]["unplanned_files"], ["docs/example.py", "docs/extra.md", "specs/demo.ts", "src/surprise.ts"])
        self.assertEqual(res2["unplanned_code"], ["src/surprise.ts"])
        self.assertIn("unplanned-code(src/surprise.ts)", res2["line"])
        self.assertTrue(any(t["kind"] == "unplanned-code" and t["pause"] for t in res2["tripwires"]))
        self.assertEqual(footprint.overall_status(res2, []), "warn")

    def test_approved_protected_boundary_clears_warn_and_invalidates_on_edit(self) -> None:
        self.repo.write(
            "specs/COURSE.md",
            "# Project Course\n\n## North Star\nKeep billing lean.\n\n"
            "## Protected Boundaries\n- `src/billing/core.py` — ledger invariants.\n\n"
            "## Area & Verification Map\n"
            "| Area | Paths | Verification | Invariants |\n"
            "| --- | --- | --- | --- |\n"
            "| Billing | `src/billing/` | `pytest` | none |\n",
        )
        self.repo.write("src/billing/core.py", "a = 1\n")
        base = self.repo.commit_all("base")
        self.repo.write("src/billing/core.py", "a = 2\n")

        unapproved = footprint.compute_footprint(self.repo.root, base)
        self.assertEqual(unapproved["course"]["unapproved_protected_hits"], ["src/billing/core.py"])
        self.assertEqual(unapproved["course"]["approved_protected_hits"], [])
        self.assertEqual(footprint.overall_status(unapproved, []), "warn")

        # Write a blob-pinned spec_guard allow-path approval ref matching base -> worktree
        from_entry = footprint.git_tree_entry(self.repo.root, base, "src/billing/core.py")
        to_entry = footprint.worktree_entry(self.repo.root, "src/billing/core.py")
        approvals = json.dumps([
            {"kind": "allow-path", "path": "src/billing/core.py", "from_entry": from_entry, "to_entry": to_entry}
        ])
        blob_oid = subprocess.run(
            ["git", "-C", str(self.repo.root), "hash-object", "-w", "--stdin"],
            input=approvals,
            text=True,
            capture_output=True,
            check=True,
        ).stdout.strip()
        tree_oid = subprocess.run(
            ["git", "-C", str(self.repo.root), "mktree"],
            input=f"100644 blob {blob_oid}\tapprovals.json\n",
            text=True,
            capture_output=True,
            check=True,
        ).stdout.strip()
        # Approval on an unrelated branch/prefix with identical blobs must NOT clear current branch warning
        self.repo.git("update-ref", "refs/spec-guard/branch/unrelated/inv-other/start-tree", tree_oid)
        cross_branch = footprint.compute_footprint(self.repo.root, base)
        self.assertEqual(cross_branch["course"]["approved_protected_hits"], [])
        self.assertEqual(cross_branch["course"]["unapproved_protected_hits"], ["src/billing/core.py"])
        self.assertEqual(footprint.overall_status(cross_branch, []), "warn")

        # Matching current branch invocation clears warning; explicit wrong --guard-prefix does not
        cur_branch = self.repo.git("symbolic-ref", "--short", "HEAD")
        cur_prefix = f"refs/spec-guard/branch/{cur_branch}/inv-1"
        self.repo.git("update-ref", f"{cur_prefix}/start-tree", tree_oid)
        wrong_prefix = footprint.compute_footprint(self.repo.root, base, guard_prefix="refs/spec-guard/branch/other/inv-9")
        self.assertEqual(wrong_prefix["course"]["approved_protected_hits"], [])
        self.assertEqual(footprint.overall_status(wrong_prefix, []), "warn")

        approved = footprint.compute_footprint(self.repo.root, base, guard_prefix=cur_prefix)
        self.assertEqual(approved["course"]["approved_protected_hits"], ["src/billing/core.py"])
        self.assertEqual(approved["course"]["unapproved_protected_hits"], [])
        self.assertEqual(footprint.overall_status(approved, []), "ok")
        md = footprint.render_markdown(approved)
        self.assertIn("Architecture &amp; Course Drift: ok", md)
        self.assertIn("`src/billing/core.py` (approved)", md)
        rendered = footprint.render_t3_html(approved)
        self.assertIn("DRIFT OK", rendered)
        self.assertIn("src/billing/core.py (approved)", rendered)

        # Changing one byte invalidates the blob-pinned approval immediately
        self.repo.write("src/billing/core.py", "a = 3\n")
        tampered = footprint.compute_footprint(self.repo.root, base, guard_prefix=cur_prefix)
        self.assertEqual(tampered["course"]["approved_protected_hits"], [])
        self.assertEqual(tampered["course"]["unapproved_protected_hits"], ["src/billing/core.py"])
        self.assertEqual(footprint.overall_status(tampered, []), "warn")

    def test_dev_dependencies_across_manifests_and_fallback(self) -> None:
        self.repo.write("package.json", json.dumps({"dependencies": {"react": "^18"}, "devDependencies": {"vitest": "^1"}}))
        self.repo.write(
            "pyproject.toml",
            '[project]\nname = "demo"\n[project.optional-dependencies]\ndev = ["pytest>=8"]\n'
            '[dependency-groups]\nlint = ["ruff>=0.4"]\n'
            '[tool.poetry.dev-dependencies]\nblack = "^24"\n'
            '[tool.poetry.group.dev.dependencies]\nmypy = "^1"\n',
        )
        self.repo.write("Cargo.toml", '[package]\nname = "demo"\n[dev-dependencies]\ninsta = "1"\n')
        base = self.repo.commit_all("base")

        head_pyproject = (
            '[project]\nname = "demo"\n[project.optional-dependencies]\ndev = ["pytest>=8", "coverage>=7"]\n'
            '[dependency-groups]\nlint = [{include-group = "dev"}, "ruff>=0.4", "pyright>=1.1"]\n'
            '[tool.poetry.dev-dependencies]\nblack = "^24"\nflake8 = "^7"\n'
            '[tool.poetry.group.dev.dependencies]\nmypy = "^1"\nisort = "^5"\n'
        )
        head_cargo = '[package]\nname = "demo"\n[dev-dependencies]\ninsta = "1"\ncriterion = "0.5"\n'
        self.repo.write(
            "package.json",
            json.dumps({"dependencies": {"react": "^18"}, "devDependencies": {"vitest": "^1", "browse": "0.12.0"}}),
        )
        self.repo.write("pyproject.toml", head_pyproject)
        self.repo.write("Cargo.toml", head_cargo)

        res = footprint.compute_footprint(self.repo.root, base)
        dev_added = {(d["manifest"], d["name"]) for d in res["new_dev_deps"]}
        self.assertEqual(
            dev_added,
            {
                ("package.json", "browse"),
                ("pyproject.toml", "coverage"),
                ("pyproject.toml", "pyright"),
                ("pyproject.toml", "flake8"),
                ("pyproject.toml", "isort"),
                ("Cargo.toml", "criterion"),
            },
        )
        self.assertEqual(res["new_deps"], [])
        self.assertTrue(all(t["pause"] for t in res["tripwires"] if t["kind"] == "new-dev-dep"))
        self.assertIn("new-dev-dep(browse)", res["line"])
        self.assertIn("(+6 dev)", footprint.render_markdown(res))
        self.assertIn("(+6 dev)", footprint.render_t3_html(res))

        # Verify Python 3.9/3.10 fallback branch actually executed by parse_manifest_all
        with mock.patch.object(footprint, "tomllib", None):
            _, fb_py = footprint.parse_manifest_all("pyproject.toml", head_pyproject)
            _, fb_cargo = footprint.parse_manifest_all("Cargo.toml", head_cargo)
        self.assertEqual(fb_py, {"pytest", "coverage", "ruff", "pyright", "black", "flake8", "mypy", "isort"})
        self.assertNotIn("dev", fb_py)
        self.assertEqual(fb_cargo, {"insta", "criterion"})

    def test_lockfile_deltas_boundaries_formats_and_plan_exemption(self) -> None:
        # Format unit checks
        self.assertEqual(
            footprint.count_lockfile_packages("pnpm-lock.yaml", "lockfileVersion: '9.0'\npackages:\n  a@1.0.0:\n    dev: true\n  'b@2.0.0': {resolution: {}}\n"),
            2,
        )
        self.assertEqual(
            footprint.count_lockfile_packages("package-lock.json", json.dumps({"packages": {"": {}, "node_modules/a": {}, "node_modules/b": {}}})),
            2,
        )
        self.assertEqual(
            footprint.count_lockfile_packages("package-lock.json", json.dumps({"dependencies": {"a": {}, "b": {}, "c": {}}})),
            3,
        )
        self.assertEqual(
            footprint.count_lockfile_packages("yarn.lock", "# comment\n__metadata:\n  version: 6\nfoo@^1:\n  version: 1\nbar@^2:\n  version: 2\n"),
            2,
        )
        self.assertEqual(footprint.count_lockfile_packages("Cargo.lock", '[[package]]\nname = "a"\n[[package]]\nname = "b"\n'), 2)
        self.assertEqual(footprint.count_lockfile_packages("uv.lock", '[[package]]\nname = "a"\n'), 1)
        self.assertEqual(footprint.count_lockfile_packages("go.sum", "mod/a v1.0.0 h1:abc\nmod/a v1.0.0/go.mod h1:def\nmod/b v2.0.0 h1:ghi\n"), 2)
        self.assertIsNone(footprint.count_lockfile_packages("composer.lock", "{}"))

        # Exact boundary: +25 clean vs +26 pause-class
        base_pnpm = "lockfileVersion: '9.0'\npackages:\n  base@1.0.0:\n    dev: false\n"
        self.repo.write("pnpm-lock.yaml", base_pnpm)
        self.repo.write(
            "specs/lock.plan.md",
            "# Plan: Lock\n- Created: 2026-12-14\n- Status: active\n\n## Phase 1: Update\n\n"
            "### [ ] task-a: Update lock\n- Files: `pnpm-lock.yaml`\n",
        )
        base = self.repo.commit_all("base")

        self.repo.write("pnpm-lock.yaml", base_pnpm + "".join(f"  pkg{i}@1.0.0:\n    dev: true\n" for i in range(25)))
        res_25 = footprint.compute_footprint(self.repo.root, base)
        self.assertEqual(res_25["lockfile_deltas"], [])
        self.assertFalse(any(t["kind"] == "lockfile-delta" for t in res_25["tripwires"]))

        self.repo.write("pnpm-lock.yaml", base_pnpm + "".join(f"  pkg{i}@1.0.0:\n    dev: true\n" for i in range(26)))
        res_26 = footprint.compute_footprint(self.repo.root, base)
        self.assertEqual(len(res_26["lockfile_deltas"]), 1)
        self.assertEqual(res_26["lockfile_deltas"][0]["delta"], 26)
        self.assertTrue(any(t["kind"] == "lockfile-delta" and t["pause"] for t in res_26["tripwires"]))
        self.assertIn("lockfile-delta(pnpm-lock.yaml: +26 pkgs)", res_26["line"])

        # Explicit declaration in --plan Files: exempts lockfile-delta
        res_exempt = footprint.compute_footprint(self.repo.root, base, plan_path=Path("specs/lock.plan.md"))
        self.assertEqual(res_exempt["lockfile_deltas"], [])
        self.assertFalse(any(t["kind"] == "lockfile-delta" for t in res_exempt["tripwires"]))

    def test_install_policy_files_and_plan_exemption(self) -> None:
        self.repo.write(
            "specs/policy.plan.md",
            "# Plan: Policy\n- Created: 2026-12-14\n- Status: active\n\n## Phase 1: Policy\n\n"
            "### [ ] task-a: Pin toolchain\n- Files: `rust-toolchain`, `.npmrc`, `pnpm-workspace.yaml`, `packages/`\n",
        )
        base = self.repo.commit_all("base")

        self.repo.write("pnpm-workspace.yaml", "packages:\n  - packages/*\n")
        self.repo.write(".npmrc", "shamefully-hoist=true\n")
        self.repo.write("packages/app/.npmrc", "strict-peer-dependencies=false\n")
        self.repo.write(".cargo/config.toml", "[build]\njobs = 4\n")
        self.repo.write("rust-toolchain", "1.82.0\n")

        res_unplanned = footprint.compute_footprint(self.repo.root, base)
        self.assertEqual(
            res_unplanned["install_policy_hits"],
            [".cargo/config.toml", ".npmrc", "packages/app/.npmrc", "pnpm-workspace.yaml", "rust-toolchain"],
        )
        self.assertTrue(all(t["pause"] for t in res_unplanned["tripwires"] if t["kind"] == "install-policy"))

        # Exact declared files (incl. root rust-toolchain) are exempted; broad directory `packages/` does NOT exempt packages/app/.npmrc
        res_planned = footprint.compute_footprint(self.repo.root, base, plan_path=Path("specs/policy.plan.md"))
        self.assertEqual(res_planned["install_policy_hits"], [".cargo/config.toml", "packages/app/.npmrc"])
        self.assertNotIn("rust-toolchain", res_planned["plan_drift"]["unplanned_files"])

    def test_prod_test_doc_classification_and_history_modes(self) -> None:
        self.repo.write("src/app.py", "x = 1\n")
        self.repo.commit_all("c1: initial prod")

        # Merge commit (--no-ff) touching prod code
        self.repo.git("checkout", "-b", "feat-prod")
        self.repo.write("src/app.py", "x = 2\ny = 3\n")
        self.repo.commit_all("prod change on branch")
        self.repo.git("checkout", "-")
        self.repo.git("merge", "--no-ff", "feat-prod", "-m", "merge prod PR")
        head_prod_merge = self.repo.git("rev-parse", "HEAD")

        h0 = footprint.compute_footprint(self.repo.root, head_prod_merge, history_count=3)
        self.assertEqual(h0["history"]["zero_prod_streak"], 0)
        self.assertEqual(h0["history"]["commits"][0]["prod_lines"], 3)

        # Merge commit (--no-ff) touching test harness only
        self.repo.git("checkout", "-b", "feat-test")
        self.repo.write("tests/harness.py", "def helper():\n    return 1\n")
        self.repo.commit_all("test harness")
        self.repo.git("checkout", "-")
        self.repo.git("merge", "--no-ff", "feat-test", "-m", "merge test PR")
        head_1_zero = self.repo.git("rev-parse", "HEAD")

        h1 = footprint.compute_footprint(self.repo.root, head_1_zero, history_count=3)
        self.assertEqual(h1["history"]["zero_prod_streak"], 1)
        self.assertEqual(h1["history"]["commits"][0]["prod_lines"], 0)
        self.assertEqual(h1["history"]["commits"][0]["test_lines"], 2)

        # Direct/squash commit touching docs only -> streak becomes 2
        self.repo.write("docs/notes.md", "# Notes\nDetails.\n")
        head_2_zero = self.repo.commit_all("squash docs PR")

        # Working tree diff is test-only + lockfile (ignored in prod/test/doc split)
        self.repo.write("tests/test_app.py", "def test_ok():\n    assert True\n")
        self.repo.write("pnpm-lock.yaml", "lockfileVersion: '9.0'\npackages:\n")
        res = footprint.compute_footprint(self.repo.root, head_2_zero, history_count=3)
        self.assertEqual(res["prod_lines"], 0)
        self.assertEqual(res["test_lines"], 2)
        self.assertEqual(res["doc_lines"], 0)
        self.assertTrue(res["test_or_docs_only"])
        self.assertEqual(res["history"]["zero_prod_streak"], 2)
        self.assertEqual(len(res["history"]["commits"]), 3)
        md = footprint.render_markdown(res)
        self.assertIn("Diff split:** prod 0 / test 2 / doc 0 (test/docs only)", md)
        self.assertIn("zero-prod streak 2", md)
        self.assertIn("zero-prod streak 2", footprint.render_t3_html(res))
        self.assertIn("(test/docs only)", footprint.render_t3_html(res))

        # Manifest files like requirements.txt count as prod, NOT doc / test_or_docs_only
        self.repo.write("requirements.txt", "requests>=2.32\n")
        res_req = footprint.compute_footprint(self.repo.root, head_2_zero)
        self.assertEqual(res_req["prod_lines"], 1)
        self.assertEqual(res_req["doc_lines"], 0)
        self.assertFalse(res_req["test_or_docs_only"])

        # Negative --history exits 2
        bad_hist = self.run_cli("--repo-root", str(self.repo.root), "--base", head_2_zero, "--history", "-1")
        self.assertEqual(bad_hist.returncode, 2)


if __name__ == "__main__":
    unittest.main()

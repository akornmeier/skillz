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
        self.git("config", "core.excludesfile", "/dev/null")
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

    def test_clean_diff_empty_markdown_and_untracked_file(self) -> None:
        self.repo.write("src/app.py", "a = 1\nb = 2\nc = 3\n")
        base = self.repo.commit_all("base")
        self.repo.write("src/app.py", "a = 1\nb = 20\n")
        self.repo.write("src/new.py", "x = 1\ny = 2\n")

        res = footprint.compute_footprint(self.repo.root, base)
        self.assertEqual((res["added"], res["deleted"], res["net"]), (3, 2, 1))
        self.assertEqual(res["files_changed"], 2)
        self.assertEqual(res["new_files"], ["src/new.py"])
        self.assertEqual((res["behavior_lines"], res["test_lines"], res["doc_lines"]), (5, 0, 0))
        self.assertFalse(res["high_risk_size"])
        self.assertFalse(res["test_or_docs_only"])
        self.assertEqual(res["tripwires"], [])
        self.assertEqual(res["line"], "Footprint: +3/-2 (net +1), 2 files (1 new), 0 new deps; tripwires: none")
        # Clean diffs return empty --markdown output
        self.assertEqual(footprint.render_markdown(res), "")
        md_proc = self.run_cli("--repo-root", str(self.repo.root), "--base", base, "--markdown")
        self.assertEqual(md_proc.returncode, 0, md_proc.stderr)
        self.assertEqual(md_proc.stdout, "")

    def test_runtime_and_dev_dependencies_across_manifests(self) -> None:
        self.repo.write("package.json", json.dumps({"dependencies": {"react": "^18"}, "devDependencies": {"vitest": "^1"}}))
        self.repo.write(
            "pyproject.toml",
            '[project]\nname = "demo"\ndependencies = ["httpx>=0.27"]\n'
            '[project.optional-dependencies]\ndev = ["pytest>=8"]\n'
            '[dependency-groups]\nlint = ["ruff>=0.4"]\n'
            '[tool.poetry.dependencies]\npython = "^3.9"\n[tool.poetry.dev-dependencies]\nblack = "^24"\n'
            '[tool.poetry.group.dev.dependencies]\nmypy = "^1"\n',
        )
        self.repo.write("requirements.txt", "flask==3.0.0\n# comment\n")
        self.repo.write("Cargo.toml", '[package]\nname = "demo"\n[dependencies]\nserde = "1"\n[dev-dependencies]\ninsta = "1"\n')
        self.repo.write("go.mod", "module example.com/demo\n\ngo 1.22\n\nrequire (\n\tgithub.com/pkg/errors v0.9.1\n)\n")
        base = self.repo.commit_all("base")

        self.repo.write(
            "package.json",
            json.dumps({"dependencies": {"react": "^18", "lodash": "^4"}, "devDependencies": {"vitest": "^1", "browse": "0.12.0"}}),
        )
        self.repo.write(
            "pyproject.toml",
            '[project]\nname = "demo"\ndependencies = ["httpx>=0.27", "pydantic>=2"]\n'
            '[project.optional-dependencies]\ndev = ["pytest>=8", "coverage>=7"]\n'
            '[dependency-groups]\nlint = [{include-group = "dev"}, "ruff>=0.4", "pyright>=1.1"]\n'
            '[tool.poetry.dependencies]\npython = "^3.9"\nmy_pkg = "^1.0"\n'
            '[tool.poetry.dev-dependencies]\nblack = "^24"\nflake8 = "^7"\n'
            '[tool.poetry.group.dev.dependencies]\nmypy = "^1"\nisort = "^5"\n',
        )
        self.repo.write("requirements.txt", "flask==3.0.0\nrequests>=2.32\n-r base.txt\n")
        self.repo.write(
            "Cargo.toml",
            '[package]\nname = "demo"\n[dependencies]\nserde = "1"\n"dash-crate" = { version = "0.2" }\n'
            '[dependencies.tokio]\nversion = "1"\n[dev-dependencies]\ninsta = "1"\ncriterion = "0.5"\n',
        )
        self.repo.write(
            "go.mod",
            "module example.com/demo\n\ngo 1.22\n\nrequire\t(\n\tgithub.com/pkg/errors v0.9.1\n"
            "\tgithub.com/spf13/cobra v1.8.0\n\tgolang.org/x/sys v0.18.0 // indirect\n)\n"
            "require\tgithub.com/google/uuid v1.6.0\n",
        )

        res = footprint.compute_footprint(self.repo.root, base)
        self.assertEqual(
            {(d["manifest"], d["name"]) for d in res["new_deps"]},
            {
                ("package.json", "lodash"),
                ("pyproject.toml", "pydantic"),
                ("pyproject.toml", "my-pkg"),
                ("requirements.txt", "requests"),
                ("Cargo.toml", "dash-crate"),
                ("Cargo.toml", "tokio"),
                ("go.mod", "github.com/spf13/cobra"),
                ("go.mod", "github.com/google/uuid"),
            },
        )
        self.assertEqual(
            {(d["manifest"], d["name"]) for d in res["new_dev_deps"]},
            {
                ("package.json", "browse"),
                ("pyproject.toml", "coverage"),
                ("pyproject.toml", "pyright"),
                ("pyproject.toml", "flake8"),
                ("pyproject.toml", "isort"),
                ("Cargo.toml", "criterion"),
            },
        )
        self.assertTrue(all(t["pause"] for t in res["tripwires"] if t["kind"] in ("new-dep", "new-dev-dep")))
        self.assertIn("+8 deps", res["line"])

        # S6: URL fragment '#' inside quoted TOML string must not truncate remaining deps (both tomllib and fallback)
        url_toml = '[project]\nname = "demo"\ndependencies = ["foo @ https://example.org/foo.whl#sha256=abc", "bar>=1"]\n'
        rt_std, _ = footprint.parse_manifest_all("pyproject.toml", url_toml)
        self.assertEqual(rt_std, {"foo", "bar"})
        with mock.patch.object(footprint, "tomllib", None):
            rt_fb, _ = footprint.parse_manifest_all("pyproject.toml", url_toml)
        self.assertEqual(rt_fb, {"foo", "bar"})

    def test_oversized_advisory_and_skips_tests_and_evidence_json(self) -> None:
        self.repo.write("src/auth.py", "\n".join(f"x{i} = {i}" for i in range(1000)) + "\n")
        self.repo.write("src/grow_ok.py", "\n".join(f"g{i} = {i}" for i in range(1001)) + "\n")
        self.repo.write("src/big.py", "\n".join(f"y{i} = {i}" for i in range(1001)) + "\n")
        self.repo.write("src/shrinking.py", "\n".join(f"z{i} = {i}" for i in range(1020)) + "\n")
        base = self.repo.commit_all("base")

        # D-006: over-1000 crossings and growth are strictly advisory (pause: False)
        self.repo.write("src/auth.py", "\n".join(f"x{i} = {i}" for i in range(1001)) + "\n")
        self.repo.write("src/grow_ok.py", "\n".join(f"g{i} = {i}" for i in range(1151)) + "\n")
        self.repo.write("src/big.py", "\n".join(f"y{i} = {i}" for i in range(1201)) + "\n")
        self.repo.write("src/shrinking.py", "\n".join(f"z{i} = {i}" for i in range(1005)) + "\n")
        # pono #536 test files, pono #533 staging/evidence JSON, lockfiles, minified, plan files must all be skipped
        self.repo.write("tests/big_harness_test.py", "\n".join(f"t{i} = {i}" for i in range(1300)) + "\n")
        self.repo.write("src/auth.test.ts", "\n".join(f"const t{i} = {i};" for i in range(1300)) + "\n")
        self.repo.write("specs/aria-evidence/run1.json", "\n".join("{}" for _ in range(1300)) + "\n")
        self.repo.write("staging/verify.json", "\n".join("{}" for _ in range(1300)) + "\n")
        self.repo.write("package-lock.json", "\n".join("{}" for _ in range(1200)) + "\n")
        self.repo.write("dist/app.min.js", "\n".join("var a=1;" for _ in range(1200)) + "\n")
        self.repo.write("specs/demo.plan.md", "\n".join("# line" for _ in range(1200)) + "\n")

        res = footprint.compute_footprint(self.repo.root, base)
        self.assertEqual(
            res["oversized_files"],
            [
                {"file": "src/auth.py", "before": 1000, "after": 1001, "kind": "crossed"},
                {"file": "src/big.py", "before": 1001, "after": 1201, "kind": "grew"},
                {"file": "src/grow_ok.py", "before": 1001, "after": 1151, "kind": "grew"},
            ],
        )
        size_trips = {t["detail"]: t["pause"] for t in res["tripwires"] if t["kind"] == "over-1000"}
        self.assertEqual(
            size_trips,
            {"src/auth.py: 1000->1001": False, "src/grow_ok.py: 1001->1151": False, "src/big.py: 1001->1201": False},
        )
        self.assertEqual(footprint.overall_status(res, []), "caution")

    def test_classify_agent_instructions_as_behavior_and_high_risk_size(self) -> None:
        # .agents #42 + S5/X3: executable instructions, infra/config code, and src/evidence/*.py are behavior
        for path in (
            "skills/sol-loop/SKILL.md",
            "AGENTS.md",
            "CLAUDE.md",
            "docs/AGENTS.md",
            "tests/CLAUDE.md",
            "skills/sol-loop/references/change-bar.md",
            "skills/planf3/workflows/build-plan.md",
            "docs/workflows/build.md",
            "skills/planf3/templates/plan.md",
            "skills/demo/templates/receipt.json",
            ".github/workflows/ci.yml",
            "docker-compose.yml",
            "tsconfig.json",
            "src/evidence/service.py",
            "requirements.txt",
            "src/core.py",
        ):
            with self.subTest(behavior=path):
                self.assertEqual(footprint.classify_path(path), "behavior")
        for path in ("tests/test_app.py", "src/foo.test.ts", "skills/sol-loop/evals/evals.json"):
            with self.subTest(test=path):
                self.assertEqual(footprint.classify_path(path), "test")
        for path in ("README.md", "docs/guide.md", "docs/example.py", "specs/demo.plan.md"):
            with self.subTest(doc=path):
                self.assertEqual(footprint.classify_path(path), "doc")
        for path in ("staging/verify.json", "specs/batch-evidence/run.json", "specs/task-3-9-staging.json"):
            with self.subTest(config=path):
                self.assertEqual(footprint.classify_path(path), "config")
        for path in ("pnpm-lock.yaml", "dist/app.min.js"):
            with self.subTest(ignore=path):
                self.assertEqual(footprint.classify_path(path), "ignore")

        self.repo.write("skills/demo/SKILL.md", "# Demo\n")
        base = self.repo.commit_all("base")
        self.repo.write("skills/demo/SKILL.md", "\n".join(f"rule {i}" for i in range(800)) + "\n")
        self.repo.write("staging/verify.json", "\n".join("{}" for _ in range(500)) + "\n")
        res_800 = footprint.compute_footprint(self.repo.root, base)
        self.assertEqual(res_800["behavior_lines"], 801)  # 800 added + 1 deleted
        self.assertTrue(res_800["high_risk_size"])
        self.assertFalse(res_800["test_or_docs_only"])
        self.assertIn("(high-risk >800)", footprint.render_markdown(res_800))

        # Test-only + evidence JSON reports test_or_docs_only=True
        self.repo.write("skills/demo/SKILL.md", "# Demo\n")
        self.repo.write("tests/test_ok.py", "def test_x():\n    assert True\n")
        res_test = footprint.compute_footprint(self.repo.root, base)
        self.assertEqual((res_test["behavior_lines"], res_test["test_lines"]), (0, 2))
        self.assertTrue(res_test["test_or_docs_only"])
        self.assertFalse(res_test["high_risk_size"])

    def test_course_longest_prefix_area_map_and_protected_hits(self) -> None:
        self.repo.write(
            "specs/COURSE.md",
            "# Project Course\n\n## North Star\nKeep skills lean.\n\n"
            "## Protected Boundaries\n- `skills/sol-loop/references/change-bar.md` — shared bar.\n\n"
            "## Area & Verification Map\n"
            "| Area | Paths | Verification | Invariants |\n"
            "| --- | --- | --- | --- |\n"
            "| Broad Skills | `skills/` | `node evals/scripts/validate-cases.mjs` | none |\n"
            "| PR & Review Suite | `skills/sol-loop/` | `pytest` | none |\n",
        )
        self.repo.write("skills/sol-loop/references/change-bar.md", "# Bar\n")
        self.repo.write("skills/other/SKILL.md", "# Other\n")
        base = self.repo.commit_all("base")

        self.repo.write("skills/sol-loop/references/change-bar.md", "# Bar\nupdated\n")
        self.repo.write("skills/other/SKILL.md", "# Other\nupdated\n")
        self.repo.write("misc/extra.py", "z = 9\n")

        res = footprint.compute_footprint(self.repo.root, base)
        self.assertEqual(res["course"]["protected_hits"], ["skills/sol-loop/references/change-bar.md"])
        self.assertEqual(res["course"]["unmapped_files"], ["misc/extra.py"])
        areas_by_name = {a["area"]: a["files"] for a in res["areas"]}
        self.assertEqual(areas_by_name, {"PR & Review Suite": 1, "Broad Skills": 1})
        self.assertEqual(footprint.overall_status(res, []), "warn")

    def test_trailing_punctuation_phase_scoping_and_pre_authorized_waivers(self) -> None:
        base_pnpm = "lockfileVersion: '9.0'\npackages:\n  base@1.0.0:\n    dev: false\n"
        self.repo.write("pnpm-lock.yaml", base_pnpm)
        self.repo.write("package.json", json.dumps({"dependencies": {"react": "^18"}, "devDependencies": {"vitest": "^1"}}))
        self.repo.write(
            "specs/multi.plan.md",
            "# Plan: Multi-phase\n\n- Created: 2026-12-15\n- Status: active\n"
            "- Pre-authorized: lodash (runtime helper)\n\n"
            "## Phase 1: Bootstrap\n\n### [ ] task-a: Lock and test support\n"
            "- Files: pnpm-lock.yaml, test/support/integrations/browserbase.ts (new)., postgres/migrations/ (new).\n"
            "- Pre-authorized: browse\n\n"
            "## Phase 2: Feature\n\n### [ ] task-b: Core\n"
            "- Files: `src/core.ts` (new).\n"
            "- Pre-authorized: .npmrc, packages/app/.npmrc, example.org/team/lodash, mycrate\n",
        )
        base = self.repo.commit_all("base")

        self.repo.write("pnpm-lock.yaml", base_pnpm + "".join(f"  pkg{i}@1.0.0:\n    dev: true\n" for i in range(26)))
        self.repo.write("test/support/integrations/browserbase.ts", "export const ok = true;\n")
        self.repo.write("postgres/migrations/0001_init.sql", "select 1;\n")
        self.repo.write("src/core.ts", "export const core = 1;\n")
        self.repo.write(".npmrc", "shamefully-hoist=true\n")
        self.repo.write(
            "package.json",
            json.dumps({"dependencies": {"react": "^18", "lodash": "^4"}, "devDependencies": {"vitest": "^1", "browse": "0.12.0"}}),
        )

        # Phase 1: trailing punctuation stripped cleanly, pnpm-lock.yaml declared, lodash + browse pre-authorized, .npmrc NOT in Phase 1
        res_p1 = footprint.compute_footprint(self.repo.root, base, plan_path=Path("specs/multi.plan.md"), phase=1)
        self.assertNotIn("test/support/integrations/browserbase.ts", res_p1["plan_drift"]["unplanned_files"])
        self.assertNotIn("postgres/migrations/0001_init.sql", res_p1["plan_drift"]["unplanned_files"])
        self.assertIn("src/core.ts", res_p1["unplanned_code"])
        self.assertEqual(res_p1["lockfile_deltas"], [])
        self.assertEqual(res_p1["new_deps"], [])
        self.assertEqual(res_p1["new_dev_deps"], [])
        self.assertEqual(res_p1["install_policy_hits"], [".npmrc"])
        self.assertEqual({(w["kind"], w["target"]) for w in res_p1["waivers"]}, {("new-dep", "lodash"), ("new-dev-dep", "browse")})

        # Phase 2: Phase 1's pnpm-lock.yaml and browse do NOT leak into Phase 2; header lodash + Phase 2 .npmrc ARE waived
        res_p2 = footprint.compute_footprint(self.repo.root, base, plan_path=Path("specs/multi.plan.md"), phase=2)
        self.assertNotIn("src/core.ts", res_p2["plan_drift"]["unplanned_files"])
        self.assertEqual(len(res_p2["lockfile_deltas"]), 1)
        self.assertEqual(res_p2["new_deps"], [])
        self.assertEqual([d["name"] for d in res_p2["new_dev_deps"]], ["browse"])
        self.assertEqual(res_p2["install_policy_hits"], [])
        self.assertEqual({(w["kind"], w["target"]) for w in res_p2["waivers"]}, {("new-dep", "lodash"), ("install-policy", ".npmrc")})
        md = footprint.render_markdown(res_p2)
        self.assertIn("Pre-authorized waivers", md)
        self.assertIn("`new-dep(lodash)`", md)
        self.assertIn("`install-policy(.npmrc)`", md)

        # S4: Pre-authorized must require exact case-sensitive package identity / repo-relative path (no basename/case spoofing)
        self.repo.write("package.json", json.dumps({"dependencies": {"react": "^18", "@other/lodash": "^1"}}))
        self.repo.write("go.mod", "module example.com/demo\nrequire github.com/other/lodash v1.0.0\nrequire example.org/Team/lodash v1.0.0\n")
        self.repo.write("Cargo.toml", '[package]\nname = "demo"\n[dependencies]\nMyCrate = "1"\n')
        self.repo.write("packages/App/.npmrc", "strict=true\n")
        res_exact = footprint.compute_footprint(self.repo.root, base, plan_path=Path("specs/multi.plan.md"), phase=2)
        self.assertEqual({d["name"] for d in res_exact["new_deps"]}, {"@other/lodash", "github.com/other/lodash", "example.org/Team/lodash", "MyCrate"})
        self.assertEqual(res_exact["install_policy_hits"], ["packages/App/.npmrc"])

    def test_unplanned_code_and_lockfile_formats_and_install_policy(self) -> None:
        self.assertEqual(footprint.count_lockfile_packages("pnpm-lock.yaml", "lockfileVersion: '9.0'\npackages:\n  a@1.0.0:\n    dev: true\n  'b@2.0.0': {resolution: {}}\n"), 2)
        self.assertEqual(footprint.count_lockfile_packages("package-lock.json", json.dumps({"packages": {"": {}, "node_modules/a": {}, "node_modules/b": {}}})), 2)
        self.assertEqual(footprint.count_lockfile_packages("package-lock.json", ""), 0)
        self.assertEqual(footprint.count_lockfile_packages("yarn.lock", "# c\n__metadata:\n  version: 6\nfoo@^1:\n  version: 1\nbar@^2:\n  version: 2\n"), 2)
        self.assertEqual(footprint.count_lockfile_packages("Cargo.lock", '[[package]]\nname = "a"\n[[package]]\nname = "b"\n'), 2)
        self.assertEqual(footprint.count_lockfile_packages("go.sum", "mod/a v1.0.0 h1:abc\nmod/a v1.0.0/go.mod h1:def\nmod/b v2.0.0 h1:ghi\n"), 2)
        self.assertIsNone(footprint.count_lockfile_packages("composer.lock", "{}"))

        self.repo.write(
            "specs/plain.plan.md",
            "# Plan: Plain\n- Created: 2026-12-15\n- Status: active\n\n## Phase 1: Build\n\n"
            "### [ ] task-a: Edit\n- Files: `src/a.py`, `rust-toolchain`, `packages/`\n\n"
            "## Notes\n```markdown\n- Files: `src/sneaky.py`\n```\n",
        )
        self.repo.write("src/a.py", "a = 1\n")
        base = self.repo.commit_all("base")

        self.repo.write("docs/example.py", "print('hi')\n")
        self.repo.write("specs/demo.ts", "export const d = 1;\n")
        self.repo.write("tests/helper_test.py", "def test_h(): pass\n")
        self.repo.write("staging/data.json", "{}\n")
        self.repo.write("src/sneaky.py", "s = 1\n")
        self.repo.write("skills/surprise/SKILL.md", "# Surprise\n")
        self.repo.write("rust-toolchain", "1.82.0\n")
        self.repo.write("packages/app/.npmrc", "strict=true\n")
        self.repo.write(".cargo/config.toml", "[build]\njobs = 4\n")

        res = footprint.compute_footprint(self.repo.root, base, plan_path=Path("specs/plain.plan.md"))
        self.assertEqual(res["unplanned_code"], ["skills/surprise/SKILL.md", "src/sneaky.py"])
        # Exact declared rust-toolchain exempted; broad directory packages/ does NOT exempt packages/app/.npmrc
        self.assertEqual(res["install_policy_hits"], [".cargo/config.toml", "packages/app/.npmrc"])

    def test_markdown_and_on_demand_t3_html_escaping_and_layout(self) -> None:
        self.repo.write(
            "specs/COURSE.md",
            "# Project Course\n\n## North Star\nKeep core <lean>.\n\n"
            "## Protected Boundaries\n- `src/core/ok.py` — protected.\n\n"
            "## Area & Verification Map\n| Area | Paths | Verification | Invariants |\n"
            "| --- | --- | --- | --- |\n| PR & Review Suite | `src/core/` | `pytest` | none |\n",
        )
        self.repo.write("src/core/ok.py", "y = 1\n")
        base = self.repo.commit_all("base")
        self.repo.write("src/core/ok.py", "y = 2\n")

        md_proc = self.run_cli(
            "--repo-root", str(self.repo.root), "--base", base,
            "--reviewer", "gpt-6.3-astra|APPROVE|ok (touches <OrderService>)",
            "--fixes", "fixed <tag> nit",
            "--markdown",
        )
        self.assertEqual(md_proc.returncode, 0, md_proc.stderr)
        self.assertIn("<details>", md_proc.stdout)
        self.assertNotIn("Course fit", md_proc.stdout)
        self.assertIn("`PR & Review Suite`", md_proc.stdout)
        self.assertNotIn("`PR &amp; Review Suite`", md_proc.stdout)
        self.assertIn("`gpt-6.3-astra` (APPROVE): ok (touches &lt;OrderService&gt;)", md_proc.stdout)
        self.assertIn("fixed &lt;tag&gt; nit", md_proc.stdout)

        # Escapes newlines inside backticks
        weird_res = dict(footprint.compute_footprint(self.repo.root, base))
        weird_res["course"] = {"north_star": "Clean", "areas": [], "unmapped_files": ["bad\n\n<b>x</b>"], "protected_hits": ["src/core/ok.py"]}
        weird_md = footprint.render_markdown(weird_res)
        self.assertIn("`bad\\n\\n<b>x</b>`", weird_md)
        self.assertNotIn("bad\n\n", weird_md)

        out_html = self.repo.root / "out" / "drift.html"
        html_proc = self.run_cli(
            "--repo-root", str(self.repo.root), "--base", base,
            "--reviewer", "gpt-6.3-astra|CHANGES|warn: <script>alert(1)</script> drift",
            "--render-t3", str(out_html),
        )
        self.assertEqual(html_proc.returncode, 0, html_proc.stderr)
        rendered = out_html.read_text(encoding="utf-8")
        self.assertIn("DRIFT WARN", rendered)
        self.assertNotIn("Course fit", rendered)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", rendered)
        self.assertNotIn("<script>alert(1)</script>", rendered)
        self.assertIn("var(--card)", rendered)
        self.assertNotRegex(rendered, r"height\s*:\s*100%|[0-9]+vh\b")

    def test_shortcuts_paths_scoping_and_bad_args(self) -> None:
        self.repo.write("src/a.py", "a = 1\n")
        self.repo.write("src/b.py", "b = 1\n")
        base = self.repo.commit_all("base")
        self.repo.write("src/a.py", "++i\n# simplicity: linear scan; index when >1k\n# simplicity: naive retry\na = 2\n")
        self.repo.write("src/b.py", "b = 2\n")

        proc = self.run_cli("--repo-root", str(self.repo.root), "--base", base, "--paths", "src/a.py", "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["files_changed"], 1)
        self.assertEqual([s["line"] for s in payload["shortcuts"]], [2, 3])
        self.assertEqual([s["has_trigger"] for s in payload["shortcuts"]], [True, False])
        self.assertIn("shortcut-no-trigger(src/a.py:3)", payload["line"])
        self.assertNotIn("history", payload)

        # Bad CLI args exit 2 (including removed --history flag under D-006)
        for bad in (
            ("--base", "does-not-exist"),
            ("--base", "HEAD", "--max-lines", "-1"),
            ("--base", "HEAD", "--history", "3"),
            ("--base", "HEAD", "--phase", "1"),
            ("--base", "HEAD", "--plan", "specs/nope.plan.md"),
            ("--base", "HEAD", "--context", "/no/such/context.txt"),
            ("--base", "HEAD", "--delta-from", "does-not-exist"),
        ):
            with self.subTest(bad=bad):
                self.assertEqual(self.run_cli("--repo-root", str(self.repo.root), *bad).returncode, 2)

    def test_single_batched_git_diff_and_cached_base_blob(self) -> None:
        # Negative control: old per-file loop invokes `git diff -U0` N times for N touched files
        for idx in range(4):
            self.repo.write(f"src/f{idx}.py", f"x = {idx}\n")
        self.repo.write("package.json", json.dumps({"dependencies": {"a": "1"}}))
        base = self.repo.commit_all("base")
        for idx in range(4):
            self.repo.write(f"src/f{idx}.py", f"x = {idx + 10}\n# simplicity: quick hack; fix when >100\n")
        self.repo.write("package.json", json.dumps({"dependencies": {"a": "1", "b": "2"}}))

        real_run_git = footprint.run_git
        calls: list[tuple[str, ...]] = []

        def spy(root, *args, **kwargs):
            calls.append(args)
            return real_run_git(root, *args, **kwargs)

        with mock.patch.object(footprint, "run_git", side_effect=spy):
            res = footprint.compute_footprint(self.repo.root, base)

        u0_calls = [c for c in calls if "diff" in c and "-U0" in c]
        self.assertLessEqual(len(u0_calls), 1, f"expected <=1 batched git diff -U0 call, got {len(u0_calls)}: {u0_calls}")
        self.assertEqual(len(res["shortcuts"]), 4)
        self.assertEqual([s["file"] for s in res["shortcuts"]], [f"src/f{i}.py" for i in range(4)])

    def test_review_bundle_round1_delta_untracked_secret_truncation_and_plain_doc(self) -> None:
        self.repo.write(
            "specs/COURSE.md",
            "# Project Course\n\n## North Star\nFast, lean skills.\n\n"
            "## Non-Goals\n- No third-party runtime deps.\n\n"
            "## Area & Verification Map\n| Area | Paths | Verification | Invariants |\n"
            "| --- | --- | --- | --- |\n| Core | `src/` | `pytest` | Pure stdlib only |\n",
        )
        self.repo.write(
            "specs/feat.plan.md",
            "# Plan: Feat\n- Created: 2026-12-21\n- Status: active\n\n## Phase 1: Build\n\n"
            "### [ ] task-a: Add helper\n- Files: `src/app.py`, `src/declared_new.py` (new)\n",
        )
        self.repo.write("src/app.py", "def run():\n    return 1\n")
        base = self.repo.commit_all("base")

        self.repo.write("src/app.py", "def run():\n    return 2\n")
        self.repo.write("src/declared_new.py", "HELPER = 42\n")
        self.repo.write("src/secret.pem", "-----BEGIN PRIVATE KEY-----\nSECRET_PEM_BODY\n")
        # R11: declared untracked symlink pointing outside repo must NOT be followed/inlined
        ext_secret_dir = tempfile.TemporaryDirectory()
        self.addCleanup(ext_secret_dir.cleanup)
        ext_secret = Path(ext_secret_dir.name) / "outside_secret.txt"
        ext_secret.write_text("OUTSIDE_SYMLINK_SECRET=never-leak\n", encoding="utf-8")
        (self.repo.root / "src/declared_link.py").symlink_to(ext_secret)
        self.repo.write(
            "specs/feat.plan.md",
            "# Plan: Feat\n- Created: 2026-12-21\n- Status: active\n\n## Phase 1: Build\n\n"
            "### [ ] task-a: Add helper\n- Files: `src/app.py`, `src/declared_new.py` (new), `src/declared_link.py` (new), `.envrc` (new), `.env-production` (new)\n",
        )
        self.repo.write(".env", "SECRET_API_KEY=super-secret-value\n")
        self.repo.write(".envrc", "export DIRENV_SECRET=do-not-leak-envrc\n")
        self.repo.write(".env-production", "PROD_SECRET=do-not-leak-envprod\n")
        self.repo.write("scratch_notes.txt", "PRIVATE_SCRATCH_TOKEN=do-not-inline\n")
        ctx = self.repo.root / "context.txt"
        ctx.write_text("Intent: return 2.\nChecks: pytest passed.\n", encoding="utf-8")

        out_bundle = self.repo.root / "bundle.md"
        proc = self.run_cli(
            "--repo-root", str(self.repo.root), "--base", base,
            "--plan", "specs/feat.plan.md", "--context", str(ctx),
            "--review-bundle", str(out_bundle), "--json",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        meta = json.loads(proc.stdout)
        bundle = out_bundle.read_text(encoding="utf-8")
        self.assertFalse(meta["plain_doc_only"])
        self.assertFalse(meta["bundle"]["truncated"])
        self.assertIn("Fast, lean skills.", bundle)
        self.assertIn("No third-party runtime deps.", bundle)
        self.assertIn("Pure stdlib only", bundle)
        self.assertIn("Intent: return 2.", bundle)
        self.assertIn("return 2", bundle)
        self.assertIn("HELPER = 42", bundle)
        # Undeclared untracked files, .env* (incl. .envrc/.env-production, R110), and symlinks MUST NOT be inlined
        for secret in ("super-secret-value", "do-not-leak-envrc", "do-not-leak-envprod", "do-not-inline", "SECRET_PEM_BODY", "OUTSIDE_SYMLINK_SECRET"):
            self.assertNotIn(secret, bundle)
        for named in (".env", ".envrc", ".env-production", "scratch_notes.txt", "src/declared_link.py"):
            self.assertIn(named, bundle)

        # Round 2 --delta-from: empty/binary/quoted-empty additions (R15, R16) and ++/-- hunk lines (R112)
        for tmp_name in (".env", ".envrc", ".env-production", "scratch_notes.txt", "src/secret.pem", "src/declared_link.py", "context.txt", "bundle.md"):
            (self.repo.root / tmp_name).unlink()
        r1_sha = self.repo.commit_all("r1")
        self.repo.write("src/app.py", "def run():\n    return 3\n++ not_a_header\n-- also_not_header\n")
        self.repo.write('src/empty "q".py', "")
        (self.repo.root / "src/bin_new.bin").write_bytes(b"\x00\x01\x02\xff")
        self.repo.write('src/a "quoted".py', "# simplicity: quoted path; fix later\n")
        self.repo.commit_all("r2 delta with empty, binary, quoted-empty, and ++ lines")
        r2_proc = self.run_cli(
            "--repo-root", str(self.repo.root), "--base", base,
            "--delta-from", r1_sha, "--review-bundle", str(out_bundle), "--json",
        )
        self.assertEqual(r2_proc.returncode, 0, r2_proc.stderr)
        r2_meta = json.loads(r2_proc.stdout)
        r2_text = out_bundle.read_text(encoding="utf-8")
        self.assertIn("return 3", r2_text)
        self.assertNotIn("HELPER = 42", r2_text)
        self.assertIn("Delta since", r2_text)
        self.assertEqual(r2_meta["bundle"]["delta_new_files"], 3)
        self.assertEqual(r2_meta["bundle"]["omitted_paths"], [])
        # src/app.py: -1 (return 2) +3 (return 3, ++ not_a_header, -- also_not_header) = 4; quoted.py: +1 -> total 5
        self.assertEqual(r2_meta["bundle"]["delta_changed_lines"], 5)
        self.assertIn('src/a "quoted".py', [s["file"] for s in r2_meta["shortcuts"]])
        self.assertIn("# simplicity: quoted path; fix later", r2_text)
        out_bundle.unlink()

        # Truncation lists every omitted path explicitly (tracked + committed so diff hits cap)
        self.repo.write("src/big_a.py", "A = '" + ("x" * 200) + "'\n")
        self.repo.write("src/big_b.py", "B = '" + ("y" * 200) + "'\n")
        self.repo.commit_all("big tracked files")
        with mock.patch.object(footprint, "MAX_BUNDLE_DIFF_BYTES", 180):
            res_trunc = footprint.compute_footprint(self.repo.root, base)
            text_trunc, binfo = footprint.build_review_bundle(self.repo.root, base, res_trunc)
        self.assertTrue(binfo["truncated"])
        self.assertIn("src/big_b.py", binfo["omitted_paths"])
        self.assertIn("TRUNCATED", text_trunc)
        for omitted in binfo["omitted_paths"]:
            self.assertIn(omitted, text_trunc)

        # Plain-doc-only diff flags plain_doc_only=True
        self.repo.git("reset", "--hard", base)
        for extra in ("src/big_a.py", "src/big_b.py", "context.txt", "bundle.md"):
            p = self.repo.root / extra
            if p.exists():
                p.unlink()
        self.repo.write("docs/guide.md", "# Updated guide\n")
        doc_res = footprint.compute_footprint(self.repo.root, base)
        self.assertTrue(doc_res["plain_doc_only"])
        doc_text, _ = footprint.build_review_bundle(self.repo.root, base, doc_res)
        self.assertIn("Review: none", doc_text)

    def test_bundle_lf_split_ignores_unicode_and_cr_separators(self) -> None:
        # R114: embedded \u2028/\r/\x0c inside added lines must not split diff chunks or skew delta counts under --paths
        self.repo.write("src/a.py", "a = 0\n")
        self.repo.write("src/b.py", "b = 0\n")
        base = self.repo.commit_all("base")
        r1 = base
        self.repo.write(
            "src/a.py",
            "x = 'before\u2028diff --git a/y b/y'\n"
            "y = 'after_sep_must_stay_in_a'\r\n"
            "z = 'formfeed\x0c+not_another_line'\n"
            "# simplicity: after sep; fix when >10\n",
        )
        self.repo.write("src/b.py", "b = 'unrelated_b_change'\n")
        self.repo.commit_all("embedded separators")

        out_bundle = self.repo.root / "scoped_bundle.md"
        proc = self.run_cli(
            "--repo-root", str(self.repo.root), "--base", base,
            "--paths", "src/a.py", "--delta-from", r1,
            "--review-bundle", str(out_bundle), "--json",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        meta = json.loads(proc.stdout)
        text = out_bundle.read_text(encoding="utf-8")
        self.assertEqual(meta["bundle"]["omitted_paths"], [])
        self.assertEqual(meta["bundle"]["delta_changed_lines"], 5)
        self.assertEqual([(s["file"], s["line"]) for s in meta["shortcuts"]], [("src/a.py", 4)])
        self.assertIn("after_sep_must_stay_in_a", text)
        self.assertNotIn("unrelated_b_change", text)

        # R116 & R118: untracked --plan itself is not inlined, and U+2028/CR inside Evidence cannot spoof a Files: line
        self.repo.write("scratch_u2028.txt", "SECRET_U2028_BODY\n")
        self.repo.write("scratch_cr.txt", "SECRET_CR_BODY\n")
        (self.repo.root / "specs").mkdir(parents=True, exist_ok=True)
        (self.repo.root / "specs/untracked.plan.md").write_bytes(
            (
                "# Plan: Untracked\n- Created: 2026-12-21\n- Status: active\n\n## Phase 1: Build\n\n"
                "### [ ] task-a: Edit\n- Files: `src/a.py`\n"
                "- Check (agent): `true`\n- Expect: exit 0.\n"
                "- Evidence: passed\u2028- Files: `scratch_u2028.txt`\n"
                "- Evidence: ok\r- Files: `scratch_cr.txt`\n"
                "\n## Notes\nUNTRACKED_PLAN_BODY_MARKER\n"
            ).encode("utf-8")
        )
        proc_plan = self.run_cli(
            "--repo-root", str(self.repo.root), "--base", base,
            "--plan", "specs/untracked.plan.md", "--review-bundle", str(out_bundle), "--json",
        )
        self.assertEqual(proc_plan.returncode, 0, proc_plan.stderr)
        plan_meta = json.loads(proc_plan.stdout)
        plan_bundle = out_bundle.read_text(encoding="utf-8")
        for secret in ("UNTRACKED_PLAN_BODY_MARKER", "SECRET_U2028_BODY", "SECRET_CR_BODY"):
            self.assertNotIn(secret, plan_bundle)
        for name in ("specs/untracked.plan.md", "scratch_u2028.txt", "scratch_cr.txt"):
            self.assertIn(name, plan_meta["bundle"]["named_only_untracked"])
            self.assertNotIn(name, plan_meta["bundle"]["inlined_untracked"])
            self.assertNotIn(name, plan_meta["plan_drift"]["declared_files"])


if __name__ == "__main__":
    unittest.main()

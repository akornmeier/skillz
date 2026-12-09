"""Unit tests for sol-loop's footprint.py using temporary git repositories; standard library only."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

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
        size_trips = [t for t in res["tripwires"] if t["kind"] == "over-1000"]
        self.assertEqual(len(size_trips), 2)
        self.assertTrue(all(not t["pause"] for t in size_trips))
        self.assertIn("over-1000(src/auth.py: 995->1010)", res["line"])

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


if __name__ == "__main__":
    unittest.main()

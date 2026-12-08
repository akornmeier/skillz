"""Isolated fixture tests for evals/scripts/validate-cases.mjs gitignore handling."""

import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
REQUIRED_PROFILES = [
    "fast/economical",
    "balanced/default",
    "highest-reasoning",
]


class ValidateCasesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tree = Path(self.temp.name).resolve() / "fixture"
        (self.tree / "evals/scripts").mkdir(parents=True)
        shutil.copy2(
            REPO_ROOT / "evals/scripts/validate-cases.mjs",
            self.tree / "evals/scripts/validate-cases.mjs",
        )
        shutil.copy2(
            REPO_ROOT / "evals/profiles.example.json",
            self.tree / "evals/profiles.example.json",
        )
        shutil.copy2(
            REPO_ROOT / "evals/run-record.schema.json",
            self.tree / "evals/run-record.schema.json",
        )
        self._write_good_skill("good")
        self._write_vendor_skill("vendor")

    def _write_good_skill(self, name):
        skill_dir = self.tree / "skills" / name
        (skill_dir / "evals").mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Valid fixture skill.\n---\n\n# {name}\n",
            encoding="utf-8",
        )
        cases = [
            {
                "id": f"{name}-case-{index}",
                "summary": f"Case {index}",
                "setup": "Fresh workspace.",
                "prompt": f"Run case {index}.",
                "expectedBehavior": ["Follows skill guidance", "Produces valid output"],
                "forbiddenBehavior": ["Skips validation", "Modifies unrelated files"],
            }
            for index in range(1, 4)
        ]
        (skill_dir / "evals/evals.json").write_text(
            json.dumps(
                {
                    "schema": 1,
                    "skill": name,
                    "requiredProfiles": REQUIRED_PROFILES,
                    "cases": cases,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    def _write_vendor_skill(self, name):
        skill_dir = self.tree / "skills" / name
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Vendor fixture skill.\n---\n\n"
            f"See [broken](/missing-target/).\n",
            encoding="utf-8",
        )

    def _git_init(self):
        subprocess.run(
            ["git", "init", "-q"],
            cwd=self.tree,
            check=True,
            text=True,
            capture_output=True,
        )

    def _run_validator(self):
        return subprocess.run(
            ["node", str(self.tree / "evals/scripts/validate-cases.mjs")],
            cwd=self.tree,
            text=True,
            capture_output=True,
        )

    def test_non_git_tree_checks_vendor_and_fails(self):
        result = self._run_validator()
        self.assertEqual(result.returncode, 1)
        self.assertIn("vendor", result.stderr)

    def test_git_repo_without_ignore_rule_checks_vendor_and_fails(self):
        self._git_init()
        result = self._run_validator()
        self.assertEqual(result.returncode, 1)
        self.assertIn("vendor", result.stderr)

    def test_gitignored_vendor_folder_is_skipped_and_named(self):
        self._git_init()
        (self.tree / ".gitignore").write_text("skills/vendor/\n", encoding="utf-8")
        result = self._run_validator()
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("SKIPPED (gitignored): vendor", result.stdout)
        self.assertIn(
            "VALID: 1 skills, 3 cases, 9 minimum fresh profile runs",
            result.stdout,
        )

    def test_non_ignored_broken_folder_still_fails_when_vendor_is_ignored(self):
        self._git_init()
        (self.tree / ".gitignore").write_text("skills/vendor/\n", encoding="utf-8")
        other_dir = self.tree / "skills/untracked-no-evals"
        other_dir.mkdir(parents=True)
        (other_dir / "SKILL.md").write_text(
            "---\nname: untracked-no-evals\ndescription: Missing evals.\n---\n\n# Body\n",
            encoding="utf-8",
        )
        result = self._run_validator()
        self.assertEqual(result.returncode, 1)
        self.assertIn("untracked-no-evals", result.stderr)
        self.assertNotIn("vendor", result.stderr)


if __name__ == "__main__":
    unittest.main()

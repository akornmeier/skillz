"""Offline pr-wait readiness tests with stubbed GitHub reads; standard library only."""

from __future__ import annotations

import contextlib
import importlib.machinery
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "pr-wait"
_loader = importlib.machinery.SourceFileLoader("pr_wait", str(SCRIPT))
_spec = importlib.util.spec_from_loader("pr_wait", _loader)
pr_wait = importlib.util.module_from_spec(_spec)
_loader.exec_module(pr_wait)

HEAD = "abc1234" + "0" * 33


def node(login: str, body: str = "", bot: bool = False, **extra) -> dict:
    author = {"login": login, "__typename": "Bot" if bot else "User"}
    return {"id": f"{login}-{len(body)}", "url": "u", "body": body, "author": author, **extra}


def pull(comments=(), reviews=(), threads=()) -> dict:
    return {
        "url": "https://github.com/o/r/pull/1", "state": "OPEN", "headRefOid": HEAD,
        "baseRefName": "main", "mergeStateStatus": "CLEAN", "author": {"login": "me"},
        "viewer": "me", "baseRef": {"target": {"oid": "base0"}},
        "comments": {"nodes": list(comments)}, "reviews": {"nodes": list(reviews)},
        "reviewThreads": {"nodes": list(threads)},
    }


def check(name: str, bucket: str = "pass") -> dict:
    return {"name": name, "bucket": bucket, "link": "l", "description": ""}


class ReadyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for target, value in (
            ("STATE_DIR", Path(temp.name)),
            ("required_checks", lambda repo, base: {"ci"}),
            ("gh", mock.Mock(side_effect=pr_wait.GhError("offline", False))),
        ):
            patcher = mock.patch.object(pr_wait, target, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def watch(self, pr: dict, checks: dict, polls: int = 3) -> tuple[int | None, str]:
        """Poll a fresh watcher; return its exit code (None if it kept waiting)."""
        watcher = pr_wait.Watcher("o/r", 1, "ready", 5)
        watcher.fetch_pr = lambda: pr
        watcher.fetch_checks = lambda: checks
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try:
                for _ in range(polls):
                    watcher.poll()
                    watcher.baseline = False
            except SystemExit as stop:
                return stop.code, out.getvalue()
        return None, out.getvalue()

    def test_ready_when_green_without_any_review(self):
        code, out = self.watch(pull(), {"ci": check("ci")})
        self.assertEqual(code, 0, out)
        self.assertIn("ready on abc1234", out)

    def test_waits_for_required_checks(self):
        code, _ = self.watch(pull(), {"ci": check("ci", "pending")})
        self.assertIsNone(code)

    def test_bot_comment_does_not_hold_ready(self):
        bot = node("some-reviewer[bot]", "Review in progress", bot=True)
        code, out = self.watch(pull(comments=[bot]), {"ci": check("ci")})
        self.assertEqual(code, 0, out)

    def test_unresolved_thread_blocks_ready(self):
        thread = {"isResolved": False, "path": "a.py", "line": 3,
                  "comments": {"nodes": [node("human", "please fix")]}}
        code, out = self.watch(pull(threads=[thread]), {"ci": check("ci")})
        self.assertEqual(code, 1, out)
        self.assertIn("blocked by 1 unresolved threads", out)

    def test_behind_branch_blocks_ready(self):
        pr = pull()
        pr["mergeStateStatus"] = "BEHIND"
        code, out = self.watch(pr, {"ci": check("ci")})
        self.assertEqual(code, 1, out)
        self.assertIn("merge state is BEHIND", out)

    def test_failed_required_check_exits(self):
        code, out = self.watch(pull(), {"ci": check("ci", "fail")})
        self.assertEqual(code, 1, out)
        self.assertIn("required check failed: ci", out)


if __name__ == "__main__":
    unittest.main()

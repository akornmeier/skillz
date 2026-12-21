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


def rollup_node(name: str, bucket: str = "pass", started: str = "2026-12-21T10:00:00Z", wf: str = "CI", event: str = "pull_request") -> dict:
    status = "IN_PROGRESS" if bucket == "pending" else "COMPLETED"
    conc = {"pass": "SUCCESS", "fail": "FAILURE", "cancel": "CANCELLED", "skipping": "SKIPPED"}.get(bucket)
    return {
        "__typename": "CheckRun", "name": name, "status": status, "conclusion": conc,
        "startedAt": started, "detailsUrl": "l",
        "checkSuite": {"workflowRun": {"event": event, "workflow": {"name": wf}}},
    }


def pull(comments=(), reviews=(), threads=(), checks=None) -> dict:
    nodes = [rollup_node(n, c["bucket"]) for n, c in (checks or {}).items()]
    rollup = None if checks is None else {"contexts": {"pageInfo": {"hasNextPage": False}, "nodes": nodes}}
    return {
        "url": "https://github.com/o/r/pull/1", "state": "OPEN", "headRefOid": HEAD,
        "baseRefName": "main", "mergeStateStatus": "CLEAN", "author": {"login": "me"},
        "viewer": "me", "baseRef": {"target": {"oid": "base0"}},
        "commits": {"nodes": [{"commit": {"statusCheckRollup": rollup}}]},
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
        if pr["commits"]["nodes"][0]["commit"]["statusCheckRollup"] is None:
            pr["commits"]["nodes"][0]["commit"]["statusCheckRollup"] = {
                "contexts": {"pageInfo": {"hasNextPage": False}, "nodes": [rollup_node(n, c["bucket"]) for n, c in checks.items()]},
            }
        watcher = pr_wait.Watcher("o/r", 1, "ready", 5)
        watcher.fetch_pr = lambda: pr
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

    def test_single_graphql_poll_rollup_bucket_parity_and_missing_pr_exit_2(self):
        # Verify statusCheckRollup bucket mapping matches gh pr checks (aggregate.go), incl. re-run dedupe & RANK
        wf_pr = {"workflowRun": {"event": "pull_request", "workflow": {"name": "CI"}}}
        wf_push = {"workflowRun": {"event": "push", "workflow": {"name": "CI"}}}
        contexts = [
            {"__typename": "CheckRun", "name": "ok-run", "status": "COMPLETED", "conclusion": "SUCCESS", "startedAt": "2026-12-21T10:00:00Z", "detailsUrl": "u1", "checkSuite": wf_pr},
            {"__typename": "CheckRun", "name": "skip-run", "status": "COMPLETED", "conclusion": "SKIPPED", "startedAt": "2026-12-21T10:00:00Z", "detailsUrl": "u2", "checkSuite": wf_pr},
            {"__typename": "CheckRun", "name": "neutral-run", "status": "COMPLETED", "conclusion": "NEUTRAL", "startedAt": "2026-12-21T10:00:00Z", "detailsUrl": "u3", "checkSuite": wf_pr},
            {"__typename": "CheckRun", "name": "cancel-run", "status": "COMPLETED", "conclusion": "CANCELLED", "startedAt": "2026-12-21T10:00:00Z", "detailsUrl": "u4", "checkSuite": wf_pr},
            {"__typename": "CheckRun", "name": "fail-run", "status": "COMPLETED", "conclusion": "FAILURE", "startedAt": "2026-12-21T10:00:00Z", "detailsUrl": "u5", "checkSuite": wf_pr},
            {"__typename": "CheckRun", "name": "timeout-run", "status": "COMPLETED", "conclusion": "TIMED_OUT", "startedAt": "2026-12-21T10:00:00Z", "detailsUrl": "u6", "checkSuite": wf_pr},
            {"__typename": "CheckRun", "name": "action-run", "status": "COMPLETED", "conclusion": "ACTION_REQUIRED", "startedAt": "2026-12-21T10:00:00Z", "detailsUrl": "u7", "checkSuite": wf_pr},
            # R21: gh pr checks maps STALE and STARTUP_FAILURE via default -> pending
            {"__typename": "CheckRun", "name": "startup-run", "status": "COMPLETED", "conclusion": "STARTUP_FAILURE", "startedAt": "2026-12-21T10:00:00Z", "detailsUrl": "u8", "checkSuite": wf_pr},
            {"__typename": "CheckRun", "name": "stale-run", "status": "COMPLETED", "conclusion": "STALE", "startedAt": "2026-12-21T10:00:00Z", "detailsUrl": "u9", "checkSuite": wf_pr},
            {"__typename": "CheckRun", "name": "queued-run", "status": "QUEUED", "conclusion": None, "startedAt": "2026-12-21T10:00:00Z", "detailsUrl": "u10", "checkSuite": wf_pr},
            {"__typename": "CheckRun", "name": "inprog-run", "status": "IN_PROGRESS", "conclusion": None, "startedAt": "2026-12-21T10:00:00Z", "detailsUrl": "u11", "checkSuite": wf_pr},
            {"__typename": "StatusContext", "context": "st-pass", "state": "SUCCESS", "createdAt": "2026-12-21T10:00:00Z", "targetUrl": "s1"},
            {"__typename": "StatusContext", "context": "st-pend", "state": "PENDING", "createdAt": "2026-12-21T10:00:00Z", "targetUrl": "s2"},
            {"__typename": "StatusContext", "context": "st-exp", "state": "EXPECTED", "createdAt": "2026-12-21T10:00:00Z", "targetUrl": "s3"},
            {"__typename": "StatusContext", "context": "st-fail", "state": "FAILURE", "createdAt": "2026-12-21T10:00:00Z", "targetUrl": "s4"},
            {"__typename": "StatusContext", "context": "st-err", "state": "ERROR", "createdAt": "2026-12-21T10:00:00Z", "targetUrl": "s5"},
            # R21: re-run of a failed job (same name/workflow/event, newer startedAt) MUST replace old failure with pass!
            {"__typename": "CheckRun", "name": "flaky", "status": "COMPLETED", "conclusion": "FAILURE", "startedAt": "2026-12-21T09:00:00Z", "detailsUrl": "f1", "checkSuite": wf_pr},
            {"__typename": "CheckRun", "name": "flaky", "status": "COMPLETED", "conclusion": "SUCCESS", "startedAt": "2026-12-21T09:05:00Z", "detailsUrl": "f2", "checkSuite": wf_pr},
            # Distinct events (pull_request pass + push fail) keep both and collapse worst-first via RANK -> fail
            {"__typename": "CheckRun", "name": "dup-event", "status": "COMPLETED", "conclusion": "SUCCESS", "startedAt": "2026-12-21T09:05:00Z", "detailsUrl": "d1", "checkSuite": wf_pr},
            {"__typename": "CheckRun", "name": "dup-event", "status": "COMPLETED", "conclusion": "FAILURE", "startedAt": "2026-12-21T09:00:00Z", "detailsUrl": "d2", "checkSuite": wf_push},
        ]
        parsed = pr_wait.checks_from_rollup({"contexts": {"pageInfo": {"hasNextPage": False}, "nodes": contexts}})
        expected = {
            "ok-run": "pass", "skip-run": "skipping", "neutral-run": "skipping", "cancel-run": "cancel",
            "fail-run": "fail", "timeout-run": "fail", "action-run": "fail",
            "startup-run": "pending", "stale-run": "pending", "queued-run": "pending", "inprog-run": "pending",
            "st-pass": "pass", "st-pend": "pending", "st-exp": "pending", "st-fail": "fail", "st-err": "fail",
            "flaky": "pass", "dup-event": "fail",
        }
        self.assertEqual({k: v["bucket"] for k, v in parsed.items()}, expected)

        # R19: absent rollup (None) returns None and triggers fetch_checks() fallback
        self.assertIsNone(pr_wait.checks_from_rollup(None))
        watcher_fb = pr_wait.Watcher("o/r", 1, "ready", 5)
        watcher_fb.fetch_checks = mock.Mock(return_value={"ci": check("ci")})
        self.assertEqual(watcher_fb.checks_for(pull(checks=None)), {"ci": check("ci")})
        watcher_fb.fetch_checks.assert_called_once()

        # Single gh call per poll when statusCheckRollup is embedded (zero fetch_checks calls!)
        pr_payload = pull(checks={"ci": check("ci")})
        gh_calls = []
        import json as _json
        fake_proc = mock.Mock(stdout=_json.dumps({"data": {"viewer": {"login": "me"}, "repository": {"pullRequest": pr_payload}}}))

        def fake_gh(args, allow=(0,)):
            gh_calls.append(args)
            return fake_proc

        with mock.patch.object(pr_wait, "gh", side_effect=fake_gh):
            watcher = pr_wait.Watcher("o/r", 1, "ready", 5)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                with self.assertRaises(SystemExit) as cm:
                    for _ in range(3):
                        watcher.poll()
                        watcher.baseline = False
            self.assertEqual(cm.exception.code, 0)
            # 2 polls to stabilize -> exactly 2 gh api graphql calls and 0 gh pr checks calls!
            self.assertEqual(len([c for c in gh_calls if c[:2] == ["api", "graphql"]]), 2, gh_calls)
            self.assertEqual([c for c in gh_calls if c[:2] == ["pr", "checks"]], [], gh_calls)

        # parse_target does NOT call gh pr view when --repo / URL is provided
        with mock.patch.object(pr_wait, "gh", side_effect=AssertionError("no startup gh pr view")):
            self.assertEqual(pr_wait.parse_target("https://github.com/o/r/pull/9", None), ("o/r", 9))

        # Missing PR from GraphQL fails fast with exit 2 (not treated as transient)
        null_proc = mock.Mock(stdout=_json.dumps({"data": {"viewer": {"login": "me"}, "repository": {"pullRequest": None}}}))
        with mock.patch.object(pr_wait, "gh", return_value=null_proc):
            watcher = pr_wait.Watcher("o/r", 999, "ready", 5)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                with self.assertRaises(SystemExit) as cm:
                    watcher.poll()
            self.assertEqual(cm.exception.code, 2)
            self.assertIn("cannot read o/r#999", out.getvalue())


if __name__ == "__main__":
    unittest.main()

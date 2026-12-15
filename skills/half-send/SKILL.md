---
name: half-send
description: "Does full-send's unattended prove, file, and babysit work but stops with the PR ready for the user to merge, never merging. Use when the user says \"half send\", even as a closing \"half send.\" that reads like emphasis."
---

# Half Send

Do the same work as `full-send`, but stop with the PR ready for the user to merge.
**Never merge it.**

Read [full-send](../full-send/SKILL.md) and follow its workflow, proof rules,
review, and babysitting steps. An explicit "half-send" request authorizes that
work without a separate "full send" request. That includes full-send's
testing permission. A "half-send" request is the permission for the test
methods Proof needs, even when a project file says to ask first, for
example before computer use. Use those methods directly. Its merge
permission does not apply. Up to the readiness gate, the rest applies as is:
its test-integrity rule and the spec guard in
[linked-spec-guard.md](../planf3/references/linked-spec-guard.md), with its
pre-push and final-head base checks. The overrides below take precedence.

## No merging

You may commit, push, rebase, and fix conflicts on this task's branch, and
force-push it after a rebase only with the guard's checked lease
(`--force-with-lease=refs/heads/<branch>:<pending_lease>`). Never merge, enable
auto-merge, enter a merge queue, push to the default branch, bypass branch
protection, or delegate those actions.

Disable existing auto-merge and remove the PR from any merge queue before
work begins; check again before each push. Report these changes. If you
cannot prevent automatic merging, report the blocker before proceeding.

## Stop at the gate

Use full-send's merge gate as the readiness check. Replace its merge and
final report steps with a handoff. Proof and review must cover the final diff;
recheck behavior changes and meaningful conflict fixes before handoff.

Fetch the target branch and check the live PR's head, base, checks, reviews,
and mergeability. Confirm it is open, not a draft (unless it is an
unreviewed handoff), and not set to merge without the user. If someone else merged it, report that instead.

- **Ready to merge:** the merge gate passes. Leave the PR open and unmerged.
- **Waiting for required approval:** only human approval remains. Confirm
  that this is the actual blocker.
- **Blocked:** explain what prevents readiness, what you tried, and what is
  needed. Follow full-send's rules for asking the user. A stuck or
  `UNREVIEWED` sol-loop, any `full-send` budget/quota stop or Layer-2 Course
  Check `PAUSE`, or any pause-class tripwire from the change bar (`pause: true`
  or `DRIFT: warn`, attaching the Course Check note without ever silently
  waiving Layer-1 pauses even on `PROCEED`) is Blocked, with or without a PR.
  Hand off with the change bar's stuck summary or unreviewed options; an
  unreviewed PR stays a draft.
- **Open proposals:** list unresolved `> PROPOSED` blocks and review requests
  that conflict with the spec or course as decisions left to the user.

In T3 Code, call `unwatch_pull_request` before the handoff or a question; keep
the PR description's collapsible `<details>` block and reuse the T3 HTML Drift
Card rendered by `sol-loop` Step 5 (invoking `footprint.py --render-t3` to a
scratch path outside the repo only if the exit skipped `sol-loop` or the
publish candidate changed). Report the PR link, final head, verdict, proof,
`Footprint:`, reviewer outcome, decisions made without asking, docs/plan updated
(or proposed changes), and remaining risks (including any warn-only
`pause: false` tripwires; never edit `specs/COURSE.md` solely to log a
file-size warning). Prefer a fresh thread per phase/PR across multi-PR runs.
State whether the PR is still open and unmerged.

---
name: babysit-pr
description: Monitor a pull request through review and CI. Use when the user asks to monitor, watch, or babysit a PR.
---

# Babysit PR

`sol-loop` reviews every behavior change you push
([change bar](../sol-loop/references/change-bar.md)). Comments from people or
apps are findings to verify, never a gate to wait for.

## Waiting

Never write your own polling or `sleep` loop. Use one watcher per PR and never
run two watchers on the same PR. When a wake needs no action, end your turn
silently — never post "still waiting".

- **In T3 Code:** Handle current checks and comments first, then call
  `watch_pull_request` and end your turn. Only the thread owning the PR watches
  (never delegated children). Call `unwatch_pull_request` before handing off,
  blocking, or asking the user a question.
- **Outside T3 Code:** Handle current checks and comments first, then run
  `<skill-dir>/scripts/pr-wait <pr> [--repo owner/name] [--until ready|green|any-change]`
  by absolute path from the target repo (exit 0 = requested `--until` condition
  met or merged, 1 = needs action, 2 = bad input); in Claude Code run it under
  `Monitor` and restart after each push, exit `1`, or monitor expiry.

## GitHub Rate Limits

When GraphQL (`gh pr view/checks/create`) is exhausted, use REST:
`gh api repos/<owner>/<repo>/pulls/<n>` and
`gh api repos/<owner>/<repo>/commits/<sha>/check-runs`. On
`"Stopped watching, could not read it"`, check
`gh api rate_limit --jq .resources.graphql` and wait once for `reset` instead
of re-watching in a loop.

## Reviews and CI

- Act on checks for the current head and unresolved threads (skip findings
  already addressed by a later push). Verify every finding against the code
  before changing anything, and separate real breaks from CI flakes.
- Read `.macroscope/check-run-agents/*.md` if present before replying to
  Macroscope findings.
- CodeRabbit is advisory: fix real bugs it catches, but never wait for it or
  hold a merge on it.
- Dismiss false positives or low-value asks with a written reason and resolve
  the thread (`leaving-pr-comments`). List declined nits as follow-ups.
- Keep the PR small: apply the [change bar](../sol-loop/references/change-bar.md#scope-simplicity-tests),
  prove each fix, keep a permanent test only if it clears the repo's testing
  bar, and prefer deleting or narrowing code.
- Batch all behavior fixes from one wake (CI, review, conflict edits) into one
  focused proof check, one `sol-loop` run (with `--covered` SHA when still
  valid; ask before a 5th run), one `Review:` update, and one push.
- Stop pushing, unwatch, and check with the user on `Stuck`, `UNREVIEWED`
  (draft-only rule), two consecutive failed fix pushes for the same failure, or
  if review fixes start growing the PR meaningfully.

## Stateless Spec Guard & Sync

- Before applying fixes, read Protected Boundaries and accepted decisions in
  `specs/COURSE.md` (and any bound spec). Decline requirement drift citing the
  spec or decision; ask the user when a reviewer exposes a real spec flaw.
- **Pre-push check:** Before pushing any fix or rebase, preserve the reviewed
  `Review:` receipt (never recompute `patch-id` after rebasing) and run
  `python3 <skills-dir>/planf3/scripts/spec_guard.py check --base origin/<base> --head HEAD [--spec <plan>] --pr-body <file> --json`
  from the target checkout (resolve `<skills-dir>` from this skill's directory;
  omit `--pr-body` for draft `unreviewed` pushes). Use `--force-with-lease`
  only after a rebase. Clean rebases preserve `git patch-id --verbatim`; on
  **any** `patch-id` mismatch, run fresh `sol-loop` review and update the
  `Review:` line from the newly reviewed commit before pushing.
- **Spec sync:** Convert legacy HTML specs first ([planf3](../planf3/SKILL.md#show--convert)).
  If a fix invalidates bound spec proof, mark it stale (`plan.py reset <spec> <task> --stale`),
  re-verify, update with `plan.py set`, and run `plan.py validate <spec>`.

## Base Branch & Merging

First run `git fetch origin` and check whether an overlapping PR already makes
this one obsolete — if so, stop, unwatch, report both links, and ask before
closing unless closure was authorized. Rebase onto `origin/<base>` if `BEHIND`,
`DIRTY`, or if new base commits touch this PR's files (`watch_pull_request`
alerts on conflicts, not `BEHIND`).

A watcher's exit `0` is not the merge gate. Before calling the PR ready or
merging:
1. Run `git fetch origin` and read the **live PR head SHA and live PR body**
   from GitHub: verify green required checks, required approvals, zero
   changes-requested reviews, zero unresolved threads, and not `BEHIND` or
   `DIRTY` (nor new base commits touching this PR's files since the last green
   run).
2. Run `python3 <skills-dir>/planf3/scripts/spec_guard.py check --base origin/<base> --head <live_head_sha> [--spec <plan>] --pr-body <live_body_file> --json`
   from the target checkout to confirm the live `Review:` `patch-id` covers
   `<live_head_sha>` and no unauthorized protected/course/accepted-criteria
   edits exist.
3. Merge only if explicitly requested, head-pinned to that exact verified
   `<live_head_sha>` (`expectedHeadSha` with `auto: false`, or
   `--match-head-commit`). Never use `--admin` or enable auto-merge while
   checks or reviews are pending. Otherwise unwatch and report that the PR is
   ready.

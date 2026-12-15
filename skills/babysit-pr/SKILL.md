---
name: babysit-pr
description: Monitor a pull request through review and CI. Use when the user asks to monitor, watch, or babysit a PR.
---

# Babysit PR

`sol-loop` reviews every behavior change you push
([change bar](../sol-loop/references/change-bar.md)). Comments from people or
apps are findings to verify, never a gate to wait for.

## Waiting

Never write custom polling or `sleep` loops. Use one watcher per PR:
`watch_pull_request` in T3 Code, `scripts/pr-wait` everywhere else. Never run
both on one PR (watchers share one GitHub rate limit). When an event needs no
action, end your turn silently — never post "still waiting".

- **T3 Code (`watch_pull_request`):** Handle existing checks/comments first,
  then watch and end your turn. Only the thread owning the PR watches (never
  delegated children). A wake is news, not a merge decision. Always call
  `unwatch_pull_request` before handoff or asking a question. On
  `"Stopped watching, could not read it"`, check
  `gh api rate_limit --jq .resources.graphql` and wait for `reset` once instead
  of looping.
- **Elsewhere (`scripts/pr-wait`):** Run `<abs-path>/pr-wait <pr> [--repo owner/name] [--until ready|green|any-change]`.
  Exits `0` (met/merged), `1` (action needed: failed check, conflict, unresolved
  thread, closed), or `2` (bad input). Handle existing state first, then start
  (in Claude Code use Monitor at max timeout). Restart after push, exit `1`,
  monitor expiry, or resume. Never start a second pid for the same PR.

## GitHub Rate Limits

When GraphQL (`gh pr view/checks/create`) is exhausted, use REST:
`gh api repos/<owner>/<repo>/pulls/<n>` and
`gh api repos/<owner>/<repo>/commits/<sha>/check-runs`.

## Reviews & Fixes

Act on checks for the current head and unresolved threads; skip findings already
addressed by a later push. Verify each finding against the source, distinguish
repo failures from infra flakes, and apply the
[change bar](../sol-loop/references/change-bar.md#scope-simplicity-tests).

- Batch all behavior fixes from one wake (CI, review, conflict edits) into one
  focused proof check, one `sol-loop` run (with `--covered` SHA when still valid),
  one updated `Review:` line, and one push within the 4-run cap.
- `Stuck`: do not push; ask with the stuck summary. `UNREVIEWED`: follow the
  change bar's draft rule and ask. Two-attempt stop: stop pushing, unwatch, and
  escalate with logs.
- Dismiss false positives with a written reason and resolve the thread; use
  `leaving-pr-comments` for every PR comment posted on the user's behalf. List
  declined nits as follow-ups.

## Stateless Spec Guard & Sync

- Before applying fixes, read Protected Boundaries and accepted decisions in
  `specs/COURSE.md` (and any bound spec). Decline requirement drift citing the
  spec or decision; ask the user when a reviewer exposes a real spec flaw.
- **Pre-push check:** Before pushing any fix or rebase, preserve the reviewed
  `Review:` receipt (never recompute `patch-id` after rebasing) and run
  `python3 ../planf3/scripts/spec_guard.py check --base origin/<base> --head HEAD [--spec <plan>] --pr-body <file> --json`
  (omit `--pr-body` for draft `unreviewed` pushes). Use `--force-with-lease`
  only after a rebase. Clean rebases preserve `git patch-id --verbatim`; on
  **any** `patch-id` mismatch, run fresh `sol-loop` review and update the
  `Review:` line from the newly reviewed commit before pushing.
- **Spec sync:** Convert legacy HTML specs first ([planf3](../planf3/SKILL.md#show--convert)).
  If a fix invalidates bound spec proof, mark it stale (`plan.py reset <spec> <task> --stale`),
  re-verify, update with `plan.py set`, and run `plan.py validate <spec>`.

## Base Branch & Merging

Monitor `main` for `BEHIND`, `DIRTY`, or overlapping PRs (`watch_pull_request`
reports conflicts only, so check `BEHIND` yourself). If another PR makes this
one obsolete, stop watching and ask before closing.

A watcher's exit `0` is not the merge gate. Before calling ready or merging:
1. Run `git fetch origin` and read the **live PR head SHA and live PR body**
   from GitHub: verify green required checks, required approvals, zero
   changes-requested reviews, zero unresolved threads, and not `BEHIND` or
   `DIRTY` (nor new base commits touching this PR's files since the last green
   run).
2. Run `python3 ../planf3/scripts/spec_guard.py check --base origin/<base> --head <live_head_sha> [--spec <plan>] --pr-body <live_body_file> --json`
   to verify the live PR's `patch-id` `Review:` line covers `<live_head_sha>`
   and no unauthorized protected/course/accepted-criteria edits exist.
3. Merge only when explicitly authorized, head-pinned to that exact verified
   `<live_head_sha>` (`expectedHeadSha` with `auto: false`, or
   `--match-head-commit`). Never use `--admin` or enable auto-merge while checks
   or reviews are pending.

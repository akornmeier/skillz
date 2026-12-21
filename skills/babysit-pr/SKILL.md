---
name: babysit-pr
description: Monitor a pull request through review and CI. Use when the user asks to monitor, watch, or babysit a PR.
---

# Babysit PR

`sol-loop` reviews every behavior change you push ([change bar](../sol-loop/references/change-bar.md)). Comments from people or apps are findings to verify, never a gate to wait for.

## Waiting

Never write polling or `sleep` loops. Keep one watcher per PR; end turns silently when a wake needs no action (never post "still waiting").
- **T3 Code:** handle current checks/comments first, call `watch_pull_request`, end turn (PR-owning thread only; never delegated children). Call `unwatch_pull_request` before handoff, blocking, or asking questions.
- **Outside T3 Code:** handle current checks/comments first, then run `<skill-dir>/scripts/pr-wait <pr> [--repo owner/name] [--until ready|green|any-change]` by absolute path (`pr-wait` fetches PR state + `statusCheckRollup` in one GraphQL call; exit 0 = condition met/merged, 1 = action needed, 2 = bad input); in Claude Code run under `Monitor`, restarting after pushes, exit `1`, or expiry.

## GitHub Rate Limits

When GraphQL (`gh pr view/checks/create`) is exhausted, use REST (`gh api repos/<owner>/<repo>/pulls/<n>` and `.../commits/<sha>/check-runs`). On `"Stopped watching, could not read it"`, check `gh api rate_limit --jq .resources.graphql` and wait once for `reset`.

## Reviews and CI

- Act on current-head checks and unresolved threads (skip findings superseded by later pushes). Verify every finding against code; separate real breaks from CI flakes.
- Read `.macroscope/check-run-agents/*.md` if present before replying to Macroscope. CodeRabbit is advisory: fix real bugs, never wait for or gate merge on it.
- Dismiss false positives / low-value asks with written reason and resolve (`leaving-pr-comments`); list declined nits as follow-ups.
- Keep PR small ([change bar](../sol-loop/references/change-bar.md#scope-simplicity-tests)): prove each fix, keep tests only if they clear the repo bar, prefer deleting/narrowing.
- **Early draft overlap (`Review: unreviewed (in review)`):** keep one writer per branch — fold draft-CI failures into `sol-loop` R2 `--delta-from` instead of pushing concurrent edits while reviewers run.
- Batch wake fixes (CI, review, conflict edits) into one focused proof check, one `sol-loop` run (`--delta-from <covered-sha>` only while its `Review:` verifies via `spec_guard.py check` and it is an ancestor of `HEAD`; ask before 5th run), one `spec_guard.py prepare` call, and one push.
- Stop pushing, unwatch, and ask on `Stuck`, `UNREVIEWED` (draft-only), 2 consecutive failed fix pushes for same failure, or meaningful scope growth.

## Stateless Spec Guard & Sync

- Read `specs/COURSE.md` Protected Boundaries and accepted decisions (and bound spec) before fixing. Decline requirement drift citing them; ask on real spec flaws.
- **Pre-push gate:** resolve `<skills-dir>` from this skill's directory and run from target checkout (`specs/(completed/)?*.plan.md` `- Evidence:`/`[x]` updates preserve `patch-id`). Run `python3 <skills-dir>/planf3/scripts/spec_guard.py prepare --base origin/<base> --head HEAD --reviewed-head <sha> [--spec <plan>] --body-in <in> --body-out <out> --review-line "<line>" [--draft] --json` (on clean rebases this verifies `patch-id` and restamps live `head` — update PR body before readiness; if `<reviewed-sha>` is unreachable, verify via `check --pr-body`; follow change bar's JSON `review_line` rule on authorized handoff-only hits). Use `--force-with-lease` only after rebase. On `patch-id` mismatch, run fresh `sol-loop` and re-prepare before pushing.
- **Spec sync:** convert legacy HTML specs first ([planf3](../planf3/SKILL.md#show--convert)). When a fix invalidates bound proof, run `plan.py reset <spec> <task> --stale`, re-verify, record via `plan.py set`, and run `plan.py validate <spec>`.

## Base Branch & Merging

Fetch `origin` and check if an overlapping PR obsoletes this one — if so, stop, unwatch, report both links, and ask before closing unless authorized. Rebase onto `origin/<base>` if `BEHIND`, `DIRTY`, or new base commits touch PR files (`watch_pull_request` alerts on conflicts, not `BEHIND`).

Watcher exit `0` is not the merge gate. Fetch `origin`, read live PR head SHA & live body, and run `python3 <skills-dir>/planf3/scripts/spec_guard.py check --base origin/<base> --head <live_head_sha> [--spec <plan>] --pr-body <live_body_file> --json` from target checkout:
1. **Mark early draft ready:** only once `spec_guard.py check` confirms covering `Review:` (no unauthorized edits) AND required CI is green on that live `head` (not `BEHIND`/`DIRTY`). Keep human approvals and thread resolution for the merge gate.
2. **Call ready-to-merge / merge:** also require required approvals, zero changes-requested reviews, zero unresolved threads, and no new base commits touching PR files since last green run. Merge only if explicitly requested, head-pinned (`expectedHeadSha` with `auto: false` or `--match-head-commit`). Never `--admin` or auto-merge while pending. Else unwatch and report ready.

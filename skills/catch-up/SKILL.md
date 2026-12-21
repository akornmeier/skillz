---
name: catch-up
description: 'Re-evaluates an old thread against the current base branch and live GitHub state: drops, closes, cleans up, and settles obsolete work, or rebases and gives a 15-second ELI5 summary of what remains. Use when the user says "catch up" or "catch me up", or asks to triage and resume a stale thread.'
---

# Catch Up

Bring the user back into flow on an old thread with minimal cognitive load, or clear it out if obsolete.

"Catch up" authorizes closing this thread's own PRs/issues (after confirming ownership), posting the teammate handoff comment, rebasing with `--force-with-lease`, stopping task-started resources, and settling on Drop. Never merge/close a teammate's PR or delete branches with unpushed commits not on the PR. Use `leaving-pr-comments` for every GitHub comment (including close reasons).

## 1. Check if the work is still needed

Fetch `origin` and check live GitHub and PR's base (`origin/<baseRefName>`, or default branch if no PR): already merged/closed? Problem still exists on base/default? Core teammate further along (merged or further-along open PR)? Still worth attention? Choose **DROP** only with clear evidence; else **CONTINUE**.

## 2A. DROP — close, notify, clean up, settle

1. **Close:** close still-open PR(s) owned by this thread and obsolete issues we opened, with a one-line attributed reason (`leaving-pr-comments`). Skip if merged/closed. When closing for a teammate's _open_ PR, leave the shared issue open for theirs.
2. **Notify:** if closed for a teammate's open PR (and no handoff comment exists), comment on theirs (`leaving-pr-comments`) linking ours and asking them to tell `<user>` (tag GitHub handle if known — never write "the user") if theirs won't merge.
3. **Clean up:** stop task-started resources (servers, watchers, tunnels, previews, temp DBs/branches) strictly by recorded handle (task ID, PID after checking command line, DB/branch name) — never by port, process name, or pattern. Leave shared data, unhandled items, unpushed local commits, and dirty worktree files untouched and note them. In T3 Code, call `unwatch_pull_request` if watching.
4. **Settle:** if every close/comment succeeded, call `t3_thread_organize` (`settle`) last in T3 Code (skip elsewhere), then post a brief receipt. On failure, report blocker and leave unsettled.

## 2B. CONTINUE — modernize and ELI5

1. **Modernize:**
   - Check base changes since divergence for conceptual conflicts (APIs, invariants, moved/deleted paths) — clean rebase != valid fit. Note if stacked base merged.
   - If the goal holds but implementation no longer fits, stop before pushing and note the smallest credible rewrite in the ELI5.
   - Compare remote PR head vs local `HEAD` before rebasing so newer remote commits are never overwritten.
   - Rebase onto freshly fetched base (use a disposable worktree if active worktree has uncommitted user edits, then remove it), verify with `git range-diff`, and run focused checks.
   - Follow [change bar](../sol-loop/references/change-bar.md): disable auto-merge before pushing. Resolve `<skills-dir>` from this skill's directory and run from target checkout or disposable worktree (`specs/(completed/)?*.plan.md` `- Evidence:`/`[x]` updates preserve `patch-id`). On clean rebases, preserve `patch-id` via `python3 <skills-dir>/planf3/scripts/spec_guard.py prepare --base origin/<base> --head HEAD --reviewed-head <reviewed-sha> [--spec <plan>] --body-in <in> --body-out <out> --review-line "<existing>" --json` (restamping live `head` and updating PR body before readiness when `<reviewed-sha>` is reachable; else verify via `check --pr-body`, omitting `--pr-body` only on draft `unreviewed` pushes). On `patch-id` mismatch (including conflict edits) or missing ready coverage, stop and note it in ELI5, or run fresh `sol-loop` (`footprint.py --review-bundle`/`--delta-from`) + `prepare --reviewed-head <sha>`. Push clean with `--force-with-lease=<branch>:<pre-rebase-sha>` (on lease failure, fetch and reassess).
   - Without a PR, rebase a clean local branch onto latest base; leave dirty edits untouched.
2. **ELI5:** in T3 Code, call `unwatch_pull_request` if watching unless asked to keep babysitting. Leave unsettled and summarize in 15-second plain English (no commit logs/diff play-by-play):
   - **What this is:** one sentence on problem and why it still matters.
   - **Where it's at:** PR/issue link, built state, rebase/rework status, live CI/review state.
   - **What's left:** 1–3 bullets on real blockers/remaining work.
   - **Next step:** one concrete action or single decision, recommendation first.

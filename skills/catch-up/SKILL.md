---
name: catch-up
description: 'Re-evaluates an old thread against the current base branch and live GitHub state: drops, closes, cleans up, and settles obsolete work, or rebases and gives a 15-second ELI5 summary of what remains. Use when the user says "catch up" or "catch me up", or asks to triage and resume a stale thread.'
---

# Catch Up

Get the user back into flow on an old thread with minimal cognitive load, or
clear it out if the work is no longer needed.

A "catch up" request authorizes closing this thread's own PRs/issues (after
confirming ownership), posting the teammate handoff comment, rebasing with
`--force-with-lease`, cleaning up task-started resources, and settling on Drop.
Never merge or close a teammate's PR, and never delete branches with unpushed
commits not on the PR. Use `leaving-pr-comments` for every GitHub comment,
including close reasons.

## 1. Check if the work is still needed

Fetch latest `origin` and verify against live GitHub and the PR's actual base
branch (`origin/<baseRefName>`, or the default branch if no PR exists):

- Was our PR already merged or closed?
- Does the problem still exist on the current base/default branch (not fixed,
  removed, or obsoleted by newer architecture)?
- Is a core teammate already further along (merged fix or further-along open
  PR)?
- Is it still significant enough to deserve the user's attention?

Choose **DROP** only when the evidence is clear. Choose **CONTINUE** when the
work is still needed or when dropping is a borderline call.

## 2A. DROP — close, notify, clean up, settle

1. **Close:** Close any still-open PR(s) owned by this thread and obsolete
   issues we opened, with a one-line attributed reason (`leaving-pr-comments`).
   Skip closing if already merged or closed. If closing in favor of a
   teammate's _open_ PR, leave the shared bug/feature issue open for their PR
   to close.
2. **Notify:** If closed in favor of a teammate's open PR (and no handoff
   comment is already posted), comment on their PR (`leaving-pr-comments`)
   saying ours (link it) was closed in favor of theirs and asking them to let
   `<user>` know (tag their GitHub handle if known — never write "the user") if
   theirs won't merge.
3. **Clean up:** Stop task-started processes and resources (dev servers,
   watchers, tunnels, preview processes, temp databases/branches) strictly by
   recorded handle (task ID, PID after checking its command line, DB/branch
   name) — never by port, process name, or pattern. Leave shared data,
   unhandled items, unpushed local commits, and user-owned dirty worktree files
   untouched and note them. In T3 Code, call `unwatch_pull_request` if watching.
4. **Settle:** If every close and comment succeeded, call `t3_thread_organize`
   with `settle` as your last tool call when in T3 Code (outside T3 Code, skip
   it), then post a brief receipt. On any failure, report the blocker and leave
   the thread unsettled.

## 2B. CONTINUE — modernize and ELI5

1. **Modernize:**
   - Check base-branch changes since divergence for conceptual conflicts
     (changed APIs, invariants, or deleted/moved paths) — a clean rebase does
     not prove the implementation still fits. Note if a stacked base branch was
     already merged.
   - If the goal still holds but the implementation no longer fits, stop before
     pushing and note the smallest credible rewrite in the ELI5.
   - Compare remote PR head against local `HEAD` before rebasing so newer
     remote commits are never overwritten.
   - Rebase onto the freshly fetched base (use a disposable worktree if the
     active one has uncommitted user edits, and remove that worktree when
     done), verify intent with `git range-diff`, and run focused checks for the
     touched area.
   - Follow the [change bar](../sol-loop/references/change-bar.md): disable
     auto-merge before pushing if set. Before **every** push, run
     `python3 <skills-dir>/planf3/scripts/spec_guard.py check --base origin/<base> --head HEAD [--spec <plan>] --pr-body <file> --json`
     from the target checkout or disposable worktree (resolve `<skills-dir>`
     from this skill's directory; omit `--pr-body` only for draft `unreviewed`
     pushes so protected/course/criteria checks still run). Preserve the
     reviewed `Review:` receipt unchanged on clean rebases; on **any**
     `patch-id` mismatch (including conflict edits) or missing coverage on a
     ready PR, run fresh `sol-loop`, update `Review:` from the newly reviewed
     commit, and re-run `spec_guard.py check` — or stop before pushing and note
     it in the ELI5. Once clean, push with
     `--force-with-lease=<branch>:<pre-rebase-sha>` (if the lease fails, fetch
     and reassess rather than retrying blindly).
   - With no PR yet, rebase a clean local branch onto latest base and leave
     dirty edits untouched.
2. **ELI5:** In T3 Code, call `unwatch_pull_request` if watching unless asked
   to keep babysitting. Leave the thread unsettled and summarize in plain
   English so the user can scan it in 15 seconds (no commit logs or diff
   play-by-play):
   - **What this is:** one sentence on the problem and why it still matters.
   - **Where it's at:** PR/issue link, what's built, rebase/rework status, and
     live CI/review state.
   - **What's left:** 1–3 bullets on actual blockers or remaining work.
   - **Next step:** one concrete action or single decision, recommendation
     first.

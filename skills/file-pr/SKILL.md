---
name: file-pr
description: File a concise pull request. Use when the user asks to file, open, or create a PR.
---

# File PR

Check whether a PR for this branch already exists first; if so, report its URL
and update title/body only if asked — never open a second PR. Review the local
diff against the base branch (`origin/main`), commit only intended changes,
verify coverage, then push before creating the PR.

## Review & Guard Gate

Ensure a covering `Review:` line matches `HEAD` ([change bar](../sol-loop/references/change-bar.md#review-line)).
If none does, run `sol-loop` (plain-doc diffs return `Review: none patch-id=<id> (non-behavior change).`);
commit the reviewed tree with no extra edits and compute `patch-id` via
`python3 ../planf3/scripts/spec_guard.py patch-id --base origin/<base> --head HEAD`.
Before pushing, run `python3 ../planf3/scripts/spec_guard.py check --base origin/<base> --head HEAD [--spec <plan>] --pr-body <file>`
for ready PRs, or omit `--pr-body` for draft `Review: unreviewed (...)` PRs
(`hillclimb` uses `council pending`, Spike uses `spike`) so protected/course/criteria
checks still run. Publish-only accepts a covering line (ready PR) or
`Review: unreviewed (...)` (draft PR), else returns to caller. Stuck: ask before
pushing. Unreviewed: open a draft and tell the user.

## Title & Description

Follow repo title conventions; keep titles concise and outcome-focused:
- ❌ `perf(server): negotiate permessage-deflate on the websocket`
- ✅ `perf(server): cut websocket frame size by 70%+ with gzipping`

Order the body:
1. **Problem-first opening** (from the user's prompt) + brief solution — no
   implementation inventory of deleted/renamed symbols.
2. **Optional `<details>`** from `../sol-loop/scripts/footprint.py --base <base> --markdown`
   (pass `--plan`/`--phase` when linked) **only when non-empty**; omit on clean PRs.
3. **`Footprint:`** one-line summary.
4. **`Review:`** canonical line (`patch-id=<id> head=<sha> ...`, `none`, or `unreviewed`).
5. **Attribution:** `Created with <model> in <harness>.` (include subagent
   writers; never guess an unavailable model).

## Submit

Check title, body, quotes, and attachments for secrets or private details. Open
a real PR unless the Review line is `unreviewed`. On GraphQL rate-limit errors,
fall back to REST:
`gh api repos/<owner>/<repo>/pulls -f title=... -f head=... -f base=... -F body=@<file>`
(add `-F draft=true` for drafts). Continue with `babysit-pr` if asked. Post
follow-up comments only when requested, via `leaving-pr-comments`.

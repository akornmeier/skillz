---
name: file-pr
description: File a concise pull request. Use when the user asks to file, open, or create a PR.
---

# File PR

Check for an existing PR on this branch first; if one exists, report its URL and update title/body only if asked — never open a duplicate. Review the local diff against base (`origin/main`), commit only intended changes, verify coverage, then push before creating the PR.

## Review & Guard Gate

Ensure a covering `Review:` line matches `HEAD` ([change bar](../sol-loop/references/change-bar.md#review-line)). If not, run `sol-loop` (plain-doc diffs return `Review: none patch-id=<id> (non-behavior change).`) and commit the reviewed tree (`<reviewed-sha>`). Pre-push, stamp and verify in one shot:
`python3 ../planf3/scripts/spec_guard.py prepare --base origin/<base> --head HEAD [--reviewed-head <sha>] [--spec <plan>] --body-in <in> --body-out <out> --review-line "<line>" [--draft] --json`
Pass `--reviewed-head` for `approved`/`waived`, or `--draft` for `Review: unreviewed (...)` drafts (`in review` per change bar, `council pending`, `spike`). Publish-only accepts a covering line or `unreviewed (...)` (draft), else returns to caller. Never mark a draft ready until both review and required CI pass on the receipt's exact `head`. Stuck: ask before pushing. Unreviewed: open a draft and tell the user.

## Title & Description

Follow repo title conventions; keep titles concise and outcome-focused:
- ❌ `perf(server): negotiate permessage-deflate on the websocket`
- ✅ `perf(server): cut websocket frame size by 70%+ with gzipping`

Order the body:
1. **Problem-first opening** (from user's prompt) + brief solution — no symbol-inventory list.
2. **Optional `<details>`** from `../sol-loop/scripts/footprint.py --base <base> --markdown` (`--plan`/`--phase` when linked) **only when non-empty**.
3. **`Footprint:`** one-line summary.
4. **`Review:`** canonical line (`patch-id=<id> head=<sha> ...`, `none`, or `unreviewed`).
5. **Attribution:** `Created with <model> in <harness>.` (include subagent writers; never guess).

## Submit

Scrub title, body, quotes, and attachments for secrets or private details. Open a real PR unless `unreviewed` (or early draft CI+review overlap). On GraphQL rate limits, fall back to REST:
`gh api repos/<owner>/<repo>/pulls -f title=... -f head=... -f base=... -F body=@<file>`
(`-F draft=true` for drafts). Continue with `babysit-pr` if asked. Post follow-up comments only when requested, via `leaving-pr-comments`.

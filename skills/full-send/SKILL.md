---
name: full-send
description: "Takes a change unattended from its current state to a merged PR: prove it, file it, babysit review and CI, then merge. Use when the user says \"full send\"."
---

# Full Send

You own the work end-to-end unattended until merged or handed off. Do not assume
full autonomy unless the user explicitly requested "full send".

Permissions granted by "full send":
- Merge the PR once the merge gate and stateless spec guard pass.
- Rebase and `--force-with-lease` the PR's own branch.
- **Testing permission:** run any test method Proof needs (browser automation,
  simulators/devices, dev servers, screenshots, visual checks) without asking,
  overriding project ask-first/leave-to-user test rules while still following
  command/fixture rules. Does not authorize production changes, data deletion,
  bypassing system prompts, or exhausting paid/metered external quotas.

## Spike Mode

When the user asks for a throwaway **spike** or prototype, run fast without
planning or full review ceremony: open a draft PR (or leave unpushed) marked
`Review: unreviewed (spike)` and **never merge**. Promoting a spike requires the
normal proof, `sol-loop` review, and merge gate.

## Steps

1. **Finish the change.** Use a fresh thread per phase/PR and note the run start
   time (45-minute / 35-turn cap before Step 4). Create a branch if on the
   default branch. Read Protected Boundaries in `specs/COURSE.md` before editing
   and follow the [change bar](../sol-loop/references/change-bar.md#scope-simplicity-tests).
   On an existing PR, disable auto-merge and dequeue it before pushing.
2. **Prove it (cheap first).** Observe direct proof yourself: reproduce the
   failure and watch the fix pass (negative control), add a focused test if
   missing, and run focused checks per [check tiers](../sol-loop/references/change-bar.md#check-tiers).
   Hold costly soaks and paid suites until after review. Before any paid/metered
   run, check remaining quota; refuse and ask if remaining quota is below
   worst-case estimate, leaves `<20%` buffer, or is unverified for an unbudgeted
   run. For UI/runtime changes, run the app and inspect it directly.
3. **Get feedback (`sol-loop`).** Pass merge base, linked plan (`--plan` and
   `--phase`), and a 1-sentence non-goal. Follow risk-tiered review (1 routine
   reviewer; 2 with distinct assignments for high-risk). On `Stuck` or an
   unwaived `pause: true` tripwire (not listed under plan `Pre-authorized:`),
   ask the user with the stuck summary. On `UNREVIEWED`, file a draft in Step 4
   and ask before Step 5.
4. **Run costly proof once & file the PR.** Commit the exact reviewed tree and
   compute `patch-id` **before** any rebase via
   `python3 ../planf3/scripts/spec_guard.py patch-id --base origin/<base> --head HEAD`,
   recording the `Review:` line from that reviewed commit. If a costly soak or
   paid suite is required, run it **once** on the reviewed candidate. Rebase
   onto `origin/<base>` if needed, keeping the recorded `Review:` receipt
   unchanged (never recompute `patch-id` after rebase): run
   `python3 ../planf3/scripts/spec_guard.py check --base origin/<base> --head HEAD [--spec <plan>] --pr-body <file> --json`
   **pre-push** (for draft/unreviewed PRs, omit `--pr-body` per
   [change-bar.md](../sol-loop/references/change-bar.md#review-line) so other
   guardrails still run). On **any** `patch-id` mismatch after rebase, re-run
   `sol-loop` before pushing; on clean match (`rebased: true`), push and file
   via `file-pr` publish-only (Proof line, optional `<details>`, `Footprint:`,
   `Review:`). Hand off rather than auto-merging on protected/course/accepted-criteria
   hits unless explicitly pre-authorized by the user.
5. **Babysit (`babysit-pr`).** Stay active with one watcher (`watch_pull_request`
   in T3 Code, `pr-wait` elsewhere) so pending checks/reviews wake you. Fix real
   findings and CI failures with proof + `sol-loop` before each push. Stop on
   the two-attempt limit.
6. **Merge (or hand off).** Fetch `origin`, read the **live PR head SHA and
   live PR body** from GitHub, and re-run
   `spec_guard.py check --base origin/<base> --head <live_head_sha> [--spec <plan>] --pr-body <live_body_file> --json`
   **pre-merge**. **Force handoff (never auto-merge)** in Spike mode or on any
   [change-bar handoff trigger](../sol-loop/references/change-bar.md#scope-simplicity-tests)
   without explicit user authorization for this run. Otherwise confirm the Merge
   Gate and merge head-pinned to that exact verified `<live_head_sha>`
   (`expectedHeadSha` with `auto: false`, or `--match-head-commit`). Never use
   `--admin` or enable auto-merge while checks or reviews are pending.
7. **Report.** Summarize PR link, merge commit (or handoff state), proof,
   `Footprint:` (including advisory tripwires — never edit `specs/COURSE.md`
   solely to log a file-size warning), decisions made, and doc/plan updates.
   When completing a batch or all phases of a linked plan, end with updated
   **Suggested next steps** (in T3 Code, use
   [T3 Code Next-Step Buttons](../planf3/SKILL.md#t3-code-next-step-buttons)
   for one-click next-batch launch or completed-plan archive).

## Merge Gate

All must hold on the latest commit: proof covers every diff change; `Review:`
`patch-id` matches `HEAD` (verified by `spec_guard.py check`); required checks
are green; review findings are fixed or dismissed with reason; required
approvals are met with no changes-requested review; branch is up to date and
mergeable.

## Asking the User

Use the harness question tool (`AskUserQuestion`, `request_user_input`, etc.) so
the thread visibly waits — in T3 Code call `unwatch_pull_request` first. Include
PR link, blocker, and options with recommendation first. Ask only when blocked:
- Cannot prove the change, merge gate cannot pass, goal is materially ambiguous,
  or another PR makes this obsolete.
- Out-of-grant action (production change, data deletion, outside-repo edit,
  closing a PR, force-pushing another branch).
- Protected paths, governed `COURSE.md`/ADR edits, accepted `ac-*` changes,
  high-risk/`>800`-LOC handoff, or unwaived `pause: true` tripwire.
- Blocked-dependency workaround pivot (escalate or mark `[f]` rather than
  silently pivoting).
- **45 minutes** or **35 turns** elapsed before Step 4, external quota `<20%`,
  or the [two-attempt stop](../sol-loop/references/change-bar.md#scope-simplicity-tests).

If no question tool exists or returns no answer, leave the PR open and unmerged
and open your final message with the question.

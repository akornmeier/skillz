---
name: planf3
description: Creates, updates, and builds Markdown implementation plans at specs/<name>.plan.md, with plan.py for validation, task bookkeeping, and a rendered review view. Use when planning work, revising a saved plan, implementing an existing plan, converting a project's legacy HTML plans, or viewing a plan as HTML.
compatibility: Requires Python 3.9+ (standard library only). Legacy HTML plans in specs/ are converted with plan.py convert before any edit.
metadata:
  category: implementation-planning
---

# Plan F3

**Risk-tiered planning:** small single-area fixes (`<= 3` files, 0 new deps, 1 phase) need only a clear PR description — skip creating a plan file unless asked. Use `specs/<kebab-name>.plan.md` (`<= 200` lines, format in [templates/plan.md](templates/plan.md)) for multi-phase, cross-area, or high-risk work:

- Header: `# Plan: <title>`, `Created`, `Milestone`, `Refs`, `Status` (`active`, `retired: <reason>`, or `superseded by <ref>`), `Pre-authorized` (pre-approved deps/lockfiles/install-policy, or `none`), `Complexity budget`, `Simpler shape rejected`, `Deletes`.
- `## Goal`, `## Acceptance criteria` (`- [ac-key] outcome`), `Non-goals:`, `Constraints:` (including rollback strategy), `Open decisions:`.
- `## Phase N: name` -> `### [ ] task-key: title` (`[ ]`, `[x]`, `[f]`) with `Serves`, optional `Depends` (`none` or earlier task IDs in document order; unannotated tasks depend on the preceding task; `PF3_DEPENDS_INVALID` rejects unknown/self/forward refs), `Files` (`(new)` for new paths), `Check (<tag>)`, `Expect`, `Evidence`, and `Blocked` on `[f]`.
- `## Validation`, `## Notes` (Mermaid allowed), and append-only `## Amendments` (`- YYYY-MM-DD: what changed and why`).

Check tags: `agent` (default) blocks its task; `ci` blocks completion; `owner` and `post-merge` are handoff items. Record concise **one-line** evidence in the same PR (never open `docs(plan)` PRs or commit raw logs/evidence blobs).

## plan.py

Run `python3 <skill-directory>/scripts/plan.py <command> <plan>`. Exit `0` ok, `1` failed/refused, `2` bad input. `plan.py` owns the pure-filesystem (zero-git) `evaluate_plan` state (`pending | passed | failed | blocked | waived | stale`) shared by `status`, `check_drift.py`, and `finish-line`.

| Command | Does |
| --- | --- |
| `validate [--repo-root .]` | Validates structure, `Depends:`, coverage, evidence (rejects `FAIL`/non-zero exits), `>200`-line warning, criteria vs git HEAD |
| `next` | Prints goal, non-goals, constraints, and the first open task with its criteria |
| `ready [--all-phases] [--json]` | Prints unblocked open tasks and detects `Files:` exact, prefix, and glob conflicts (`parallel_safe`) |
| `set <plan> <task> x --evidence "<one-line>"` | Records observed evidence (`--check N` to target; task `validation` for plan checks) |
| `set <plan> <task> f --reason "<why>"` | Marks a task blocked |
| `reset <plan> <task> [--stale]` | Reopens a task (`--stale` preserves old evidence as `Stale:`) |
| `status [--built\|--complete\|--json]` | Unified progress/handoff (`--built`: all `[x]` with agent evidence; `--complete`: plus `ci` checks) |
| `archive <plan>` | Moves a completed plan to `specs/completed/<name>.plan.md` and updates `specs/COURSE.md` Milestone `Spec` |
| `render [--target file\|t3\|artifact] [--out <file>]` / `view` | Generates or opens the HTML review view |
| `convert <legacy>.html...` | Converts legacy HTML plans to `.plan.md` and deletes converted HTML |
| `start`, `finish` | Marks a build (Claude Code Stop hook fast-paths non-`planf3` sessions and keeps open builds running) |

Never hand-edit markers or Evidence; validate after edits. A valid plan is well formed, not proof that criteria pass.

## Contracts

- **Smallest complete change:** follow [change-bar.md](../sol-loop/references/change-bar.md#scope-simplicity-tests); list unrequested work under Non-goals and scope choices under Open decisions.
- **Accepted criteria are human-owned:** modifying/removing an `ac-*` criterion requires explicit approval plus a dated Amendment naming the ID and why. Never rewrite or delete earlier Amendments.
- **Project course:** when `specs/COURSE.md` exists, follow [project-course](../project-course/SKILL.md) for accepted authority, `> PROPOSED` blocks, and milestone bookkeeping.

## Show & Convert

- **Show a plan:** in T3 Code run `render --target t3 --out <file>` then `html_preview` + `html_render`; with an artifact tool use `--target artifact`; elsewhere use `view`.
- **Convert legacy plans:** run `plan.py convert specs/*.html` before editing legacy HTML plans, update old `.html` references (`COURSE.md` Spec cells, plan `Refs`/`Status`, docs), and report any kept file with its reason.

## T3 Code Next-Step Buttons

Phase-boundary checkpoints with Next-Step Buttons are the default (stack or fan out multiple phases only when the user explicitly opts in to full-plan pipelining). In T3 Code, after finishing a build-ready plan, a plan batch, or a completed plan (`plan.py status <plan> --complete` exit `0`), deliver the full summary/report via `send_to_user` (never repeating it after) and call `unwatch_pull_request` if watching, then present clickable choices via the harness question tool (`ask_question`, `AskUserQuestion`, `request_user_input`, or `request_user_input_async`) and execute **only** the option selected. Outside T3 Code (or if unanswered), print plain-text **Suggested next steps** with the next concrete fresh-thread `/planf3 build <plan> ...` command, or `plan.py archive <plan>` + a `project-course` drift audit once all phases are done.

- **Next batch available:** confirm the worktree base contains the plan and prerequisite commits before offering a fresh worktree (`origin/<default>` with `startFromOrigin: true` for merged/independent work, or the local branch with `startFromOrigin: false` for committed unmerged/dependent work such as `half-send`; if uncommitted, recommend running here or committing first). Offer **(1) Launch `<next batch>` in a fresh worktree thread (Recommended when base has plan + prerequisites)** (call `t3_thread_launch` with that `workspaceStrategy` and exact `/planf3 build <plan> ...` prompt, then report its `link` verbatim), **(2) Run `<next batch>` in this thread**, and **(3) Stop here**.
- **All phases complete (`--complete`):** offer **(1) Archive plan to `specs/completed/` and run drift audit (Recommended)** (`plan.py archive <plan>` + read-only `project-course` drift audit), **(2) Archive plan only**, and **(3) Leave unarchived**. Never auto-merge an archive commit under `half-send`.

## Workflows & Resources

| Workflow | Use when | File |
| --- | --- | --- |
| Create Plan | Planning new structural/multi-phase work | [workflows/create-plan.md](workflows/create-plan.md) |
| Update Plan | Revising or retiring an existing plan | [workflows/update-plan.md](workflows/update-plan.md) |
| Build Plan | Implementing an existing plan | [workflows/build-plan.md](workflows/build-plan.md) |
| View Plan | Viewing a plan as HTML (`/planf3 view <plan>`) | [Show & Convert](#show--convert) |

- `templates/plan.md`: starter format (read when creating a plan). `templates/view.html`: render template (do not read).
- `scripts/spec_guard.py`: stateless PR guard (`check`, `patch-id`, `prepare`, using `git patch-id --verbatim` with pre-diff plan `Evidence:`/`[x]` canonicalization) called by `file-pr`, `full-send`, `half-send`, `babysit-pr`, and `catch-up`.
- `scripts/legacy_html.py`, `scripts/course_parser.py`: internal parsers (do not read for instructions).

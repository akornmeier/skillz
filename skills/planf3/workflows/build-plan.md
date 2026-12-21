# Build Plan

1. **Resolve & convert.** Infer plan only when unambiguous; else ask. Convert legacy HTML plans first ([Show & Convert](../SKILL.md#show--convert)).
2. **Start.** Run `plan.py validate <plan> --repo-root .` (stop on errors or blocking open decisions), then `plan.py start <plan>`. Note Protected Boundaries in `specs/COURSE.md` or `AGENTS.md` touched by tasks.
3. **Read header once:** title through Acceptance criteria plus Notes.
4. **Loop until requested phase/batch (or all tasks) are done.** Prefer a fresh thread per phase/PR by default:
   1. Run `plan.py ready <plan> --json` to select eligible unblocked task IDs (skipping tasks with `[f]` or open prerequisites), then read those task sections and served criteria from the plan (`plan.py next <plan>` works when the first open task is ready).
   2. **Parallel task fan-out:** when `ready` reports `parallel_safe: true` (`>1` unblocked tasks with zero `Files:` conflicts; parallel tasks must declare concrete paths or directory prefixes like `dir/`, not `*` globs, which `compute_plan_drift` skips), fan out in isolated worktrees with one integrator recording results. **Before integrating each parallel worktree**, run `footprint.py --base <base> --plan <plan> --phase <N> --json` (`compute_plan_drift`) against it and reject integration if `plan_drift.unplanned_files` is non-empty or any edited file falls outside that task's `Files:` (unless amended).
   3. Implement per **Implementing a task** below; run agent checks and verify against `Expect`.
   4. Record **one-line** evidence in the same PR: `plan.py set <plan> <task> x --evidence "<cmd, exit, observed>"` (never `docs(plan)` PRs or raw log blobs). On blocker, `set <plan> <task> f --reason "<why>"` and skip dependents.
   5. In T3 Code, render the plan once a phase reaches `N of N done` ([Show & Convert](../SKILL.md#show--convert)), reusing one file. Apply the [two-attempt stop](../../sol-loop/references/change-bar.md#scope-simplicity-tests) on recurring failures.
   6. **Opt-in full-plan phase stacking/fan-out:** stop at phase boundaries with Next-Step Buttons / Suggested next steps by default. Only when the user explicitly opts in ("run all phases" / "stack phases"), stack dependent phase branches or fan out independent phases whose `plan.py ready <plan> --all-phases --json` frontier is file-disjoint.
5. **Record deviations.** Append `- YYYY-MM-DD: <id>: what changed and why` under Amendments, preserve `ac-*` IDs/coverage, and run `plan.py reset <plan> <task> --stale` when prior proof is invalidated. Never weaken a criterion without explicit approval.
6. **Validate the whole.** Run `## Validation` agent checks and record via `plan.py set <plan> validation x --evidence "..."` (`--check N`). Re-check Acceptance criteria against diff.
7. **Finish.** Confirm `plan.py status <plan> --built` exits `0` (full-plan builds) and run `plan.py finish <plan>`.
8. **Course, archive & Suggested next steps.** Once every plan linked to a `specs/COURSE.md` milestone passes `plan.py status <plan> --complete`, mark the milestone `Done` (bookkeeping). Offer archiving completed plans (`--complete`) to `specs/completed/` via `plan.py archive <plan>` + read-only `project-course` drift audit, executing only the chosen action. Report phases, commands/results, `[f]` tasks, amendments, handoff items, and end with updated **Suggested next steps** (in T3 Code, [T3 Code Next-Step Buttons](../SKILL.md#t3-code-next-step-buttons) by default).

## Implementing a task

Follow [change-bar.md](../../sol-loop/references/change-bar.md#scope-simplicity-tests). Editing outside planned `Files:` or skipping a planned action requires an Amendment.

**Sprawl circuit breaker.** Enforced even on legacy plans without `Complexity budget` via tasks' declared `Files:`. On a change-bar pause-class tripwire (unplanned behavior module, unapproved runtime/dev dep, `>25`-pkg lockfile delta, install-policy outside `Pre-authorized:`), unplanned Area crossing, or blocked-dependency workaround pivot, stop instead of silently amending: test a simpler shape and escalate (or mark `[f]` unattended).

**Deliberate blockers stop the task.** Protected paths, withheld credentials, or conflicts with accepted decisions/rules stop the task (`[f]` with reason); never route around them.

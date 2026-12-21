# Build Plan

1. **Resolve & convert.** Infer the plan only when unambiguous; otherwise ask. Convert legacy HTML plans first ([Show & Convert](../SKILL.md#show--convert)).
2. **Start.** Run `plan.py validate <plan> --repo-root .` (stop on errors or blocking open decisions), then `plan.py start <plan>`. Note Protected Boundaries in `specs/COURSE.md` or `AGENTS.md` touched by the tasks.
3. **Read the header once:** title through Acceptance criteria plus Notes (`next` / `ready` supply task details).
4. **Loop until the requested phase/batch (or all tasks) are done.** Prefer a fresh thread per phase/PR by default:
   1. Run `plan.py ready <plan> --json` (or `plan.py next <plan>` for single-task sequential work) to find unblocked open tasks.
   2. **Parallel task fan-out:** when `ready` reports `parallel_safe: true` (`>1` unblocked tasks with zero `Files:` exact, prefix, or glob conflicts), you may run them in parallel in isolated worktrees with one integrator recording plan results. **Before integrating each parallel worktree**, run `footprint.py --base <base> --plan <plan> --phase <N> --json` (`compute_plan_drift`) against that worktree and fail/reject integration if `plan_drift.unplanned_files` is non-empty or any edited file falls outside that task's declared `Files:` (unless explicitly amended).
   3. Implement per **Implementing a task** below.
   4. Run each agent check and verify observed results against `Expect`.
   5. Record concise **one-line** evidence in the same PR: `plan.py set <plan> <task> x --evidence "<cmd, exit, observed>"` (never open `docs(plan)` PRs or commit raw logs/evidence blobs). On blocker, run `set <plan> <task> f --reason "<why>"` and skip dependent tasks.
   6. In T3 Code, show the rendered plan once a phase reaches `N of N done` ([Show & Convert](../SKILL.md#show--convert)), reusing one output file.
   7. Apply the [two-attempt stop](../../sol-loop/references/change-bar.md#scope-simplicity-tests) on recurring failures.
   8. **Opt-in full-plan phase stacking/fan-out:** stop at phase boundaries with Next-Step Buttons / Suggested next steps by default. Only when the user explicitly opts in (e.g. "run all phases" / "stack phases"), stack dependent phase branches or fan out independent phases whose `plan.py ready <plan> --all-phases --json` frontier is file-disjoint.
5. **Record deviations.** Append `- YYYY-MM-DD: <id>: what changed and why` under Amendments, preserve `ac-*` IDs and coverage, and run `plan.py reset <plan> <task> --stale` when a change invalidates prior proof. Never weaken a criterion without explicit approval.
6. **Validate the whole.** Run `## Validation` agent checks and record one-line evidence via `plan.py set <plan> validation x --evidence "..."` (`--check N` to update). Re-check Acceptance criteria against the diff.
7. **Finish.** Confirm `plan.py status <plan> --built` exits `0` (for full-plan builds) and run `plan.py finish <plan>`.
8. **Course, archive & Suggested next steps.** Once every plan linked to a `specs/COURSE.md` milestone passes `plan.py status <plan> --complete`, mark the milestone `Done` (bookkeeping). Offer archiving slim completed plans (`--complete`) to `specs/completed/` via `plan.py archive <plan>` and a read-only `project-course` drift audit during closeout, executing only the chosen action. Report phases, commands/results, `[f]` tasks, amendments, handoff items, and **always end each completed batch/phase report with updated Suggested next steps** (in T3 Code, [T3 Code Next-Step Buttons](../SKILL.md#t3-code-next-step-buttons) by default).

## Implementing a task

Follow [change-bar.md](../../sol-loop/references/change-bar.md#scope-simplicity-tests). Editing outside planned `Files:` or skipping a planned action requires an Amendment.

**Sprawl circuit breaker.** Enforced even on legacy plans without a `Complexity budget` header via tasks' declared `Files:`. If a task triggers a change-bar pause-class tripwire (unplanned new behavior module, unapproved runtime/dev dep, `>25`-pkg lockfile delta, or install-policy file not under `Pre-authorized:`), crosses into an unplanned Area, or wants to pivot into a workaround for a blocked dependency, stop instead of silently amending: test a simpler shape, and escalate to the user (or mark `[f]` in unattended runs) before proceeding.

**Deliberate blockers stop the task.** Protected paths, withheld credentials, or conflicts with accepted decisions/rules stop the task (`[f]` with reason); never route around them.

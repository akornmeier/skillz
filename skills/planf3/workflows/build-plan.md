# Build Plan

1. **Resolve & convert.** Infer the plan only when unambiguous; otherwise ask. Convert legacy HTML plans first ([Show & Convert](../SKILL.md#show--convert)).
2. **Start.** Run `plan.py validate <plan> --repo-root .` (stop on errors or blocking open decisions), then `plan.py start <plan>`. Note Protected Boundaries in `specs/COURSE.md` or `AGENTS.md` touched by the tasks.
3. **Read the header once:** title through Acceptance criteria plus Notes (`next` supplies each task).
4. **Loop until the requested phase/batch (or all tasks) are done.** Prefer a fresh thread per phase/PR rather than chaining milestones in one thread:
   1. Run `plan.py next <plan>` for the next task and its criteria.
   2. Implement per **Implementing a task** below.
   3. Run each agent check and verify observed results against `Expect`.
   4. Record concise **one-line** evidence in the same PR: `plan.py set <plan> <task> x --evidence "<cmd, exit, observed>"` (never open `docs(plan)` PRs or commit raw logs/evidence blobs). On blocker, run `set <plan> <task> f --reason "<why>"` and skip dependent tasks.
   5. In T3 Code, show the rendered plan once a phase reaches `N of N done` ([Show & Convert](../SKILL.md#show--convert)), reusing one output file.
   6. Apply the [two-attempt stop](../../sol-loop/references/change-bar.md#scope-simplicity-tests) on recurring failures.
5. **Record deviations.** Append `- YYYY-MM-DD: <id>: what changed and why` under Amendments, preserve `ac-*` IDs and coverage, and run `plan.py reset <plan> <task> --stale` when a change invalidates prior proof. Never weaken a criterion without explicit approval.
6. **Validate the whole.** Run `## Validation` agent checks and record one-line evidence via `plan.py set <plan> validation x --evidence "..."` (`--check N` to update). Re-check Acceptance criteria against the diff.
7. **Finish.** Confirm `plan.py status <plan> --built` exits `0` (for full-plan builds) and run `plan.py finish <plan>`.
8. **Course, archive & Suggested next steps.** Once every plan linked to a `specs/COURSE.md` milestone passes `plan.py status <plan> --complete`, mark the milestone `Done` (bookkeeping). Offer archiving slim completed plans (`--complete`) to `specs/completed/` via `plan.py archive <plan>` and a read-only `project-course` drift audit during closeout, executing only the chosen action. Report phases, commands/results, `[f]` tasks, amendments, handoff items, and **always end each completed batch/phase report with updated Suggested next steps** (or in T3 Code, present the next-batch launch or completed-plan archive buttons via [T3 Code Next-Step Buttons](../SKILL.md#t3-code-next-step-buttons)).

## Implementing a task

Follow [change-bar.md](../../sol-loop/references/change-bar.md#scope-simplicity-tests). Editing outside planned `Files:` or skipping a planned action requires an Amendment.

**Sprawl circuit breaker.** Enforced even on legacy plans without a `Complexity budget` header via tasks' declared `Files:`. If a task triggers a change-bar pause-class tripwire (unplanned new behavior module, unapproved runtime/dev dep, `>25`-pkg lockfile delta, or install-policy file not under `Pre-authorized:`), crosses into an unplanned Area, or wants to pivot into a workaround for a blocked dependency, stop instead of silently amending: test a simpler shape, and escalate to the user (or mark `[f]` in unattended runs) before proceeding.

**Deliberate blockers stop the task.** Protected paths, withheld credentials, or conflicts with accepted decisions/rules stop the task (`[f]` with reason); never route around them. Use parallel lanes only for independent tasks with separate files/workspaces, with one integrator recording plan results.

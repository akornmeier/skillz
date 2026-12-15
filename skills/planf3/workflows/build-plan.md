# Build Plan

1. **Resolve the plan.** Infer it only when unambiguous; otherwise ask. If it is a legacy HTML plan, convert it first as [Convert legacy plans](../SKILL.md#convert-legacy-plans) says, and build the `.plan.md` it writes.
2. **Start.** Run `plan.py validate <plan> --repo-root .` and stop on errors or open decisions that block the build. Then run `plan.py start <plan>`. Note protected boundaries in `specs/COURSE.md` or `AGENTS.md` that the tasks touch.
3. **Read the header once:** the title through Acceptance criteria, plus Notes. Skip the phases; `next` gives each task with its criteria.
4. **Loop until no task is open.** Build every open task in every phase unless the request sets a limit, and keep going across phases without waiting for the user.
   1. Run `plan.py next <plan>` for the next task and the criteria it serves.
   2. Implement it as **Implementing a task** says.
   3. Run each of its agent checks, and compare what you observe with Expect.
   4. Record the result: `plan.py set <plan> <task> x --evidence "<command, exit status, what you observed>"`, one `--evidence` per agent check in order. When a check fails, fix and rerun. When the task cannot be done, run `set <plan> <task> f --reason "<why>"` and start no task that depends on it.
   5. **In T3 Code, show each completed phase.** When `next` names a later phase or prints `No open tasks.`, run `plan.py status <plan>`. If the phase you last worked on reads `N of N done` (every task `[x]`), show the updated plan as [Show a plan for review](../SKILL.md#show-a-plan-for-review) says, reusing one output file for the build.
   6. Follow the change bar's [two-attempt stop](../../sol-loop/references/change-bar.md#scope-simplicity-tests) for a failure that keeps coming back.
5. **Record deviations.** When the plan must change, append `- YYYY-MM-DD: <task or ac id>: what changed and why` under Amendments, keep criterion IDs and coverage, and run `plan.py reset <plan> <task> --stale` for done tasks whose code, contract or check changed. Never weaken a criterion to fit the code; ask before changing required behavior.
6. **Validate the whole.** Run the Validation agent checks and record them with `plan.py set <plan> validation x --evidence "<observed>"`, one `--evidence` per agent check in order; to rerun a check that already has evidence, pass `--check N`. Then reread Acceptance criteria against the final diff and fix any gap.
7. **Finish.** `plan.py status <plan> --built` must exit 0; if it cannot, report what remains. Then run `plan.py finish <plan>`. Other harnesses have no Stop hook, so this step is what keeps a build from stopping early.
8. **Course and report.** When every plan linked to a `specs/COURSE.md` milestone is built, mark the milestone `Done` as project-course describes and recommend running a `project-course` drift audit on the completed milestone. Report each phase, the commands and results, `[f]` tasks with reasons, amendments, and the handoff list from `plan.py status`. A valid plan is not proof that its criteria pass.

## Implementing a task

The plan's tasks and criteria are the request. Skipping a planned action, adding unplanned behavior, or editing outside the task's files is a plan change: record it as step 5 says.

Write code by the change bar's [scope, simplicity and test rules](../../sol-loop/references/change-bar.md#scope-simplicity-tests). The task's checks are the floor; new non-trivial logic also gets a small test.

**Sprawl circuit breaker.** Enforce this even on legacy or converted plans that lack a `Complexity budget` header by deriving allowed files and Areas from the tasks' declared `Files:` lines. If implementing a task triggers a [change-bar.md](../../sol-loop/references/change-bar.md#scope-simplicity-tests) pause-class tripwire (unplanned new code files, unrequested runtime or dev dependencies, lockfile explosion, install-policy edit, new `<=1,000 -> >1,000` crossing or `>150` net growth on an oversized file), touches an Area outside the plan, or wants to pivot into a workaround for a blocked dependency, stop instead of silently logging an Amendment and pushing forward: test whether the underlying shape can be simplified, and run [Course Check (Layer 2)](../../full-send/SKILL.md#course-check-layer-2) or escalate to the user (marking `[f]` in unattended builds) before pursuing any blocked-dependency workaround or when any Layer-1 pause tripwire or protected boundary is hit. On multi-phase builds, prefer a fresh thread per phase/PR rather than chaining milestones in one long thread.

**Deliberate blockers stop the task.** A protected path, withheld access or credentials, or a conflict with an accepted decision or project rule is intentional. Mark the task `[f]` with the reason and report it; never route around it.

Use parallel lanes only for independent tasks with separate files and workspaces. One integrator records results in the plan.

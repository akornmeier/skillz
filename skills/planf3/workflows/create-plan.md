# Create Plan

1. **Inspect.** Find the outcome the user wants and how the repository already does similar work. When `specs/COURSE.md` exists, read its accepted text and treat accepted decisions, non-goals and protected boundaries as constraints. Read other plans in `specs/` in full only when the course or the request names them; otherwise read their title and criteria.
2. **Ask only material questions.** When an ambiguity or a conflict with the accepted course would change the plan, ask 1 to 4 targeted questions with the question tool. Without one, write them under Open decisions and say the plan is not build-ready.
3. **Write the plan.** Read [templates/plan.md](../templates/plan.md) and write `specs/<kebab-name>.plan.md` in its format.
   - Criteria are observable outcomes, with exact values where they matter.
   - Every task serves at least one criterion, lists its files (`(new)` for new paths), and has at least one check: a command or explicit procedure, an Expect with concrete cases and results, and `Evidence: Not run.`.
   - Tag each check by who runs it. A check the agent cannot run is `ci`, `owner` or `post-merge`, never an agent check it would skip.
   - Order tasks so producers come before consumers.
   - Fill the four Shape & Complexity Budget header bullets (`Course fit`, `Complexity budget`, `Simpler shape rejected`, `Deletes`) from the tasks and accepted `specs/COURSE.md`, counting `(new)` files, runtime deps, flags, and Areas touched, and naming the simplest rejected alternative and why it falls short.
   - When the plan serves a course milestone, set `Milestone:` and do the milestone bookkeeping that project-course describes.
4. **Validate.** Run `plan.py validate <plan> --repo-root .` and fix every error until it prints VALID.
5. **Review it once.** Check, and fix what fails:
   - Coverage: each criterion has a task whose check exercises that behavior, not only a passing suite.
   - Concrete checks: a command or procedure and the result it must show.
   - Task order and dependencies.
   - Who runs each check, and that every agent check can run here.
   - No paid, live or production run without a budget the user approved.
   - Purpose fit: confirm the work serves the accepted North Star or milestone without creeping into Non-Goals; put any purpose stretch under Open decisions.
   - Cut/reuse: check whether an existing module, stdlib/native feature, or simpler shape eliminates a task, new file, dependency, or flag.
   - **Independent Plan Challenge** (proportional): skip for small 1-phase plans with `0` new deps and `<= 3` files inside one Area. Run automatically when the plan has `>1` phase, adds a runtime dependency, creates a new module/directory or unmapped Area, or crosses `>1` `COURSE.md` Area. Send the validated draft plan and accepted `specs/COURSE.md` text (read-only, 1 round, `delegate_task` in T3 Code with `role: "review"`) to one independent non-writer provider asking: (1) any North Star or Non-Goal tension, (2) one structurally simpler alternative (fewer files/layers/concepts, reusing repo or stdlib), and (3) any shallow module, pass-through layer, speculative flag, or wrong-layer ownership. Fold accepted cuts into the plan before Step 6; place contested alternatives under Open decisions. If no independent provider is reachable, record `Plan challenge: skipped (no independent provider)` in Notes and continue.

   Validate again after fixes. Anything still unresolved goes under Open decisions.
6. **Show it.** Render the plan for review as the skill's "Show a plan for review" section says.
7. **Report.** Give the plan path, the validate result, what the review changed, open decisions, and whether the plan is build-ready. Planned checks are not results.

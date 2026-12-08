# Update Plan

1. **Identify the plan and the smallest change.** If it is a legacy HTML plan, convert it first as [Convert legacy plans](../SKILL.md#convert-legacy-plans) says, and edit the `.plan.md` it writes.
2. **Edit surgically.** Keep criterion and task IDs. Update coverage, files, checks and Expect together with the change.
   - **Reset what the change invalidates.** For each done task whose code, contract or check changed, run `plan.py reset <plan> <task> --stale`.
   - **Accepted criteria are human-owned.** Change or remove an `ac-*` criterion only with explicit approval, and name the ID and why in the amendment.
   - **Retire a plan** by setting `Status: retired: <reason>` or `Status: superseded by <ref>`.
   - **Course changes are proposals.** When the work shows `specs/COURSE.md` should change, follow project-course: append a `> PROPOSED` block instead of editing accepted text.
3. **Append an amendment.** Add `- YYYY-MM-DD: what changed and why` at the bottom of Amendments.
4. **Validate.** Run `plan.py validate <plan>`. It compares criteria and amendments with git HEAD; pass `--previous <copy>` when the plan is untracked. Fix every error and rerun.
5. **Show and report.** Re-render the view if one was shared. Report the change, the amendment, the validate result, and any task that is now open again.

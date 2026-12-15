# Update Plan

1. **Identify the plan.** Convert legacy HTML plans first ([Show & Convert](../SKILL.md#show--convert)) before editing.
2. **Edit surgically.** Preserve criterion and task IDs; keep coverage, files, checks, and `Expect` in sync.
   - **Reset invalidated proof:** run `plan.py reset <plan> <task> --stale` for done tasks whose code, contract, or check changed.
   - **Accepted criteria are human-owned:** edit or remove an `ac-*` criterion only with explicit approval, naming the ID and reason in Amendments.
   - **Retire or archive:** set `Status: retired: <reason>` / `superseded by <ref>` to retire, or run `plan.py archive <plan>` to move a completed plan to `specs/completed/`.
   - **Course updates:** append a `> PROPOSED` block in `specs/COURSE.md` rather than editing accepted text without approval.
3. **Append an amendment:** add `- YYYY-MM-DD: what changed and why` at the bottom of `## Amendments`.
4. **Validate & report:** run `plan.py validate <plan>` (`--previous <copy>` if untracked), fix errors, re-render if previously shared, and report the change, amendment, validate result, and any reopened tasks.

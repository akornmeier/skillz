---
name: finish-line
description: Checks whether a ticket is really finished, whether it is a planf3 spec in specs/, a GitHub issue, or a task defined earlier in the conversation. It verifies every requirement against the code with evidence, finishes small and fully specified gaps, and closes the ticket once nothing is left. GitHub issues close only after the user approves. Use when the user asks whether a ticket, issue, spec, or task is done, what is left on it, or to wrap it up or close it out. Not for building a plan from scratch (planf3) or for shipping a PR (full-send, half-send).
---

# Finish Line

Take one ticket to closed: build its full requirement list, prove every item against the code, finish small fully specified gaps, and close it once nothing remains. Output a verdict table plus either the closed ticket or exact remaining items.

## Contracts

- **A claim is not evidence.** A checkbox, `[x]`, "fixes #N", or memory is a claim. Evidence is a `file:line` on the shipping ref, a command run in this session with exit status and observed output, or a reproduced behavior. Never claim a check you did not run.
- **Check where it ships.** GitHub issues: fetch and check the default branch (unmerged work is still open). Specs or in-context tasks: check the working tree.
- **Small gaps only:** finish missing tests, doc lines, missed sibling occurrences, failing lint, or unrecorded checks. Mark design/product decisions or new features open and ask. Never weaken requirements.
- **Stay in scope & get approval to close GitHub issues:** list out-of-scope ideas as follow-ups. Show the verdict and exact closing comment before closing a GitHub issue; approval applies only to that issue. Never merge without authorization.

## Steps

1. **Resolve the ticket.** Convert legacy HTML specs first ([planf3](../planf3/SKILL.md#show--convert)). Infer only when unambiguous; otherwise ask. For multi-phase specs with unfinished work and no named scope, ask whether the finish line is the current phase or the full spec (`plan.py status <spec> --json` reports unified `evaluate_plan` states: `pending | passed | failed | blocked | waived | stale`).
2. **Build the requirement list** (numbered, with source refs):
   - **planf3 spec:** run `python3 <skill-directory>/../planf3/scripts/plan.py status <spec> --json` and `plan.py validate <spec>`, then read the spec. Phase scope = that phase + prerequisites + applicable Validation checks; full spec = all `ac-*` criteria, task actions/checks, Validation checks, and Amendments (`owner`/`post-merge` checks are handoff items).
   - **GitHub issue:** `gh issue view <n> --json title,body,state,comments,closedByPullRequestsReferences` + linked PR diffs. Include checklists, repro steps (must no longer reproduce), and later maintainer scope changes; verify against the default branch.
   - **Task in context:** original prompt + all corrections + standing done criteria (tests, lint, build).
3. **Verify each item.** Prefer running commands over reading code; grep for sibling occurrences. Mark each item **Done**, **Open**, or **Unverifiable** (ask the user to confirm unverifiable items).
4. **Finish small gaps.** For specs, record concise one-line evidence via `plan.py set`, mark invalidated proof `plan.py reset --stale`, append Amendments for scope changes, and run `plan.py validate`. Re-verify fixed items and mark **Finished now**.
5. **Report & close** (`| # | Requirement (source) | Status | Evidence |`):
   - **planf3 spec:** finished when `plan.py status <spec> --complete` (unified `evaluate_plan`) exits `0` and `plan.py validate` passes; list owner/post-merge handoff items and offer `plan.py archive <spec>` to move completed plans to `specs/completed/` (in T3 Code, present the archive action via [T3 Code Next-Step Buttons](../planf3/SKILL.md#t3-code-next-step-buttons)). On phase scope, stop at that phase and list later phases as remaining.
   - **GitHub issue:** if code changed, land it first (offer `half-send` with non-closing `Refs #<n>`). Once landed and verified, show the closing comment (`leaving-pr-comments` format); only after explicit approval, write to a file and run `gh issue comment <n> --body-file <file>` + `gh issue close <n> --reason completed`.
   - **Task in context:** declare done or list exact remaining items and decisions needed.

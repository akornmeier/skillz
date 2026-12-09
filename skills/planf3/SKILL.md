---
name: planf3
description: Creates, updates, and builds Markdown implementation plans at specs/<name>.plan.md, with plan.py for validation, task bookkeeping, and a rendered review view. Use when planning work, revising a saved plan, implementing an existing plan, converting a project's legacy HTML plans, or viewing a plan as HTML.
compatibility: Requires Python 3.9+ (standard library only). Legacy HTML plans in specs/ are converted with plan.py convert before any edit.
metadata:
  category: implementation-planning
---

# Plan F3

A plan is one Markdown file, `specs/<kebab-name>.plan.md`, in the format of [templates/plan.md](templates/plan.md):

- Line 1 is `# Plan: <title>`, then the header bullets Created, Milestone, Refs, Status (`active`, `retired: <reason>` or `superseded by <ref>`), and the Shape & Complexity Budget (`Course fit`, `Complexity budget`, `Simpler shape rejected`, `Deletes`). Git has the rest of the history.
- `## Goal`, then `## Acceptance criteria` with `- [ac-key] outcome` bullets, then `Non-goals:`, `Constraints:` and `Open decisions:` lines.
- `## Phase N: name` sections hold tasks: `### [ ] task-key: title`, marked `[ ]`, `[x]` or `[f]`. Field bullets are Serves, Files (`(new)` marks new paths), Check (tag), Expect, Evidence, and Blocked on `[f]`. Other bullets are actions.
- `## Validation` holds plan-level checks, `## Notes` free text (Mermaid allowed), and `## Amendments` `- YYYY-MM-DD: what changed and why` entries for build deviations and approved scope changes.

Every check is tagged: `agent` (the default) blocks its task; `ci` blocks the plan from counting as complete; `owner` and `post-merge` are handed off and never block.

## plan.py

Run `python3 <skill-directory>/scripts/plan.py <command> <plan>`. Exit 0 ok, 1 failed check or refused edit, 2 bad input.

| Command | Does |
| --- | --- |
| `validate [--repo-root .]` | Checks coverage, checks, evidence and amendments; compares criteria with git HEAD (`--previous <file>` when untracked) |
| `next` | Prints the goal, non-goals, constraints, and the first open task with the criteria it serves |
| `set <plan> <task> x --evidence "<observed>"` | Records a result; repeat `--evidence` per agent check, or pass `--check N`. Task `validation` records plan-level checks |
| `set <plan> <task> f --reason "<why>"` | Marks a task blocked |
| `reset <plan> <task> [--stale]` | Reopens a task; `--stale` keeps old evidence as `Stale:` |
| `status [--built\|--complete]` | Progress and handoff; `--built` exits 1 until every task is `[x]` with agent evidence |
| `render [--target file\|t3\|artifact] [--out <file>]` | Writes the HTML review view |
| `view` | Writes the review view and opens it in the browser |
| `convert <legacy>.html...` | Turns each legacy HTML plan into `<stem>.plan.md` and deletes the HTML; keeps any file that is not a plan or would not validate |
| `start`, `finish` | Mark a build; in Claude Code the `gate` Stop hook keeps the session working while the started plan has open tasks |

Record results with `set` and `reset`; never hand-edit markers or Evidence. Validate after every other edit and fix every error before delivering or building. A valid plan is well formed, not proof that its criteria pass.

## Contracts

- **Smallest complete change.** Plan and build by the [change bar](../sol-loop/references/change-bar.md#scope-simplicity-tests): map every place the change must reach, reuse what the repo has, list unrequested features under Non-goals, and put scope choices under Open decisions instead of choosing silently.
- **Accepted criteria are human-owned.** Changing or removing an `ac-*` criterion needs explicit approval and a new amendment that names the ID and why; `validate` fails the edit otherwise. An amendment records a change; it is not approval.
- **Amendments append.** Never rewrite, reorder or delete an earlier one.
- **The course.** When `specs/COURSE.md` exists, follow [project-course](../project-course/SKILL.md) for what carries authority, `> PROPOSED` blocks, and milestone bookkeeping.

## Show a plan for review

Render it and show it where the user is: in T3 Code, `render --target t3 --out <file>`, then `html_preview` and `html_render`; in another Claude Code session with an artifact tool, `render --target artifact --out <file>` and publish it as a private artifact; elsewhere, `view`, which opens it in the browser and prints its path.

## Convert legacy plans

Build, Update, finish-line and babysit-pr convert a legacy plan with `plan.py convert <legacy>.html` before they touch it. To convert a whole project, run `plan.py convert specs/*.html`. After any conversion:

- Replace the old `.html` path wherever it is referenced: `specs/COURSE.md` Spec cells (bookkeeping), other plans' Refs and Status lines, and docs (`grep -rn '<name>\.html'`).
- Report each file `convert` kept and why. Fix a plan that would not validate only if the user asks; leave non-plan HTML alone.

## Route to one workflow

Read only the matching workflow:

| Workflow | Use when | File |
| --- | --- | --- |
| Create Plan | Planning new work with no plan referenced | [workflows/create-plan.md](workflows/create-plan.md) |
| Update Plan | Revising an existing plan, or retiring it | [workflows/update-plan.md](workflows/update-plan.md) |
| Build Plan | Implementing an existing plan | [workflows/build-plan.md](workflows/build-plan.md) |
| View Plan | Viewing a plan as HTML (`/planf3 view <plan>`) | [Show a plan for review](#show-a-plan-for-review) |

## Resources

- `templates/plan.md`: the format, as a small valid plan. Read it when creating a plan.
- `templates/view.html`: the page `render` fills; do not read it.
- `scripts/spec_guard.py` and [references/linked-spec-guard.md](references/linked-spec-guard.md): the PR spec and course guard that `full-send`, `half-send` and `babysit-pr` run; read the reference only when one of them sends you there.
- `scripts/legacy_html.py` and `scripts/course_parser.py`: readers that `plan.py`, `spec_guard.py` and `check_drift.py` import; do not read them for instructions.

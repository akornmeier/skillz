---
name: project-course
description: Sets up and maintains an opt-in project course at specs/COURSE.md (North Star, milestones linked to planf3 specs, non-goals, protected boundaries, an area and verification map, and an append-only decision log) and runs read-only drift audits that separate certain, evidence, and inference findings. Use when the user asks to set up a project course, create or update specs/COURSE.md, run a project drift audit, map the as-built areas, or record, accept, or supersede course decisions and proposals. Not for planning one feature (planf3), closing one ticket (finish-line), or YAML expertise files (mental-model).
compatibility: Requires Python 3.9+ and the sibling planf3 skill, whose scripts/plan.py, scripts/legacy_html.py and scripts/course_parser.py the drift checker imports.
metadata:
  category: implementation-planning
---

# Project Course

`specs/COURSE.md` keeps a repository on course across sessions: North Star, milestones linked to `planf3` specs, non-goals, protected boundaries, area & verification map, and an append-only decision log. It is opt-in and never adds extra required docs.

## Contracts

- **One canonical path:** `specs/COURSE.md`. Other files may add a 1–2 line pointer; never duplicate content.
- **Only accepted text carries authority:**
  - Governed prose/boundaries (North Star, Non-Goals, Precedence, Protected Boundaries) carry authority unless marked `Inferred — needs developer review` or inside `> PROPOSED`.
  - Decision Log rows and linked `docs/decisions/` ADRs carry authority only when `Status: Accepted` (`Superseded by D-NNN` is history).
  - **Bookkeeping is exempt:** updating a milestone's `Spec` (including `specs/completed/` archive paths) or `Status` and updating the Area & Verification Map need no approval.
- **Developer approval for accepted edits:** accepting inferred text, adding/superseding decisions, or editing governed prose/boundaries requires explicit approval in the conversation. Without it, append `> PROPOSED YYYY-MM-DD (agent): <change>. Reason: <why>.` under Pending Proposals.
- **Milestones:** fixed statuses `Planned | Active | Done | Dropped`. Link serving plans in `Spec` (comma-separated), move `Planned` -> `Active`, and set `Done` once every linked plan passes `plan.py status --complete`. Slim completed plans archive to `specs/completed/<name>.plan.md` via `plan.py archive`.
- **Link, don't duplicate; read-only by default; no boilerplate:** link `docs/decisions/` ADRs or `mental-model` YAML instead of copying; `init-course` writes only `specs/COURSE.md` (+ optional approved pointer); `drift-audit` edits nothing; never invent extra doc trees or tracker headers.

## Precedence

The course's accepted Precedence list wins; default order: accepted Protected Boundaries & decisions -> accepted North Star & Non-Goals -> active plan -> code comments & older docs. Surface conflicts; never resolve silently.

## Workflows

| Workflow | Use when | File |
| --- | --- | --- |
| Init Course | Create `specs/COURSE.md` or map as-built areas (hands off to Update if file exists) | [workflows/init-course.md](workflows/init-course.md) |
| Drift Audit | Audit plans, docs, and complexity drift read-only | [workflows/drift-audit.md](workflows/drift-audit.md) |
| Update Course | Accept/supersede decisions, apply proposals, update milestones/areas, triage stale docs | [workflows/update-course.md](workflows/update-course.md) |

## Resources & Suite Integration

- [templates/COURSE.md](templates/COURSE.md) — starter template (copy; never edit in place).
- `scripts/check_drift.py` — pure-filesystem (zero-git, zero-shell) `Certain` drift checker consuming `plan.py`'s unified `evaluate_plan` (`--repo-root . [--json] [--complexity [--max-lines N]]`; exit `0` clean, `1` failures, `2` bad input). Validates milestone specs, area paths, decision links/IDs, active `specs/*.plan.md`, and archived `specs/completed/*.plan.md` (passing completed plans on `Done` milestones; failing/warning unfinished active plans placed in `specs/completed/`). Flags legacy `specs/*.html` with `plan.py convert`.
- `../planf3/scripts/course_parser.py` — shared parser (do not read for instructions).
- **Suite:** [planf3](../planf3/SKILL.md) reads accepted course text, links milestones, and archives completed plans to `specs/completed/`; `file-pr`, `full-send`, `half-send`, `babysit-pr`, and `catch-up` run stateless `spec_guard.py check` to stop unapproved edits to accepted course text, protected paths, or accepted criteria; `finish-line` closes one ticket while `project-course` audits the whole project.

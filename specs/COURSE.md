# Project Course

Verified: 2026-12-09 (`7fd6051`)

<!-- The course for this repository. Only accepted text carries authority: entries marked "Inferred — needs developer review" or inside a "> PROPOSED" block are not accepted yet. -->

## North Star

A lean, portable, provider-neutral global Agent Skills suite for everyday planning, coding, independent code review, and PR shipping across Pi, Claude Code, Codex, and T3 Code.

## Milestones

<!-- Status is one of Planned | Active | Done | Dropped. Spec lists one or more comma-separated specs/*.plan.md plans, or —. Updating Spec and Status is bookkeeping and needs no approval. -->

| Milestone | Status | Spec | Notes |
| --- | --- | --- | --- |
| M1: Authoring-skills guidance refresh | Active | `specs/authoring-skills-guidance-refresh.plan.md` | 8 of 9 tasks done; live qualification open |
| M2: Independent review and change bar | Done | `specs/independent-review-change-bar.plan.md` | Shared change bar and independent multi-provider `sol-loop` |
| M3: Project course and drift guards | Done | `specs/keel-course-and-drift-guards.plan.md` | `project-course` skill and `spec_guard.py` |
| M4: Lean Markdown plans (`planf3`) | Done | `specs/planf3-lean.plan.md` | `plan.py` Markdown plans, HTML view, legacy conversion, Stop gate |
| M5: Unified `design-taste` skill | Done | `specs/design-taste-skill.plan.md` | Consolidated UI design and motion skill |
| M6: Plugin scoping, inline rules, and vendor ignores | Done | `specs/plugin-scope-inline-rules-vendor-skills.plan.md` | Gitignored vendor skills and scoped plugins |
| M7: Complexity and purpose guardrails | Done | `specs/complexity-and-purpose-guardrails.plan.md` | `footprint.py`, structural review, split tripwires, `--complexity` drift audit |
| M8: Two-layer guardrail hardening | Done | `specs/two-layer-guardrails-hardening.plan.md` | Layer-1 tripwires (`devDependencies`, lockfile deltas, install-policy, strict `>1,000`, `unplanned-code`), test-only cap, `full-send` breakers, event-driven Layer-2 Course Check |
| M9: Workflow v2 simplification | Done | `specs/completed/workflow-v2-simplification.plan.md` | Stateless `spec_guard`, `patch-id` review receipts, unified Done evaluator, `specs/completed/` archive, 1-routine/2-high-risk reviewers, Spike mode, `>=20%` code & prose shrink |
| M10: Workflow v3 pipelined flow | Done | `specs/completed/workflow-v3-pipelined-flow.plan.md` | Draft-PR CI+review pipelining, pre-packed 1-shot bundles + fast/mid-tier R2, single-shot prep/ship scripts, task DAG parallelism, Evidence-exempt `patch-id`, script N+1 speedups |

## Non-Goals

- No project-specific configuration or private/machine-local details (usernames, absolute home paths, secrets) in committed skills.
- No redundant overlapping skills or bloat — extend an existing skill rather than adding a new one unless a distinct job exists.
- No third-party runtime dependencies in skill scripts (Python 3.9+ standard library or Node built-ins only) and no edits to gitignored vendor skills (`skills/sentry-cli/`, `skills/synced/`).
- No reliance on third-party GitHub review bots (Copilot, Greptile, CodeRabbit) or weakened test/review gates in shipping workflows.

## Precedence

<!-- When sources disagree, the higher item wins. -->

1. Accepted Protected Boundaries and Decision Log entries.
2. This course's North Star and Non-Goals.
3. The active plan in `specs/`.
4. Code comments and older docs.

## Protected Boundaries

<!-- Ask before touching. Wrap each protected file or directory in backticks and end directories with "/", for example `Makefile` or `.github/workflows/`. Globs such as `db/migrations/*.sql` work too. -->

- `skills/sol-loop/references/change-bar.md` — shared review, simplicity, tripwire, and test contract linked by seven sibling skills.
- `evals/` — repository-wide evaluation schema, profiles, and definition validator.
- `scripts/` — live skill symlink installer and hook manager.
- `skills/planf3/scripts/plan.py` — core Markdown plan parser, validator, and Stop gate.
- `skills/planf3/scripts/spec_guard.py` — PR spec and course guard.

## Area & Verification Map

<!-- A factual map of where things live and how to check them. Keep it current; it needs no approval. -->

| Area | Paths | Verification command | Invariants |
| --- | --- | --- | --- |
| PR & Review Suite | `skills/sol-loop/`, `skills/file-pr/`, `skills/babysit-pr/`, `skills/full-send/`, `skills/half-send/`, `skills/council/`, `skills/hillclimb/`, `skills/modernize/`, `skills/takeover/`, `skills/catch-up/`, `skills/leaving-pr-comments/`, `skills/finish-line/` | `python3 -m unittest skills/sol-loop/evals/test_footprint.py skills/babysit-pr/evals/test_pr_wait.py` | Every shipping path meets `change-bar.md` with an independent non-writer provider and preserves its four section anchors |
| Planning & Course Suite | `skills/planf3/`, `skills/project-course/` | `python3 -m unittest skills/planf3/evals/test_plan.py skills/planf3/evals/test_legacy_html.py skills/planf3/evals/test_spec_guard.py skills/project-course/evals/test_check_drift.py && python3 skills/project-course/scripts/check_drift.py --repo-root .` | `plan.py`, `spec_guard.py`, and `check_drift.py` stay Python 3.9+ stdlib-only, and `check_drift.py` runs zero git or shell commands |
| Design & Content Skills | `skills/design-taste/`, `skills/diagram-design/`, `skills/svg-generate/`, `skills/ux-design/`, `skills/unslop/`, `skills/product-growth/`, `skills/shadcn-vue/` | `python3 skills/design-taste/scripts/validate.py` | `design-taste` remains the single consolidated UI design and motion skill with notice and provenance intact |
| Evaluation Framework | `evals/` | `node evals/scripts/validate-cases.mjs && python3 -m unittest evals/scripts/test_validate_cases.py` | Every non-gitignored skill ships a valid schema-1 `evals/evals.json` across 3 profiles with zero broken local Markdown links |
| Skill Linking & Packaging | `scripts/` | `python3 scripts/test_link_skills.py && bash -n scripts/link-skills.sh && shellcheck scripts/link-skills.sh` | Symlinking preserves unmanaged git hooks and skips gitignored vendor skills |

## Decision Log

<!-- Append-only. Status is "Accepted" or "Superseded by D-NNN"; never rewrite an old decision. If the repo already keeps ADRs in docs/decisions/, link each one from its row instead of copying it. -->

| ID | Date | Status | Decision & Why |
| --- | --- | --- | --- |
| D-001 | 2026-12-09 | Accepted | One shared change bar (`skills/sol-loop/references/change-bar.md`) owns independent multi-provider review, check tiers, simplicity ladder, split tripwires, and test integrity so sibling skills link it instead of duplicating rules. |
| D-002 | 2026-12-09 | Accepted | `planf3` plans live as lean Markdown files (`specs/<name>.plan.md`) checked by `plan.py`, with HTML views rendered on demand rather than hand-authored. |
| D-003 | 2026-12-09 | Accepted | Vendor-managed skills (`skills/sentry-cli/`, `skills/synced/`) are gitignored, never edited here, and skipped by `evals/scripts/validate-cases.mjs`. |
| D-004 | 2026-12-09 | Superseded by D-005 | Unattended `full-send` uses a split systemic-tripwire policy: pause and ask on unrequested runtime dependencies or `DRIFT: warn`, while logging >1,000-line crossings as warn-only without mutating the project course. |
| D-005 | 2026-12-14 | Superseded by D-006 | Two-layer guardrails: Layer-1 `footprint.py` pause-class tripwires (`new-dep`, `new-dev-dep`, `lockfile-delta` >25 net packages, unplanned `install-policy`, new `<=1,000 -> >1,000` crossings or `>150` net growth on oversized files, `unplanned-code`) plus `DRIFT: warn` pause unattended shipping (keeping `<=150` net growth on already-`>1,000` files and `shortcut-no-trigger` warn-only without mutating `COURSE.md`); Layer-2 runs one cheap event-driven read-only Course Check delegate on Layer-1 pauses, blocked-dependency workaround pivots, or 2 consecutive zero-production-line commits/PRs, advising without silently waiving Layer-1 pauses. |
| D-006 | 2026-12-15 | Accepted | Workflow v2 simplification (refining `D-001` independent review): replace stateful `spec_guard` ref choreography with stateless `merge-base` checks and mechanical `git patch-id --verbatim` `Review:` receipts (rejecting post-review content/indent edits while surviving clean rebases); shift from always-2 to risk-tiered 1 routine independent reviewer / 2 with distinct assignments (correctness/security vs spec-fit/rollback) for high-risk changes plus 5-of-20 blind routine sampling; this strengthens rather than weakens gates by pairing mechanical coverage checks and cheap negative controls with focused high-risk depth; retire Layer-2 Course Check, `--history`/`zero_prod_streak`, auto Drift Cards, and `over-1000` pauses (keeping `Pre-authorized:`-aware hard pauses and `>800` behavior-LOC handoff); archive slim completed plans to `specs/completed/`; add throwaway Spike mode. |
| D-007 | 2026-12-15 | Accepted | Guardrail ratchet: every new workflow rule, tripwire, or script check must cite a concrete observed incident and retire equal or greater complexity so total skill code and prose stay lean. |
| D-008 | 2026-12-21 | Accepted | Workflow v3 pipelined flow (refining `D-006`; honoring `D-007` ratchet by retiring manual multi-step glue, per-file git-diff loops, redundant `pr-wait` queries, and satisfied-member `hillclimb` reruns while keeping workflow prose `<=0` net growth and core scripts honest without reformat-gaming): overlap GitHub CI and independent `sol-loop` review via early draft PRs (`Review: unreviewed (in review)` after local `footprint.py`, `spec_guard.py check`, and secret checks pass; single writer per branch; never marking ready or merging until both review and CI pass on the receipt's exact `head`); keep flagship non-writer Round 1 via single-shot pre-packed diff/context bundles (`footprint.py --review-bundle`, inlining only declared non-symlink untracked `Files:` and blocking approval on unread truncated paths) and use fast/mid-tier non-writer models for routine Round 2 confirmation only when delta `<=150` lines with `0` new files (preserving 2-flagship high-risk review and 5-of-20 blind sampling, accelerating without weakening gates); collapse deterministic prep/ship-gate turns into `footprint.py` and `spec_guard.py prepare` (requiring `--reviewed-head`); canonicalize only parser-recognized `specs/(completed/)?*.plan.md` check `- Evidence:` lines and `[x]`/`[ ]` task markers pre-diff in `patch-id` while keeping `[f]`, code, indentation, modes, criteria, check/expect, and prose edits fail-closed; add earlier-only task `Depends:` + `plan.py ready` file-disjoint parallelism (verified via `compute_plan_drift` before worktree integration, with opt-in full-plan phase stacking/fan-out and Next-Step Buttons preserved by default); fix script N+1/scan bottlenecks in `footprint.py`, `plan.py gate`, `check_drift.py`, and `pr-wait`. |

## Pending Proposals

<!-- Agents propose changes to accepted text here instead of editing it. One block per proposal, in this format: > PROPOSED YYYY-MM-DD (agent): <change>. Reason: <why>. -->

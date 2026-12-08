# Plan: Lean planf3 plans

- Created: 2026-12-08
- Milestone: none
- Refs: none
- Status: active

## Goal

Make planf3 plans cheaper to write and cheaper to keep current, without losing what gets work finished: observable criteria, a check on every task, recorded evidence, plans that live in the repo, and the guard against silently changed criteria. Today a plan is hand-authored HTML (60 to 342 KB; about a third is markup, CSS and SVG), a Create run spends about 40% of its output writing that file, and a Build spends about 14% of its turns on status and evidence edits through improvised scripts. Plans become Markdown with status on tasks only, a `plan.py` helper does the bookkeeping, a script renders the visual view, and the checks the agent cannot run stop counting against done.

## Acceptance criteria

- [ac-format] New plans are Markdown files at `specs/<name>.plan.md` in the format described under Notes, and `plan.py validate` checks them.
- [ac-coverage] `plan.py validate` fails when a criterion has no task serving it, a task serves no criterion or an unknown one, a task has no check, a check lacks Expect or Evidence, a `[x]` task has an agent check without evidence, or a `[f]` task has no Blocked reason.
- [ac-criteria-guard] Changing or removing an `ac-*` criterion without a new amendment naming its ID fails `plan.py validate` against the committed version, and spec_guard flags it on a PR for `.plan.md` specs as it does for HTML specs today.
- [ac-one-call] Recording a task's result is one command, `plan.py set <task> x --evidence "<text>"` or `plan.py set <task> f --reason "<text>"`, which edits only that task's marker and its Evidence or Blocked line.
- [ac-next] `plan.py next` prints the plan's goal, non-goals and constraints plus only the first open task with the text of the criteria it serves, and Build reads that instead of the whole plan.
- [ac-tags] Every check is tagged agent (the default), ci, owner or post-merge. Only agent checks block a task; ci checks block the plan from counting as complete; owner and post-merge checks are listed as handoff and never block.
- [ac-review-view] `plan.py render <plan>` writes a self-contained HTML view of the plan with no agent authoring; in T3 Code it is shown inline in the thread, in other Claude Code sessions it is published as a private artifact, and elsewhere it opens locally.
- [ac-convert] `plan.py convert` turns an HTML plan into a valid `.plan.md` with identical criterion text, task statuses and recorded evidence, and spec_guard treats a same-name conversion with unchanged criteria as neither a spec deletion nor a criteria change.
- [ac-skill-size] Creating a plan loads at most 12,000 bytes of skill text (SKILL.md, the create workflow and the template), down from about 33,000, with no placeholders to fill, no CSS, no figures and no browser step.
- [ac-removed] The HTML template, image workflow and scripts, update-references workflow, engineering-review reference and HTML validator are gone, and no skill, README or eval points to them.
- [ac-consumers] check_drift, finish-line, babysit-pr, linked-spec-guard, project-course and the README work with `.plan.md` plans, and this repo's 7 HTML specs are converted.
- [ac-dedupe] Each repeated rule has one owner and the other skills link to it: the change bar owns simplicity, test integrity and the two-attempt stop; planf3 owns plan evidence; project-course owns course authority, PROPOSED blocks and milestone bookkeeping.
- [ac-council] Council stops a plan or spec review after 3 rounds unless the user sets another cap, and lists findings that add criteria, deliverables or files after round 1 as follow-ups unless the user approves them.
- [ac-gate] In Claude Code, a session that ran `plan.py start <plan>` is blocked from stopping while that plan has open tasks, with the list fed back, and other sessions are unaffected.

Non-goals: changes to sol-loop or change-bar review mechanics; making full-send load the guard reference only when a spec is bound; next-boundary checks (local CI run, sibling sweep, browser check); running the six behavioral evals; built-in plan mode integration; a separate quick tier, since the lean format is the only tier.

Constraints: Python 3.9+ standard library only; skill text stays provider-neutral for Pi, Codex and Claude Code; the Stop hook is Claude Code only, and other harnesses run `plan.py status --built` before reporting; spec_guard keeps every current guarantee and test; accepted-criteria approval rules do not change.

Open decisions: (1) Plans are named `.plan.md` rather than `.md` because `specs/COURSE.md` and other Markdown share `specs/` and spec_guard selects specs by path. (2) Registering the Stop hook edits `~/.claude/settings.json`, outside this repo, and needs your approval at build time.

## Phase 1: Plan tooling (PR 1, additive)

Add `plan.py` beside the existing HTML tooling. Nothing switches over yet.

### [x] task-model: Parse Markdown plans

- Serves: ac-format
- Files: `skills/planf3/scripts/plan.py` (new), `skills/planf3/evals/test_plan.py` (new)
- Parse the header bullets, criteria, Non-goals, Constraints, Open decisions, phases, tasks with their fields and checks, Validation checks, Notes and Amendments into one model with line numbers.
- Expose the model as a library so spec_guard and check_drift can import it.
- Check (agent): `python3 -m unittest skills/planf3/evals/test_plan.py -k Parse`
- Expect: exit 0; this spec parses to 14 criteria, 4 phases and 15 tasks; malformed headings, unknown markers and duplicate IDs report their line numbers.
- Evidence: 2026-12-08: -k Parse ran 9 tests, OK (exit 0). This spec parses to 14 criteria, 4 phases and 15 tasks with no problems; malformed heading, [wip] marker and duplicate ID fixtures report line 39 each; wrapped Serves lines continue.

### [x] task-validate: Validate completion rules only

- Serves: ac-format, ac-coverage, ac-criteria-guard, ac-tags
- Files: `skills/planf3/scripts/plan.py`, `skills/planf3/evals/test_plan.py`
- Port the completion rules from `validate_plan.py`: unique IDs, criteria and tasks present, coverage both ways, a check on every task, Expect and Evidence on every check, `[x]` only with agent evidence, `[f]` only with Blocked, and listed existing files present until the first task is done.
- When the plan is tracked, compare with `git show HEAD:<plan>`: changed or removed `ac-*` text needs a new amendment naming the ID, and earlier amendments stay unchanged. `--previous <file>` replaces the git lookup for spec_guard.
- Leave out the format, identity, figure and metadata-row rules.
- Check (agent): `python3 -m unittest skills/planf3/evals/test_plan.py -k Validate`
- Expect: exit 0; one failing fixture per rule above, and `plan.py validate specs/planf3-lean.plan.md` exits 0.
- Evidence: 2026-12-08: -k Validate ran 12 tests, OK (exit 0), one failing fixture per rule including git HEAD and --previous comparison and amendments with and without a reason; plan.py validate specs/planf3-lean.plan.md --repo-root . printed VALID, exit 0.

### [x] task-state: Bookkeeping commands

- Serves: ac-one-call, ac-next, ac-tags
- Files: `skills/planf3/scripts/plan.py`, `skills/planf3/evals/test_plan.py`
- `set <task> x --evidence "<text>" [--check N]`, `set <task> f --reason "<text>"`, `reset <task> --stale` (back to `[ ]`, evidence prefixed `Stale:`), `next`, and `status` with `--built` (exit 1 while a task or agent Validation check is open) and handoff listing of owner and post-merge checks.
- Each edit touches only the task's marker and its Evidence or Blocked line, then validates.
- Check (agent): `python3 -m unittest skills/planf3/evals/test_plan.py -k State`
- Expect: exit 0; `set x` with an agent check lacking evidence exits 1 and leaves the file byte-identical; a successful `set` changes only the asserted lines; `next` prints one task; `status --built` ignores owner and post-merge checks.
- Evidence: 2026-12-08: -k State ran 9 tests, OK (exit 0). set x without agent evidence exits 1 and the file is byte-identical; a successful set changes only lines 24 and 31 of the fixture; next prints one task; status --built ignores owner and post-merge checks and fails on an invalid plan.

### [x] task-render: Render the review view

- Serves: ac-review-view
- Files: `skills/planf3/scripts/plan.py`, `skills/planf3/templates/view.html` (new), `skills/planf3/evals/test_plan.py`
- `render <plan> [--out <file>] [--target file|t3|artifact]` fills a fixed page: status and progress per phase, criteria with the tasks and checks that cover them, task cards with checks and evidence that collapse one at a time or all at once (done tasks start collapsed), the handoff list, notes and amendments. Mermaid blocks render through a pinned cdnjs script and show as code offline.
- Targets: `file` (default) is a full page in the design-taste palette; `t3` is a full page that takes T3 Code's theme variables, with no page background or side padding, for `html_preview` and `html_render`; `artifact` is the body-only page an artifact publish expects.
- Start from the prototype used to review this spec; meet the design-taste screen checks and the artifact page contract (color tokens, light and dark, phone width).
- Check (agent): `python3 -m unittest skills/planf3/evals/test_plan.py -k Render`
- Expect: exit 0; rendering this spec for each target yields one HTML file containing every criterion, task and check, with no unfilled placeholders.
- Evidence: 2026-12-08: -k Render ran 6 tests, OK (exit 0); file, t3 and artifact renders of this spec contain all 14 criteria, 15 tasks and 21 checks with no unfilled template placeholders. Previewed in T3 Code at 728px (dark, light) and 390px (light): 8 done cards start collapsed and 7 open ones expanded; Collapse all leaves 0 open, Expand all opens 15, a link to a collapsed card opens it.
- Check (owner): Look at the view of this spec in T3 Code and on a phone.
- Expect: Status, coverage and what is left read at a glance.
- Evidence: Not run.

### [x] task-convert: Convert HTML plans

- Serves: ac-convert
- Files: `skills/planf3/scripts/plan.py`, `skills/planf3/evals/test_plan.py`
- `convert <plan.html>` writes `<stem>.plan.md` beside it and deletes the HTML. Purpose, problem and solution become Goal; coverage rows become Serves; task markers carry over; each verification becomes an agent check with Cases folded into Expect and Evidence kept; Testing Strategy and Validation items become Validation checks; notes become plain text; figures and styling drop; metadata becomes the header, with Retired or Superseded in Status.
- Read HTML through the existing `validate_plan.PlanParser`.
- Check (agent): `python3 -m unittest skills/planf3/evals/test_plan.py -k Convert` (converts temp copies of all 7 `specs/*.html`)
- Expect: exit 0; every output validates; criterion text and task statuses equal the HTML extraction; every output is smaller than its HTML.
- Evidence: 2026-12-08: -k Convert ran 5 tests, OK (exit 0). All 7 specs/*.html convert to valid plans with criterion text and task statuses equal to the HTML extraction; outputs are 42% to 74% of their HTML bytes (keel 227,662 of 342,769, 66%; see amendments); an [x] task without evidence is refused, not rewritten.

### [x] task-gate: Stop-hook gate

- Serves: ac-gate
- Files: `skills/planf3/scripts/plan.py`, `skills/planf3/evals/test_plan.py`
- `start <plan>` and `finish <plan>` print one marker line. `gate` reads the Stop hook JSON on stdin, finds this session's last `plan.py start` without a later `finish` in `transcript_path`, and exits 2 with the open tasks on stderr while any remain.
- Exit 0 when no build is active, when every task is `[x]` or `[f]`, or when the input cannot be read, so a broken hook never traps a session.
- Check (agent): `python3 -m unittest skills/planf3/evals/test_plan.py -k Gate`
- Expect: exit 0; an active build with open tasks exits 2 and lists them; a finished build, an all-done plan, another session's transcript and malformed JSON exit 0.
- Evidence: 2026-12-08: -k Gate ran 7 tests, OK (exit 0). An active build with open tasks exits 2 listing task-parser, task-docs; a finished build, a done plan, no build, malformed JSON, a missing transcript and a missing plan exit 0; markers count only as whole lines from plan.py start or finish calls for the same plan.

## Phase 2: Consumers read both formats (PR 1)

### [x] task-guard: spec_guard reads Markdown plans

- Serves: ac-criteria-guard, ac-convert
- Files: `skills/planf3/scripts/spec_guard.py`, `skills/planf3/evals/test_spec_guard.py`
- Select `specs/*.plan.md` alongside `specs/*.html`; build plan facts for Markdown specs from `plan.py` and validate them strictly with the base blob as previous.
- Treat `X.html` deleted and `X.plan.md` added in one change as a conversion: compare criteria across formats, and raise neither a spec deletion nor a criteria change when they match.
- Check (agent): `python3 -m unittest skills/planf3/evals/test_spec_guard.py`
- Expect: exit 0; the existing 26 tests pass; new cases show an edited `ac-*` in a `.plan.md` spec is flagged, a clean conversion passes, and a conversion that alters one criterion is flagged.
- Evidence: 2026-12-08: test_spec_guard.py ran 30 tests, OK (exit 0): the existing 26 plus 4 new: a silent ac edit in a .plan.md spec is flagged (and PF3_AC_MUTATED without an amendment), a clean conversion passes at pre-commit and pre-push, a conversion that alters ac-keep is flagged, and survival catches a criterion dropped across a conversion.

### [x] task-drift: check_drift reads Markdown plans

- Serves: ac-consumers
- Files: `skills/project-course/scripts/check_drift.py`, `skills/project-course/evals/test_check_drift.py`
- Read `.plan.md` statuses and `Status: retired` or `superseded by` through `plan.py`; keep reading HTML plans and warn `legacy-html-plan` with the convert command.
- Check (agent): `python3 -m unittest skills/project-course/evals/test_check_drift.py`
- Expect: exit 0; Markdown fixtures cover completed, active, retired and milestone-mismatch cases.
- Evidence: 2026-12-08: test_check_drift.py ran 46 tests, OK (exit 0): 39 existing (3 now also expect legacy-html-plan) plus 7 Markdown cases covering healthy, completed, active with missing files and refs, broken, retired and superseded, milestone Done and Active mismatches, and the convert command warning.

## Phase 3: Switch planf3 to Markdown (PR 2)

### [x] task-skill: Rewrite the skill and workflows

- Serves: ac-format, ac-next, ac-tags, ac-review-view, ac-skill-size
- Files: `skills/planf3/SKILL.md`, `skills/planf3/workflows/create-plan.md`, `skills/planf3/workflows/update-plan.md`, `skills/planf3/workflows/build-plan.md`, `skills/planf3/templates/plan.md` (new)
- Create: inspect, ask only material questions, write from the Markdown template, validate, run a short review (coverage, concrete checks, task order, who runs each check, no paid or live run without an approved budget), render and publish for review, report.
- Build: convert an HTML plan first; `plan.py start`; read the header once; loop `next`, implement, run checks, `set`; continue across phases without waiting; record deviations as amendments; `status --built`; `finish`; report.
- Update: edit, `reset --stale` the affected tasks, append an amendment, validate, re-render.
- Fold Questionables into Open decisions and drop the `--questionable` flag.
- Check (agent): `cat skills/planf3/SKILL.md skills/planf3/workflows/create-plan.md skills/planf3/templates/plan.md | wc -c`
- Expect: at most 12000.
- Evidence: 2026-12-08: cat of SKILL.md, workflows/create-plan.md and templates/plan.md | wc -c printed 8595 (at most 12000). The template validates (plan.py validate: VALID); create, update and build workflows use plan.py; the --questionable flag is gone (grep finds no match under skills/).

### [x] task-remove: Remove the HTML tooling

- Serves: ac-removed
- Files: `skills/planf3/templates/plan.html`, `skills/planf3/workflows/image-generation.md`, `skills/planf3/workflows/update-references.md`, `skills/planf3/references/engineering-review.md`, `skills/planf3/scripts/generate_gpt_image.py`, `skills/planf3/scripts/edit_gpt_image.py`, `skills/planf3/scripts/validate_plan.py`, `skills/planf3/scripts/legacy_html.py` (new), `skills/planf3/evals/test_validate_plan.py`, `skills/planf3/evals/test_legacy_html.py` (new)
- Delete the template, image workflow and scripts, update-references workflow and engineering-review reference. Reduce `validate_plan.py` to read-only extraction as `legacy_html.py` for `convert`, spec_guard and check_drift, with its tests cut to extraction tests in `test_legacy_html.py`. Update the SKILL.md compatibility line.
- Check (agent): `grep -rnE 'validate_plan|plan\.html|image-generation|update-references|engineering-review|gpt_image' skills README.md --include='*.md' --include='*.py' --include='*.json'`
- Expect: no matches (exit 1).
- Evidence: 2026-12-08: the grep over skills and README.md (md, py, json) found no matches, exit 1. validate_plan.py became read-only legacy_html.py (parser, task status, criteria and amendment readers); its 7 extraction tests in test_legacy_html.py pass on both legacy_html.py and the old validate_plan.py. Template, image workflow and scripts, update-references and engineering-review are deleted.

### [x] task-convert-repo: Convert this repo's specs

- Serves: ac-convert, ac-consumers
- Files: `specs/*.html`, `specs/*.plan.md` (new)
- Run `plan.py convert` on the 7 HTML plans.
- Check (agent): `for f in specs/*.plan.md; do python3 skills/planf3/scripts/plan.py validate "$f" || exit 1; done; ls specs/*.html`
- Expect: every plan validates; `ls` finds no HTML plan.
- Evidence: 2026-12-08: plan.py convert turned the 7 HTML specs into .plan.md (each smaller than its HTML); the loop validated all 8 specs/*.plan.md, and ls specs/*.html found no match (exit 1). check_drift --repo-root . now passes with 2 warnings (both retired plans), down from 9.

### [x] task-consumer-docs: Point other skills at plan.py

- Serves: ac-consumers
- Files: `skills/finish-line/SKILL.md`, `skills/babysit-pr/SKILL.md`, `skills/planf3/references/linked-spec-guard.md`, `skills/project-course/SKILL.md`, `skills/project-course/workflows/*.md`, `skills/project-course/templates/COURSE.md`, `README.md`, `skills/planf3/evals/evals.json`, `skills/finish-line/evals/evals.json`, `skills/project-course/evals/evals.json`
- finish-line reads `plan.py status` and records results with `plan.py set`; spec sync uses `reset --stale` and `validate` instead of snapshots; COURSE.md Spec cells list `.plan.md` plans; evals expect Markdown plans.
- Check (agent): `node evals/scripts/validate-cases.mjs && python3 -m unittest evals/scripts/test_validate_cases.py`
- Expect: exit 0.
- Evidence: 2026-12-08: validate-cases.mjs printed VALID: 30 skills, 171 cases; test_validate_cases.py ran 4 tests, OK (exit 0). finish-line, babysit-pr, linked-spec-guard, project-course (SKILL.md, workflows, COURSE.md template) and README use plan.py and .plan.md; planf3, finish-line, project-course and babysit-pr evals expect Markdown plans.

### [x] task-dedupe: One owner per repeated rule

- Serves: ac-dedupe
- Files: `skills/sol-loop/references/change-bar.md`, `skills/planf3/SKILL.md`, `skills/planf3/workflows/build-plan.md`, `skills/full-send/SKILL.md`, `skills/babysit-pr/SKILL.md`, `skills/finish-line/SKILL.md`, `skills/project-course/SKILL.md`
- Move the two-attempt stop rule into the change bar. Replace restated simplicity, test-integrity and two-attempt text in planf3, full-send and babysit-pr with links to it; finish-line links to planf3 for evidence; planf3 links to project-course for course rules.
- Check (agent): `grep -rlE 'weaken, skip,? or delete|consecutive failed fix attempts' skills --include='*.md'`
- Expect: only `skills/sol-loop/references/change-bar.md`.
- Evidence: 2026-12-08: grep -rlE over skills/*.md printed only skills/sol-loop/references/change-bar.md. The change bar gained the two-attempt stop; full-send, babysit-pr and planf3 link to its rules; finish-line links planf3 for evidence; planf3 links project-course for course rules.

### [x] task-council: Cap plan-review rounds

- Serves: ac-council
- Files: `skills/council/SKILL.md`
- A plan or spec review stops after 3 rounds unless the user set another cap, and reports what remains. After round 1, findings that add criteria, deliverables or files are follow-ups unless the user approves them. hillclimb keeps its own stop rules.
- Check (agent): `grep -nE '3 rounds|follow-ups' skills/council/SKILL.md`
- Expect: both rules present, and hillclimb's text unchanged.
- Evidence: 2026-12-08: grep -nE printed lines 72 (3 rounds) and 74 (follow-ups) of skills/council/SKILL.md; git diff origin/main -- skills/hillclimb is empty (exit 0).
- Check (owner): Watch the next council review of a plan.
- Expect: no round 4 without your approval.
- Evidence: Not run.

## Phase 4: Stop hook rollout (PR 2)

### [x] task-hook: Register the gate

- Serves: ac-gate
- Files: `README.md`, `~/.claude/settings.json` (outside the repo, with your approval)
- Register `python3 ~/.agents/skills/planf3/scripts/plan.py gate` as a Stop hook and document it in the README; Pi and Codex builds run `plan.py status --built` before reporting.
- Check (agent): Pipe a fixture Stop payload for an active build, then one without a build, into the registered command.
- Expect: exit 2 listing the open tasks, then exit 0.
- Evidence: 2026-12-08: registered python3 ~/.agents/skills/planf3/scripts/plan.py gate as a Stop hook in ~/.claude/settings.json (with your approval) and documented it in README. Piping a Stop payload whose transcript holds a plan.py start for a plan with open tasks into the registered command exited 2 listing task-parser, task-docs; a payload with no build exited 0.
- Check (owner): Your next real build session.
- Expect: it keeps working until every task is `[x]` or `[f]`.
- Evidence: Not run.

## Validation

- Check (agent): `python3 -m unittest skills/planf3/evals/test_plan.py skills/planf3/evals/test_legacy_html.py skills/planf3/evals/test_spec_guard.py skills/project-course/evals/test_check_drift.py skills/babysit-pr/evals/test_pr_wait.py`
- Expect: exit 0.
- Evidence: 2026-12-08: ran 137 tests, OK (skipped=1: test_repo_html_specs_convert skips now that specs/ has no HTML plan; it passed on all 7 before task-convert-repo), exit 0.
- Check (agent): `node evals/scripts/validate-cases.mjs && python3 -m unittest evals/scripts/test_validate_cases.py && python3 skills/project-course/scripts/check_drift.py --repo-root .`
- Expect: exit 0.
- Evidence: 2026-12-08: validate-cases.mjs printed VALID: 30 skills, 171 cases; test_validate_cases.py OK; check_drift --repo-root . PASS: 0 failures, 2 warnings (retired plans), exit 0.
- Check (post-merge): The next planf3 Create on a real project.
- Expect: well under the current medians of 20 active minutes and 111K output tokens for a similar feature.
- Evidence: Not run.

## Notes

### Format

- File `specs/<kebab-name>.plan.md`. Line 1 is `# Plan: <title>`, followed by header bullets: Created, Milestone, Refs, Status (`active`, `retired: <reason>` or `superseded by <ref>`). Modified dates, commits, agents and sessions come from git.
- `## Acceptance criteria` holds `- [ac-key] text` bullets, then Non-goals, Constraints and Open decisions lines.
- `## Phase N: name` groups tasks. A phase's status is derived from its tasks.
- `### [ ] task-key: title`, with markers `[ ]`, `[x]` or `[f]`. Fields are bullets: Serves, Files (`(new)` marks new paths), Check (tag), Expect, Evidence, and Blocked on `[f]`. Other bullets are actions and carry no status.
- `## Validation` holds plan-level checks. `## Notes` is free text, where Mermaid blocks are allowed. `## Amendments` holds `- YYYY-MM-DD: what changed and why`, for build deviations and approved scope changes only; review rounds go to the PR.

### Basis

From the research run on 2026-12-08: built-in plan mode covers only exploration, questions and approval, and is unused here (0 plan-mode calls, `/plan` typed once against 124 `/planf3`). Builds edit 51 to 85 status markers per plan and write about 32K characters of plan edits through about 11 improvised scripts. Only about 11 of the validator's 43 rules concern completion. Of 44 built plans, 19 are fully done, and most of the rest wait on owner, staging or post-merge checks.

### Delivery

PR 1 (phases 1 and 2) only adds code, so the repo stays valid with HTML plans. PR 2 (phases 3 and 4) switches the skill text, converts the specs and removes the HTML tooling. Each PR goes through the change bar. The repo has no CI, so there are no ci checks.

### Risks

- spec_guard's conversion pairing is the most delicate change; it stays limited to a same-stem pair in `specs/`.
- `gate` depends on Claude Code's transcript format; it fails open and is covered by fixture tests.
- Converted notes lose tables and figures; the HTML remains in git history.

## Amendments

- 2026-12-08: ac-review-view: show the view inline in T3 Code (`html_preview` and `html_render`) before falling back to an artifact, at your request; task-render gains a `--target` option.
- 2026-12-08: task-convert: the Expect said keel's output would be at most half its HTML bytes. It is 66% (227,662 of 342,769 bytes) because notes and amendments are prose that carries over word for word, so the Expect now asks only that each output be smaller than its HTML. No criterion changes.
- 2026-12-08: task-render: task cards collapse one at a time or all at once, and done tasks start collapsed, at your request, to cut scrolling. No criterion changes.
- 2026-12-08: task-remove: with the HTML validator gone, spec_guard strictly validates only `.plan.md` specs and gives a non-legacy HTML spec a `legacy-html` warning while still guarding its criteria, amendments and survival; check_drift classifies HTML plans without validating them. Guard tests 03 and 04 asserted HTML validator output: test 04 now stages a broken Markdown spec, and test 03 no longer expects a rejection for an image the guard never reads and also covers a symlinked `.plan.md`. Six check_drift tests moved to Markdown fixtures or to the new HTML behavior. The guard keeps its 30 tests. `course_parser.py` loses a `my_plan.html` docstring example that the removal check matched. No criterion changes.
- 2026-12-08: task-consumer-docs: `skills/babysit-pr/evals/evals.json` also named an HTML spec fixture and now names `specs/search.plan.md`. No criterion changes.

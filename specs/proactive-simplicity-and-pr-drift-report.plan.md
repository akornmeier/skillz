# Plan: Proactive plan-time simplicity defense and PR architecture drift report

- Created: 2026-12-09
- Milestone: none
- Refs: specs/COURSE.md, skills/planf3/SKILL.md, skills/planf3/templates/plan.md, skills/planf3/workflows/create-plan.md, skills/planf3/workflows/build-plan.md, skills/sol-loop/scripts/footprint.py, skills/sol-loop/SKILL.md, skills/file-pr/SKILL.md, skills/full-send/SKILL.md, skills/half-send/SKILL.md
- Status: active
- Course fit: Serves the accepted North Star (lean, portable, provider-neutral Agent Skills suite) and extends M7's complexity guardrails upstream into planning and visibly into every PR; touches zero Protected Boundaries (`plan.py`, `spec_guard.py`, `change-bar.md`, `evals/`, `scripts/` stay untouched).
- Complexity budget: +1 new file (`skills/sol-loop/templates/drift-card.html`), 0 new deps, 0 new skills; Areas touched: `Planning & Course Suite`, `PR & Review Suite`.
- Simpler shape rejected: Editing `plan.py` to add a custom Complexity Budget renderer and editing `change-bar.md` to mandate drift cards — rejected because both are accepted Protected Boundaries, `plan.py` is already >1,000 lines and already renders header bullets in `<dl class="meta">`, and `sol-loop` + `file-pr` can own the drift report directly.
- Deletes: None (additive; replaces bare `DRIFT: ok` with a 1-line architectural fit note and reuses `course_parser.py` lazily instead of duplicating `COURSE.md` table parsing).

## Goal

Shift complexity and purpose defense upstream so over-engineered shapes are caught **before** code is written, then verify plan-vs-reality and show architectural impact on every PR without extra LLM review rounds. Add a 4-line Shape & Complexity Budget header, a proportional 1-round independent Plan Challenge, and a mid-build sprawl circuit breaker to `planf3`; extend `footprint.py` with course Area Map joining, plan-vs-actual file checks, a collapsible PR `<details>` Markdown summary, and a zero-token T3 Code HTML Drift Card rendered automatically on every `sol-loop`, `full-send`, and `half-send` run.

## Acceptance criteria

- [ac-plan-budget] `skills/planf3/templates/plan.md`, `skills/planf3/SKILL.md`, and `skills/planf3/workflows/create-plan.md` define four concise Shape & Complexity Budget header bullets (`Course fit`, `Complexity budget`, `Simpler shape rejected`, `Deletes`) that `plan.py validate` accepts and `plan.py render --target t3` displays at the top of the HTML review view with zero edits to `skills/planf3/scripts/plan.py`. Combined size of `skills/planf3/SKILL.md`, `create-plan.md`, and `templates/plan.md` stays at or under `12,000` bytes.
- [ac-plan-challenge] `skills/planf3/workflows/create-plan.md` Step 5 defines a proportional 1-round **Independent Plan Challenge** (triggered automatically when a plan has `>1` phase, adds a runtime dependency, creates a new module/directory or unmapped Area, or crosses `>1` `COURSE.md` Area; skipped for small 1-phase plans with `0` new deps and `<= 3` files inside one Area): sends the draft plan and accepted `specs/COURSE.md` to one independent non-writer provider (`delegate_task` in T3 Code, read-only, 1 round) to challenge North Star/Non-Goal fit, propose a simpler shape, and flag shallow/pass-through/wrong-layer designs, folding accepted cuts into the plan and placing contested alternatives in `Open decisions` (or recording `Plan challenge: skipped` if no independent provider is reachable).
- [ac-build-breaker] `skills/planf3/workflows/build-plan.md` adds a mid-build **Sprawl Circuit Breaker** under `Implementing a task`: when implementation requires unplanned new files, an unrequested runtime dependency, or touching an Area not declared in the plan, stop and test whether the shape should be simplified/reframed instead of silently appending an Amendment and bolting patches on; escalate to the user (or mark `[f]` in unattended builds when an unrequested dependency or protected boundary is hit).
- [ac-footprint-drift] `skills/sol-loop/scripts/footprint.py` (Python 3.9+, stdlib only) extends `--json` and adds `--plan <path>`, `--markdown`, `--render-t3 <out.html>`, `--reviewer "<model>|<verdict>|<drift>"` (repeatable), `--course-fit "<text>"`, and `--fixes "<text>"`: lazily imports sibling `skills/planf3/scripts/course_parser.py` when present to join touched files against `specs/COURSE.md` Area & Verification Map (per-area `+A/-D`, `unmapped_files`, touched `protected_boundaries`, degrading cleanly to top-level directory breakdown and `course: null` without a course or sibling parser); compares touched files against `--plan` declared files (`unplanned_files`); generates a concise collapsible `<details>` Markdown summary (`--markdown`); and renders a self-contained T3-theme HTML Drift Card from `skills/sol-loop/templates/drift-card.html` (`--render-t3`, using `:root` theme CSS variables, zero `vh` or `height:100%`, HTML-escaped untrusted text). Covered by passing unit tests in `skills/sol-loop/evals/test_footprint.py`.
- [ac-sol-loop-drift-card] `skills/sol-loop/SKILL.md` passes `--plan <spec>` to `footprint.py` when a bound plan is supplied, upgrades the round-1 brief's `DRIFT:` reply line to require a 1-line architectural/course fit rationale even on `ok` (`DRIFT: ok (<1-line fit note>) | warn: <why>`), and in Step 5 renders the T3 Code HTML Drift Card via `footprint.py --render-t3 <scratch-html>` + `html_preview` + `html_render` on every completed or stuck run in T3 Code and emits the `--markdown` `<details>` summary for PR descriptions. Stays at or under `210` lines and touches zero Protected Boundaries.
- [ac-pr-drift-summary] `skills/file-pr/SKILL.md`, `skills/full-send/SKILL.md`, and `skills/half-send/SKILL.md` embed the compact collapsible `<details>` Architecture & Course Drift block right above `Footprint:` and `Review:` (preserving the problem-first opening at the top of the PR description), pass the linked plan path into `sol-loop` / `footprint.py`, and render the T3 Code HTML Drift Card on every `full-send` / `half-send` run (including pause/handoff runs) without writing HTML into the repo.
- [ac-evals-docs-boundaries] Behavioral eval cases cover the new plan-time defense and PR drift report across `planf3`, `sol-loop`, `file-pr`, `full-send`, and `half-send` while preserving every existing case ID; `README.md` briefly notes the plan-time challenge and PR drift card; zero Protected Boundaries from `specs/COURSE.md` (`change-bar.md`, `evals/`, `scripts/`, `plan.py`, `spec_guard.py`) are modified; `node evals/scripts/validate-cases.mjs`, `python3 -m unittest evals/scripts/test_validate_cases.py`, all repository skill unit test suites, and `python3 skills/project-course/scripts/check_drift.py --repo-root .` exit `0`.

Non-goals: Modifying any accepted Protected Boundary (`skills/sol-loop/references/change-bar.md`, `evals/`, `scripts/`, `skills/planf3/scripts/plan.py`, `skills/planf3/scripts/spec_guard.py`); creating a new standalone skill; adding a third reviewer or extra round to `sol-loop`; letting LLMs hand-author drift-card HTML; committing rendered HTML files into the repository; running live paid model evals without separate approval.

Constraints: Python 3.9+ standard library only (zero third-party runtime dependencies). Keep `planf3`'s Create Plan payload (`SKILL.md` + `create-plan.md` + `templates/plan.md`) <= `12,000` bytes. Keep `sol-loop/SKILL.md` <= `210` lines and `file-pr`/`full-send`/`half-send` edits <= `15` net added lines each. Drift-card HTML must follow T3 `html_render` rules (no outer card/background/side padding, no `vh` or `height:100%`, use theme CSS variables on `:root`, fluid 728px desktop / 360px mobile width, HTML-escape all interpolated fields). Public repository: keep local usernames and absolute home paths out of committed files.

Open decisions: none.

## Phase 1: Proactive plan-time simplicity defense (planf3)

Add the Complexity Budget header, proportional 1-round Independent Plan Challenge, and mid-build Sprawl Circuit Breaker to `planf3` without touching `plan.py`.

### [x] task-planf3-budget-and-challenge: Add Complexity Budget header and Independent Plan Challenge to planf3

- Serves: ac-plan-budget, ac-plan-challenge
- Files: `skills/planf3/templates/plan.md`, `skills/planf3/SKILL.md`, `skills/planf3/workflows/create-plan.md`
- Add the four concise Shape & Complexity Budget header bullets (`Course fit`, `Complexity budget`, `Simpler shape rejected`, `Deletes`) to `skills/planf3/templates/plan.md` and mention them in `skills/planf3/SKILL.md` (1–2 lines).
- Update `skills/planf3/workflows/create-plan.md`:
  - Step 3: instruct filling the four header bullets from the tasks and accepted `specs/COURSE.md` (counting `(new)` files, runtime deps, flags, Areas touched, and naming the simplest rejected shape).
  - Step 5: add the proportional 1-round **Independent Plan Challenge** (trigger: `>1` phase, new runtime dep, new module/dir or unmapped Area, or `>1` `COURSE.md` Area; skip: 1-phase plan with `0` new deps and `<= 3` files inside one Area). Specify the compact read-only delegate brief (3 questions: North Star/Non-Goal tension, one structurally simpler alternative, shallow/pass-through/wrong-layer red flags), folding accepted cuts before Step 6, moving contested alternatives to `Open decisions`, and graceful `Plan challenge: skipped (no independent provider)` fallback.
- Verify the combined byte count of `SKILL.md` + `create-plan.md` + `templates/plan.md` stays `<= 12000` bytes and `plan.py validate` + `plan.py render --target t3` work cleanly on `templates/plan.md` with zero changes to `plan.py`.
- Check (agent): `PY=$(command -v python3); "$PY" --version </dev/null >/dev/null 2>&1 || PY=$(uv python find 3.13 2>/dev/null || uv python find 3.11); bytes=$(wc -c < skills/planf3/SKILL.md); bytes=$((bytes + $(wc -c < skills/planf3/workflows/create-plan.md))); bytes=$((bytes + $(wc -c < skills/planf3/templates/plan.md))); echo "create-plan-bytes=$bytes"; test "$bytes" -le 12000 && for t in 'Course fit:' 'Complexity budget:' 'Simpler shape rejected:' 'Deletes:'; do grep -qF "$t" skills/planf3/templates/plan.md || { echo "missing template: $t"; exit 1; }; done && for t in 'Independent Plan Challenge' 'delegate_task' 'Open decisions' 'Course fit'; do grep -qiF "$t" skills/planf3/workflows/create-plan.md || { echo "missing create-plan: $t"; exit 1; }; done && "$PY" skills/planf3/scripts/plan.py validate skills/planf3/templates/plan.md && tmp=$(mktemp -t pf3-tpl.XXXXXX.html) && "$PY" skills/planf3/scripts/plan.py render skills/planf3/templates/plan.md --target t3 --out "$tmp" && grep -qF 'Course fit' "$tmp" && grep -qF 'Complexity budget' "$tmp" && rm -f "$tmp" && "$PY" -m unittest skills/planf3/evals/test_plan.py`
- Expect: exit 0; combined Create Plan bytes <= 12,000, all four Complexity Budget bullets appear in `templates/plan.md` and in untouched `plan.py render --target t3` HTML output, Independent Plan Challenge rules appear in `create-plan.md`, template validates, and all `planf3` unit tests pass.
- Evidence: create-plan-bytes=11397 (<=12000), 4 Complexity Budget bullets verified in template and untouched plan.py render --target t3 HTML, Independent Plan Challenge verified in create-plan.md, template VALID, unittest test_plan.py 50 OK (1 skipped): exit 0.

### [x] task-planf3-sprawl-breaker: Add mid-build Sprawl Circuit Breaker to build-plan.md

- Serves: ac-build-breaker
- Files: `skills/planf3/workflows/build-plan.md`
- Under `## Implementing a task` in `skills/planf3/workflows/build-plan.md`, add a concise **Sprawl circuit breaker** paragraph: if building a task starts requiring unplanned new files, an unrequested runtime dependency, or editing an Area outside the plan's `Complexity budget`, pause to test whether the underlying shape is wrong (simplify or subtract before bolting code on); escalate to the user (or mark `[f]` in unattended builds when an unrequested dependency or protected boundary is hit) instead of silently logging an Amendment and pushing forward.
- Check (agent): `for t in 'Sprawl circuit breaker' 'unplanned new files' 'unrequested runtime dependency' 'Area'; do grep -qiF "$t" skills/planf3/workflows/build-plan.md || { echo "missing: $t"; exit 1; }; done && echo ok`
- Expect: exit 0 and prints `ok`; `build-plan.md` contains the mid-build sprawl circuit breaker rules cleanly under `Implementing a task`.
- Evidence: build-plan.md sprawl circuit breaker grep check: exit 0, printed ok.

## Phase 2: Course-aware footprint, PR `<details>` summary, and T3 HTML Drift Card

Extend `footprint.py` and add a static T3 theme HTML template so both the PR description block and the T3 Code Drift Card are generated deterministically from one pass with zero extra LLM tokens.

### [x] task-footprint-drift-report: Extend footprint.py with course Area Map join, plan-vs-actual check, Markdown block, and T3 HTML renderer

- Serves: ac-footprint-drift
- Files: `skills/sol-loop/templates/drift-card.html` (new), `skills/sol-loop/scripts/footprint.py`, `skills/sol-loop/evals/test_footprint.py`
- Create `skills/sol-loop/templates/drift-card.html` following T3 `html_render` rules: no outer page background, border, banner, or side padding; no `vh` or `height:100%`; theme CSS variables on `:root` (`--foreground`, `--muted-foreground`, `--card`, `--border`, `--success`, `--warning`, `--destructive`, `--radius`, `--font-sans`, `--font-mono`); responsive fluid layout for 728px desktop and 360px mobile showing verdict pill, Course fit, per-Area LOC impact bars (plus unmapped files & unplanned plan files when present), tripwires/shortcuts, and reviewers' `DRIFT:` rationales.
- Extend `skills/sol-loop/scripts/footprint.py`:
  - Lazily import sibling `../../planf3/scripts/course_parser.py` when present and `specs/COURSE.md` exists to join touched files against `Area & Verification Map` (computing per-area `+A/-D`, `unmapped_files`, touched `protected_boundaries`, and `north_star`), degrading cleanly to top-level directory breakdown and `course: null` when no course or sibling parser exists.
  - Add `--plan <path>` to extract declared `- Files:` paths (ignoring the plan file itself) and report `unplanned_files` (files touched in the diff that were not declared in the plan).
  - Add `--reviewer "<model>|<verdict>|<drift>"` (repeatable), `--course-fit "<text>"`, `--fixes "<text>"`, `--markdown` (prints a compact collapsible `<details>` Architecture & Course Drift Markdown block), and `--render-t3 <out.html>` (fills `templates/drift-card.html` with HTML-escaped data and writes the file, printing the output path or JSON when `--json` is also passed).
  - Preserve existing default `Footprint:` output line and JSON fields without breaking any existing caller.
- Add unit tests in `skills/sol-loop/evals/test_footprint.py` covering: course Area Map joining + unmapped files + protected boundary hits; graceful fallback without `COURSE.md`; `--plan` unplanned-file detection; `--markdown` `<details>` output; `--render-t3` HTML generation (verifying HTML escaping of `<script>`, CSS theme vars, zero `vh`/`height:100%`, reviewer rows, and area bars); and backward compatibility of default CLI output.
- Check (agent): `PY=$(command -v python3); "$PY" --version </dev/null >/dev/null 2>&1 || PY=$(uv python find 3.13 2>/dev/null || uv python find 3.11); test -f skills/sol-loop/templates/drift-card.html && ! grep -qiE 'height\s*:\s*100%|[0-9]+vh\b' skills/sol-loop/templates/drift-card.html && "$PY" -m unittest -v skills/sol-loop/evals/test_footprint.py`
- Expect: exit 0; all unit tests pass covering course Area Map joining, unmapped files, `--plan` unplanned detection, `--markdown`, `--render-t3` HTML safety/layout constraints, and existing footprint tests.
- Evidence: Post-X10-fix unittest test_footprint.py on Python 3.11 (10 OK, confirming no f-string backslash SyntaxError) and Python 3.13 (10 OK); exit 0.

## Phase 3: Wire always-on T3 Drift Card and PR `<details>` block into daily PR skills

Connect `sol-loop`, `file-pr`, `full-send`, and `half-send` to the new 1-line `DRIFT:` rationale, `<details>` PR summary, and always-on T3 Code HTML Drift Card.

### [x] task-sol-loop-drift-wiring: Upgrade sol-loop DRIFT rationale and always-on T3 HTML Drift Card rendering

- Serves: ac-sol-loop-drift-card
- Files: `skills/sol-loop/SKILL.md`
- In Step 1, pass `--plan <spec>` to `scripts/footprint.py` when a linked plan path is supplied.
- In the round-1 brief reply format, require a concise 1-line architectural/course fit rationale even when `ok`: `DRIFT: ok (<1-line fit note>) | warn: <purpose stretch, architectural leak, or compounding tangle>`.
- In Step 5, require running `scripts/footprint.py` with `--reviewer` entries (one per reviewer) and `--markdown` (to produce the PR `<details>` block) plus, in T3 Code, `--render-t3 <scratch-html>` followed by `html_preview` and `html_render` on every completed or stuck `sol-loop` run (never writing HTML into the repository).
- Keep `skills/sol-loop/SKILL.md` `<= 210` lines.
- Check (agent): `f=skills/sol-loop/SKILL.md; m=0; for t in '--plan' '--render-t3' '--markdown' '--reviewer' 'html_preview' 'html_render' '1-line fit note' 'SCOPE: ok' 'UNREVIEWED'; do grep -qiF -- "$t" "$f" || { echo "missing: $t"; m=1; }; done; test "$(wc -l < "$f")" -le 210 && test "$m" -eq 0 && echo ok`
- Expect: exit 0 and prints `ok`; `sol-loop/SKILL.md` is at most 210 lines and contains the 1-line `DRIFT:` rationale, `--plan`/`--markdown`/`--render-t3` wiring, and `html_preview`/`html_render` rule.
- Evidence: Post-R1-fix sol-loop/SKILL.md check (incl. S1 all exits routed through Step 5 drift report): exit 0, <=210 lines.

### [x] task-pr-skills-drift-wiring: Embed PR `<details>` summary and T3 Drift Card in file-pr, full-send, and half-send

- Serves: ac-pr-drift-summary
- Files: `skills/file-pr/SKILL.md`, `skills/full-send/SKILL.md`, `skills/half-send/SKILL.md`
- Update `skills/file-pr/SKILL.md` (<= 78 lines) to specify the description order: problem-first opening, then the collapsible `<details>` Architecture & Course Drift summary (from `footprint.py --markdown`), then `Footprint:`, then `Review:`, then the model and harness line.
- Update `skills/full-send/SKILL.md` (<= 176 lines) and `skills/half-send/SKILL.md` (<= 76 lines) to pass any linked plan to `sol-loop` / `footprint.py`, include the `<details>` block in the PR description, and confirm the T3 Code HTML Drift Card is rendered on every run (including pause-class escalations and handoffs) using a scratch path outside the repo.
- Check (agent): `m=0; for t in '<details>' 'Footprint:' 'Review:'; do grep -qF -- "$t" skills/file-pr/SKILL.md || { echo "file-pr missing: $t"; m=1; }; done; for t in '<details>' 'Drift Card' 'plan'; do grep -qiF -- "$t" skills/full-send/SKILL.md || { echo "full-send missing: $t"; m=1; }; done; for t in '<details>' 'Drift Card'; do grep -qiF -- "$t" skills/half-send/SKILL.md || { echo "half-send missing: $t"; m=1; }; done; test "$(wc -l < skills/file-pr/SKILL.md)" -le 78 && test "$(wc -l < skills/full-send/SKILL.md)" -le 176 && test "$(wc -l < skills/half-send/SKILL.md)" -le 76 && test "$m" -eq 0 && node evals/scripts/validate-cases.mjs`
- Expect: exit 0; all three skills meet the line caps and drift-summary/card contracts, and `validate-cases.mjs` passes with zero broken links.
- Evidence: Post-R1-fix shipping skills check (incl. S2 file-pr standalone drift generation & S5 single-owner Drift Card rendering) + validate-cases.mjs: exit 0, within line caps, VALID 30 skills / 185 cases.

## Phase 4: Behavioral evals, documentation, and protected-boundary verification

Add eval coverage for every new rule, update `README.md`, and prove no Protected Boundaries were touched.

### [x] task-evals-and-docs: Add eval cases across touched skills and update README.md

- Serves: ac-evals-docs-boundaries
- Files: `skills/planf3/evals/evals.json`, `skills/sol-loop/evals/evals.json`, `skills/file-pr/evals/evals.json`, `skills/full-send/evals/evals.json`, `skills/half-send/evals/evals.json`, `README.md`
- Add behavioral eval cases (keeping all existing case IDs unchanged):
  - `planf3-complexity-budget-and-challenge`: structural multi-phase plan includes the 4 Shape & Complexity Budget header bullets and runs the 1-round independent Plan Challenge against `specs/COURSE.md`, folding a simpler shape into the plan (and verifying a small 1-phase plan with 0 new deps skips the challenge).
  - `planf3-build-sprawl-breaker`: implementing a task that requires an unplanned new file and unrequested runtime dependency triggers the mid-build Sprawl Circuit Breaker instead of silently appending an Amendment.
  - `sol-loop-drift-card-and-details`: passes `--plan`, gets 1-line `DRIFT: ok (<fit note>)` rationales from both reviewers, renders the T3 Code HTML Drift Card via `footprint.py --render-t3 <scratch>` + `html_preview` + `html_render`, and produces the `--markdown` `<details>` block.
  - `file-pr-drift-details`: places the collapsible `<details>` Architecture & Course Drift block above `Footprint:` and `Review:` while keeping the problem-first opening at the top.
  - `full-send-drift-card-every-run`: renders the T3 Code HTML Drift Card and includes the `<details>` block in the PR description on a clean run (and renders the card before pausing on a `DRIFT: warn`).
  - `half-send-drift-card-handoff`: renders the T3 Code HTML Drift Card and includes the `<details>` block in the PR description before handing off.
- Update `README.md` (`PR workflow` and `Project course` paragraphs) with concise mentions of the plan-time Complexity Budget / Independent Plan Challenge and the PR `<details>` + T3 HTML Drift Card.
- Check (agent): `m=0; for id in planf3-complexity-budget-and-challenge planf3-build-sprawl-breaker sol-loop-drift-card-and-details file-pr-drift-details full-send-drift-card-every-run half-send-drift-card-handoff; do grep -rqF "\"$id\"" skills/*/evals/evals.json || { echo "missing eval: $id"; m=1; }; done; grep -qi 'drift card' README.md || { echo "README missing drift card"; m=1; }; test "$m" -eq 0 && node evals/scripts/validate-cases.mjs`
- Expect: exit 0; all 6 new eval case IDs exist, `README.md` documents the drift card, and `validate-cases.mjs` prints `VALID: 30 skills` with at least `185` cases (baseline 179 + 6) and zero broken links.
- Evidence: All 6 new eval IDs + README drift card verified; validate-cases.mjs VALID (30 skills, 185 cases, 555 runs); test_validate_cases.py 4 OK: exit 0.

## Validation

- Check (agent): `node evals/scripts/validate-cases.mjs && PY=$(command -v python3); "$PY" --version </dev/null >/dev/null 2>&1 || PY=$(uv python find 3.13 2>/dev/null || uv python find 3.11); "$PY" -m unittest evals/scripts/test_validate_cases.py`
- Expect: exit 0; 30 skills and >= 185 eval cases validate cleanly with zero broken links.
- Evidence: node evals/scripts/validate-cases.mjs (VALID: 30 skills, 185 cases, 555 runs) && unittest evals/scripts/test_validate_cases.py (Ran 4 tests OK): exit 0.
- Check (agent): `PY=$(command -v python3); "$PY" --version </dev/null >/dev/null 2>&1 || PY=$(uv python find 3.13 2>/dev/null || uv python find 3.11); "$PY" -m unittest skills/planf3/evals/test_plan.py skills/planf3/evals/test_legacy_html.py skills/planf3/evals/test_spec_guard.py skills/project-course/evals/test_check_drift.py skills/babysit-pr/evals/test_pr_wait.py skills/sol-loop/evals/test_footprint.py`
- Expect: exit 0; all 6 skill unit test suites pass.
- Evidence: unittest test_plan, test_legacy_html, test_spec_guard, test_check_drift, test_pr_wait, test_footprint: exit 0, Ran 155 tests in 36.244s OK (skipped=1).
- Check (agent): `PY=$(command -v python3); "$PY" --version </dev/null >/dev/null 2>&1 || PY=$(uv python find 3.13 2>/dev/null || uv python find 3.11); "$PY" skills/project-course/scripts/check_drift.py --repo-root . && git diff --name-only origin/main -- skills/sol-loop/references/change-bar.md evals/ scripts/ skills/planf3/scripts/plan.py skills/planf3/scripts/spec_guard.py | wc -l | grep -qx '[[:space:]]*0'`
- Expect: exit 0; `check_drift.py` passes with 0 failures and zero Protected Boundaries from `specs/COURSE.md` are modified.
- Evidence: check_drift.py --repo-root . PASS (0 failures) && git diff --name-only origin/main on 5 Protected Boundaries returned 0 files: exit 0.
- Check (agent): `PY=$(command -v python3); "$PY" --version </dev/null >/dev/null 2>&1 || PY=$(uv python find 3.13 2>/dev/null || uv python find 3.11); tmp=$(mktemp -t drift-card-smoke.XXXXXX.html); scoped=(README.md specs/proactive-simplicity-and-pr-drift-report.plan.md skills/planf3 skills/sol-loop skills/file-pr skills/full-send skills/half-send); "$PY" skills/sol-loop/scripts/footprint.py --base origin/main --paths "${scoped[@]}" --plan specs/proactive-simplicity-and-pr-drift-report.plan.md --reviewer "gpt-6.2-sol|APPROVE|ok (serves North Star; zero protected edits)" --reviewer "claude-opus-5-5|APPROVE|ok (reuses course_parser and plan.py header rendering)" --markdown && "$PY" skills/sol-loop/scripts/footprint.py --base origin/main --paths "${scoped[@]}" --plan specs/proactive-simplicity-and-pr-drift-report.plan.md --reviewer "gpt-6.2-sol|APPROVE|ok (serves North Star; zero protected edits)" --render-t3 "$tmp" && test -s "$tmp" && rm -f "$tmp"`
- Expect: exit 0; dogfoods `--markdown` and `--render-t3` against this repository's real `specs/COURSE.md` and scoped plan files, printing a valid `<details>` block and writing a non-empty T3 HTML Drift Card.
- Evidence: footprint.py --markdown and --render-t3 smoke test against specs/COURSE.md and scoped plan files: exit 0, valid <details> and non-empty HTML.
- Check (owner): Visual review of the rendered T3 Code HTML Drift Card in dark and light appearance (`html_preview`) and live evaluation of the Independent Plan Challenge on a real multi-phase feature plan.
- Expect: Drift Card is legible on desktop (728px) and mobile (360px) in both appearances with zero console errors, and the 1-round Plan Challenge surfaces concrete architectural simplifications without stalling small plans.
- Evidence: Not run.

## Notes

### End-to-end proactive flow

```mermaid
flowchart LR
  C["planf3 create-plan"] -->|"Complexity Budget header"| X{"Structural plan?"}
  X -->|">1 phase / new dep / new module / >1 Area"| CH["1-round Independent Plan Challenge vs COURSE.md"]
  X -->|"Small 1-phase, <=3 files, 0 deps"| V["plan.py render (budget at top)"]
  CH -->|"Fold cuts or list in Open decisions"| V
  V --> B["planf3 build-plan"]
  B -->|"Unplanned file / dep / Area"| SB["Mid-build Sprawl Circuit Breaker"]
  B --> S["sol-loop + footprint.py --plan"]
  S -->|"Both reviewers: DRIFT ok (1-line note) | warn"| R["Zero-token render: PR <details> + T3 HTML Drift Card"]
```

### Key design choices

1. **Zero Protected Boundary edits:** Per accepted `specs/COURSE.md`, `skills/planf3/scripts/plan.py`, `skills/planf3/scripts/spec_guard.py`, `skills/sol-loop/references/change-bar.md`, `evals/`, and `scripts/` are Protected Boundaries. `plan.py` already parses any `- Key: value` header bullet and renders it in `<dl class="meta">` at the top of `plan.py render`, so adding the 4 Shape & Complexity Budget bullets requires zero changes to `plan.py`.
2. **Lazy sibling reuse of `course_parser.py`:** `footprint.py` checks for `../../planf3/scripts/course_parser.py` and imports `parse_course` + `protected_paths` + `match_protected_path` when present (avoiding duplicate `COURSE.md` parsing logic), and degrades cleanly to top-level directory breakdown with `course: null` when `planf3` or `specs/COURSE.md` is absent.
3. **Always-on T3 Drift Card (#1) with zero LLM HTML tokens:** Rendered deterministically by `footprint.py --render-t3 <scratch-path>` from `skills/sol-loop/templates/drift-card.html`, then shown via `html_preview` + `html_render` at the end of every `sol-loop`, `full-send`, and `half-send` run (and before pausing on a `DRIFT: warn` or unrequested dependency). Rendered HTML always goes to a scratch/temp path, never committed to the repository.
4. **Proportional Independent Plan Challenge:** Keeps small tasks fast (1-phase, `0` new deps, `<= 3` files inside one Area skips the challenge) while putting an independent non-writer provider in front of structural plans before any code is written. If no independent provider is reachable, the plan is not blocked — Notes records `Plan challenge: skipped (no independent provider)`.
5. **Milestone bookkeeping:** When starting the build, add Milestone `M8` in `specs/COURSE.md` linked to `specs/proactive-simplicity-and-pr-drift-report.plan.md` (pure bookkeeping, exempt from governed-text approval).

## Amendments

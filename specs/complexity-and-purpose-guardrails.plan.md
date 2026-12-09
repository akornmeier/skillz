# Plan: Complexity and purpose guardrails across the daily PR and course workflow

- Created: 2026-12-09
- Milestone: none
- Refs: skills/sol-loop/references/change-bar.md, skills/sol-loop/SKILL.md, skills/file-pr/SKILL.md, skills/full-send/SKILL.md, skills/half-send/SKILL.md, skills/planf3/workflows/create-plan.md, skills/planf3/workflows/build-plan.md, skills/project-course/SKILL.md, skills/project-course/workflows/drift-audit.md, skills/project-course/scripts/check_drift.py
- Status: active

## Goal

Prevent creeping code complexity and overarching-purpose dilution across evolving repositories without adding new skills or stalling routine PRs. Upgrade the existing daily loop (`planf3` → `change-bar` → `sol-loop` → `file-pr` / `full-send` / `half-send` → `project-course`) with three lightweight controls: upstream purpose and cut/reuse checks during planning; concrete-replacement structural review, inline course alignment, and deterministic diff footprint tripwires on every PR (pausing `full-send` on unrequested runtime dependencies or `DRIFT: warn`, while logging 1,000-line file crossings as warn-only); and periodic cross-PR complexity tracking in `project-course` drift audits.

## Acceptance criteria

- [ac-footprint] `skills/sol-loop/scripts/footprint.py` (Python 3.9+, standard library only) computes a deterministic diff footprint against `--base <ref>` covering added/deleted/net lines, changed and new file counts, added runtime dependencies across `package.json`, `pyproject.toml`, `requirements*.txt`, `Cargo.toml`, and `go.mod`, touched code files crossing or growing past `--max-lines` (default `1000`, skipping lockfiles, minified assets, and `specs/*.plan.md`), and added `simplicity:` or `ponytail:` shortcut comments (flagging any missing an upgrade trigger). It prints a single `Footprint:` summary line by default and structured JSON with `--json`, exits `0` on success (even when tripwires fire) and `2` on bad input or git errors, and passes its unit suite in `skills/sol-loop/evals/test_footprint.py`.
- [ac-change-bar] `skills/sol-loop/references/change-bar.md` keeps its `# Change bar` title and exact four `##` sections/anchors (`#independent-review`, `#review-line`, `#check-tiers`, `#scope-simplicity-tests`), stays at most `120` lines, and updates `#scope-simplicity-tests` with: the ordered simplicity ladder (need/purpose → repo reuse → stdlib/native → installed dep → minimum new code), "simpler resulting code beats smallest diff" (root-cause fixes and deleting branches in touched files are in scope), the `simplicity: <ceiling>; <upgrade trigger>` shortcut comment rule, running `footprint.py` before round 1 and before push, and the split systemic-tripwire policy (pause and ask on unrequested runtime dependency or `DRIFT: warn`; warn-only on 1,000-line crossings).
- [ac-sol-loop-brief] `skills/sol-loop/SKILL.md` runs `footprint.py` during Step 1, includes the `Footprint:` line and (when `specs/COURSE.md` exists) an inline `Course:` block (accepted North Star, relevant Non-Goals, touched-area Invariants) in the round-1 brief, promotes diff-introduced local over-engineering (unneeded new dependency, duplicated repo helper or stdlib, single-implementation abstraction or pass-through wrapper, ad-hoc branching in a busy flow, wrong-layer logic, or violation of an accepted Non-Goal/Decision/Invariant) to `should` findings tagged with `delete`, `reuse`, `stdlib`/`native`, `yagni`, `wrong-layer`, or `spaghetti-branch` and a mandatory concrete replacement, and adds a `DRIFT: ok | warn: <why>` reply line to surface purpose or systemic complexity drift without forcing drive-by refactors.
- [ac-pr-and-send] `skills/file-pr/SKILL.md`, `skills/full-send/SKILL.md`, and `skills/half-send/SKILL.md` place the `Footprint:` line in the PR description above `Review:` without replacing the problem-first opening; `full-send` pauses via the question tool (using the change bar's trade-off summary) when a PR adds an unrequested runtime dependency or receives a `DRIFT: warn`, while treating a 1,000-line file crossing as warn-only in the PR description and final report; `half-send` hands off Blocked on pause-class tripwires and reports warn-only tripwires under remaining risks; no routine PR edits `specs/COURSE.md` solely to log a file-size warning.
- [ac-planf3-prevention] `skills/planf3/workflows/create-plan.md` Step 5 adds explicit **Purpose fit** (check North Star and Non-Goals; put purpose stretches in Open decisions) and **Cut/reuse** (check whether repo helpers, stdlib/platform features, or a simpler shape eliminate tasks, files, dependencies, or flags) review bullets; `skills/planf3/workflows/build-plan.md` Step 8 notes recommending a `project-course` drift audit when a milestone moves to `Done`.
- [ac-drift-complexity] `skills/project-course/scripts/check_drift.py` remains read-only, standard library only, with zero git/shell commands and unchanged default behavior and JSON top-level keys (`ok`, `course_file`, `certain`, `summary`), and adds `--complexity` (with `--max-lines`, default `1000`) to emit `Certain` warnings for `oversized-file`, `shortcut-marker`, and `shortcut-no-trigger` (matching `#`, `//`, `--`, `/*`, `<!--` comments prefixed `simplicity:` or `ponytail:`, skipping prose, lockfiles, generated/vendor directories, and gitignored directories). `skills/project-course/workflows/drift-audit.md` and `skills/project-course/SKILL.md` run `--complexity` in Step 1 (`Certain`), add a ranked cuttable-bloat and purpose-fit hunt in Step 2 (`Evidence`) naming `/thermo-nuclear-code-quality-review` for flagged hotspots, and add per-area net LOC/file delta and manifest dependency additions since `Verified:` in Step 3 (`Inference`), all covered by `skills/project-course/evals/test_check_drift.py`.
- [ac-evals-and-docs] New behavioral eval cases cover the added guardrails in `sol-loop`, `full-send`, `half-send`, `file-pr`, `planf3`, and `project-course` while keeping all existing cases intact; `README.md` adds `skills/sol-loop/evals/test_footprint.py` to its Validation command and documents the complexity and purpose guardrails; `node evals/scripts/validate-cases.mjs`, `python3 -m unittest evals/scripts/test_validate_cases.py`, all repository Python unit test suites, and `python3 skills/project-course/scripts/check_drift.py --repo-root .` exit `0`.

Non-goals: Creating a new standalone skill; adopting Ponytail's persistent persona, intensity levels (`lite`/`full`/`ultra`), or `shrink` code-golf tag; adding a third `sol-loop` reviewer or extra review rounds; running live paid model evals without separate approval; modifying gitignored vendor skills (`skills/sentry-cli/`, `skills/synced/`); editing `specs/COURSE.md` during routine PRs to log file-size warnings; refactoring existing >1,000-line scripts (`plan.py`, `spec_guard.py`) as part of this plan.

Constraints: Standard library Python 3.9+ only for scripts (`check_drift.py` runs zero git or shell commands). Preserve `skills/sol-loop/references/change-bar.md`'s four section anchors (`#independent-review`, `#review-line`, `#check-tiers`, `#scope-simplicity-tests`), which seven sibling skills link. Keep edits to everyday `SKILL.md` files lean (target under 35 net added lines per `SKILL.md`). Public repository: keep usernames and absolute home paths out of committed files.

Open decisions: none.

## Phase 1: Deterministic footprint and shared change bar

Build the zero-dependency diff footprint script first so the shared change bar and downstream skills reference a verified command and output format.

### [x] task-footprint-script: Add deterministic diff footprint script and unit tests

- Serves: ac-footprint
- Files: `skills/sol-loop/scripts/footprint.py` (new), `skills/sol-loop/evals/test_footprint.py` (new)
- Implement `footprint.py` with `--base <ref>`, `--repo-root <dir>` (default `.`), optional `--paths <path>...`, `--max-lines <n>` (default `1000`), and `--json`.
- Read `git diff --numstat <base>` plus untracked non-ignored files in scope (`git ls-files --others --exclude-standard`), computing `added`, `deleted`, `net`, `files_changed`, and `new_files`.
- Detect runtime dependencies added relative to `<base>` in `package.json` (`dependencies`), `pyproject.toml` (`[project].dependencies` and `[tool.poetry.dependencies]`, using `tomllib` when available with a Python 3.9/3.10 fallback), `requirements*.txt`, `Cargo.toml` (`[dependencies]`), and `go.mod` (`require`, skipping `// indirect`).
- Detect touched code/text files crossing `max_lines` (from `<= max_lines` or absent at `<base>` to `> max_lines`) or growing while already over `max_lines`, skipping binary files, lockfiles, `*.min.*`, and `specs/*.plan.md`.
- Detect added comment lines prefixed `simplicity:` or `ponytail:` (comment markers `#`, `//`, `--`, `/*`, `<!--`) and flag any missing an upgrade trigger.
- Print one canonical `Footprint:` line by default (or JSON with `--json`, including `line` and `tripwires`), exiting `0` on success and `2` on invalid args or git failure.
- Write isolated `unittest` coverage in `skills/sol-loop/evals/test_footprint.py` using temporary git repositories for clean diffs, new runtime deps across manifests, 1,000-line crossings and skipped lockfiles/plans, shortcut markers with and without triggers, `--paths` scoping, `--json`, and exit `2` error cases.
- Check (agent): `python3 -m unittest skills/sol-loop/evals/test_footprint.py`
- Expect: exit 0; all unit tests pass, exercising net LOC, new files, manifest dependency diffs, 1,000-line threshold crossings, shortcut-marker detection, `--json` output, and exit 2 error handling.
- Evidence: Post-R1-fix unittest test_footprint.py: exit 0, Ran 7 tests OK (including tab-separated go.mod require S2 and ++ hunk line-number X5, both observed failing before fix).

### [x] task-change-bar: Upgrade change-bar.md with simplicity ladder, footprint, and split tripwires

- Serves: ac-change-bar
- Files: `skills/sol-loop/references/change-bar.md`
- Update `## Scope, simplicity, tests` without renaming or splitting any of the four `##` sections (`Independent review`, `Review line`, `Check tiers`, `Scope, simplicity, tests`) and keep the file at most `120` lines.
- Replace the unordered Simplicity bullet with: the ordered simplicity ladder (need/purpose → repo reuse → stdlib/native → installed dep → minimum new code), "simpler resulting code beats smallest diff" (root-cause fixes in shared paths and deleting branches in touched files are in scope), and the `simplicity: <ceiling>; <upgrade trigger>` comment convention for deliberate shortcuts.
- Require running `skills/sol-loop/scripts/footprint.py --base <base>` before round 1 and before each push (alongside diff checks) and putting its `Footprint:` line in the brief and PR description.
- Document the split systemic-tripwire policy: an unrequested runtime dependency (`new-dep`) or a reviewer `DRIFT: warn` pauses autonomous shipping with the stuck summary (trade-offs and recommendation); a file crossing 1,000 lines (`over-1000`) is warn-only and logged in the PR description and report.
- Check (agent): `f=skills/sol-loop/references/change-bar.md; m=0; test "$(wc -l < "$f")" -le 120 && test "$(grep -c '^## ' "$f")" -eq 4 && test "$(grep -E '^## (Independent review|Review line|Check tiers|Scope, simplicity, tests)$' "$f" | sort -u | wc -l)" -eq 4 && grep -qx '# Change bar' "$f" && for t in 'Review: approved at' 'fails without the change' 'footprint.py' 'Footprint:' 'simplicity:' 'DRIFT: warn' '1,000' 'stdlib' 'root cause' 'warn-only'; do grep -qiF "$t" "$f" || { echo "missing: $t"; m=1; }; done && test "$m" -eq 0 && echo ok`
- Expect: exit 0 and prints `ok`; file is at most 120 lines with all four canonical section headings, preserved core change-bar rules, and every new simplicity, footprint, and split-tripwire contract token present.
- Evidence: Post-R1-fix change-bar contract check (incl. X1 shortcut-no-trigger warn-only): exit 0, 112 lines (<=120), 4 sections intact.

## Phase 2: Daily PR review, shipping, and planning loop

Wire the footprint check, concrete-replacement structural review, inline course purpose checks, and split tripwire brakes into the everyday skills.

### [x] task-sol-loop-brief: Add structural review, inline course context, and DRIFT signal to sol-loop

- Serves: ac-sol-loop-brief
- Files: `skills/sol-loop/SKILL.md`
- Refine the opening guidance so minimal fixes never defend ad-hoc hacks over a cleaner shared-path fix in touched code.
- In Step 1, run `scripts/footprint.py` against `<base>` (with scoped paths when limited) and include its `Footprint:` line in the brief; when `specs/COURSE.md` exists, extract a short inline `Course:` block (accepted North Star, relevant Non-Goals, and touched-area Invariants — never unaccepted/Inferred/`PROPOSED` text) for the round-1 brief.
- Update the round-1 reviewer brief to: add `Footprint:` and `Course:` slots; promote diff-introduced local over-engineering (unneeded new dependency, duplicated repo helper or stdlib/native feature, single-implementation abstraction or pass-through wrapper, ad-hoc branching in a busy flow, wrong-layer logic, or violating an accepted Non-Goal/Decision/Invariant) to `should`; require every structural finding to carry a tag (`delete`, `reuse`, `stdlib`/`native`, `yagni`, `wrong-layer`, `spaghetti-branch`) and a concrete replacement; and add `DRIFT: ok | warn: <why>` to the reply format.
- In Steps 3 and 5, document handling `DRIFT: warn` and unrequested `new-dep` tripwires as pause-class escalations (same trade-off ask as Stuck; record user override as waived/decided) while keeping pre-existing `over-1000` warnings non-blocking and reported.
- Keep net growth of `skills/sol-loop/SKILL.md` at or under `35` lines.
- Check (agent): `f=skills/sol-loop/SKILL.md; m=0; for t in 'footprint.py' 'Footprint:' 'Course:' 'DRIFT:' 'delete' 'reuse' 'stdlib' 'yagni' 'wrong-layer' 'spaghetti-branch' 'concrete replacement' 'SCOPE: ok' 'UNREVIEWED' 'confirmation round'; do grep -qiF "$t" "$f" || { echo "missing: $t"; m=1; }; done && test "$(wc -l < "$f")" -le 198 && test "$m" -eq 0 && echo ok`
- Expect: exit 0 and prints `ok`; `sol-loop/SKILL.md` is at most 198 lines (baseline 163 + <=35) and contains every new structural-review tag, course-context, and drift token alongside preserved review-loop contracts.
- Evidence: Post-R1-fix sol-loop contract check (incl. S1 --paths reuse in Step 3): exit 0, 181 lines (<=198).

### [x] task-pr-send-skills: Surface Footprint and enforce split tripwires in file-pr, full-send, and half-send

- Serves: ac-pr-and-send
- Files: `skills/file-pr/SKILL.md`, `skills/full-send/SKILL.md`, `skills/half-send/SKILL.md`
- Update `skills/file-pr/SKILL.md` to place the change bar's one-line `Footprint:` directly above the `Review:` line in the PR description (keeping the problem-first opening intact).
- Update `skills/full-send/SKILL.md`: in Step 3/4/7 include `Footprint:` in the PR description and final report; under `Asking the user`, add pause-class systemic tripwires (an unrequested runtime dependency from `footprint.py` or a `DRIFT: warn` from `sol-loop`, asked with trade-offs and recommendation like Stuck); state explicitly that `over-1000` file-size warnings are warn-only (reported in PR body and final report, never auto-editing `specs/COURSE.md`).
- Update `skills/half-send/SKILL.md` so pause-class systemic tripwires hand off `Blocked` with the same trade-off summary, warn-only tripwires appear under remaining risks, and routine PRs never edit `specs/COURSE.md` just for a file-size warning.
- Check (agent): `m=0; grep -qF 'Footprint:' skills/file-pr/SKILL.md || m=1; for t in 'Footprint:' 'DRIFT: warn' 'unrequested' 'warn-only' 'COURSE.md'; do grep -qiF "$t" skills/full-send/SKILL.md || { echo "full-send missing: $t"; m=1; }; done; for t in 'DRIFT' 'tripwire' 'remaining risks' 'COURSE.md'; do grep -qiF "$t" skills/half-send/SKILL.md || { echo "half-send missing: $t"; m=1; }; done; test "$(wc -l < skills/file-pr/SKILL.md)" -le 98 && test "$(wc -l < skills/full-send/SKILL.md)" -le 188 && test "$(wc -l < skills/half-send/SKILL.md)" -le 93 && test "$m" -eq 0 && node evals/scripts/validate-cases.mjs`
- Expect: exit 0; all three shipping skills include the Footprint, split-tripwire, and no-COURSE-edit-for-file-size rules within the <=35-line growth cap, and `validate-cases.mjs` passes with zero broken links.
- Evidence: Post-R1-fix shipping skills check (incl. S5 description order in file-pr) + validate-cases.mjs: exit 0, 63/161/61 lines, VALID 30 skills / 179 cases.

### [x] task-planf3-prevention: Add purpose-fit and cut/reuse checks to planf3 workflows

- Serves: ac-planf3-prevention
- Files: `skills/planf3/workflows/create-plan.md`, `skills/planf3/workflows/build-plan.md`
- In `skills/planf3/workflows/create-plan.md` Step 5 ("Review it once"), add two concise bullets: **Purpose fit** (confirm the work serves the accepted North Star or milestone without creeping into Non-Goals; put any stretch under `Open decisions`) and **Cut/reuse** (check whether existing modules, stdlib/native features, or a simpler shape eliminate a task, new file, dependency, or flag).
- In `skills/planf3/workflows/build-plan.md` Step 8 ("Course and report"), add one clause noting to recommend running a `project-course` drift audit when a milestone moves to `Done`.
- Check (agent): `grep -qi 'Purpose fit' skills/planf3/workflows/create-plan.md && grep -qi 'Cut/reuse' skills/planf3/workflows/create-plan.md && grep -qi 'drift audit' skills/planf3/workflows/build-plan.md && python3 -m unittest skills/planf3/evals/test_plan.py`
- Expect: exit 0; both workflow additions are present and all `planf3` unit tests pass.
- Evidence: grep Purpose fit/Cut/reuse/drift audit + unittest test_plan.py: exit 0, Ran 50 tests OK (skipped=1).

## Phase 3: Cross-PR complexity monitor in project-course

Extend `project-course` so periodic drift audits catch cumulative growth, aging shortcuts, and purpose dilution across merged PRs while keeping `check_drift.py` zero-git and backward-compatible.

### [x] task-drift-script: Add --complexity checks to check_drift.py and unit tests

- Serves: ac-drift-complexity
- Files: `skills/project-course/scripts/check_drift.py`, `skills/project-course/evals/test_check_drift.py`
- Add `--complexity` (boolean, default off) and `--max-lines <n>` (default `1000`, `0` disables size warnings) to `check_drift.py`, keeping zero git/shell calls and preserving exact default output and JSON top-level keys (`ok`, `course_file`, `certain`, `summary`).
- When `--complexity` is enabled, scan mapped Area Map paths (when `specs/COURSE.md` has non-empty Area Map paths) or repository code files (when no Area Map exists), skipping hidden dirs, `node_modules`, `dist`, `build`, `target`, `vendor`, `.venv`, `__pycache__`, `specs`, lockfiles, minified/binary files, and top-level directory patterns listed in `.gitignore`.
- Emit `Certain` warnings (`certain.warnings`, exit still `0`): `oversized-file` for files over `max_lines`, `shortcut-marker` for comment lines prefixed `simplicity:` or `ponytail:` with a ceiling and upgrade trigger, and `shortcut-no-trigger` when no upgrade trigger is present; ignore non-comment prose mentions.
- Add unit tests in `skills/project-course/evals/test_check_drift.py` covering default mode unchanged, `--complexity` oversized files, `simplicity:`/`ponytail:` markers with and without triggers, prose non-matches, Area Map scoping, `.gitignore` directory exclusion, and `--max-lines` overrides.
- Check (agent): `python3 -m unittest skills/project-course/evals/test_check_drift.py && python3 skills/project-course/scripts/check_drift.py --repo-root . && out="$(python3 skills/project-course/scripts/check_drift.py --repo-root . --complexity)" && printf '%s\n' "$out" && ! printf '%s\n' "$out" | grep -q 'skills/synced/'`
- Expect: exit 0; all unit tests pass, default run matches baseline warnings without complexity output, and `--complexity` exits 0 without scanning gitignored `skills/synced/`.
- Evidence: Post-R2-fix unittest test_check_drift.py (Ran 51 tests OK, incl. unanchored gitignore scratch/ S3 and explicit non-code file filter S7 observed failing before fix) + default & --complexity check_drift.py: exit 0.

### [x] task-drift-docs: Integrate complexity and purpose checks into drift-audit workflow and SKILL.md

- Serves: ac-drift-complexity
- Files: `skills/project-course/workflows/drift-audit.md`, `skills/project-course/SKILL.md`
- Update `skills/project-course/workflows/drift-audit.md`:
  - Step 1 (`Certain`): run `check_drift.py --repo-root . --complexity` and report `oversized-file`, `shortcut-marker`, and `shortcut-no-trigger` warnings in the `Certain` tier.
  - Step 2 (`Evidence`): add a **Complexity & Purpose Hunt** citing `file:line` — ranked biggest cut first (`delete`, `stdlib`/`native`, `yagni`, `shallow`/`pass-through`, `spaghetti`, each naming a concrete replacement) plus modules/features that no longer trace to the North Star or a Milestone; recommend `/thermo-nuclear-code-quality-review` only for flagged hotspots.
  - Step 3 (`Inference`): alongside `git log` since `Verified:`, report per-area net LOC/file delta (`git diff --shortstat <commit>..HEAD -- <area paths>`) and manifest dependency additions since `Verified:`.
  - Keep Step 4's strict three-tier separation intact (never blended into one score) and strictly read-only.
- Update `skills/project-course/SKILL.md` under Resources to document `check_drift.py`'s `--complexity` flag in one concise clause.
- Check (agent): `m=0; for t in '--complexity' 'oversized-file' 'shortcut' 'thermo-nuclear-code-quality-review' 'shortstat' 'dependenc' 'never averaged'; do grep -qiF -- "$t" skills/project-course/workflows/drift-audit.md || { echo "drift-audit missing: $t"; m=1; }; done; grep -qF -- '--complexity' skills/project-course/SKILL.md || m=1; test "$m" -eq 0 && echo ok`
- Expect: exit 0 and prints `ok`; `drift-audit.md` and `SKILL.md` document all three tiers of complexity/purpose auditing (including per-area LOC and dependency deltas) while remaining read-only and unblended.
- Evidence: Post-R1-fix drift-audit + project-course SKILL.md check (incl. S6 rev-list --before baseline and --diff-filter=AD): exit 0.

## Phase 4: Behavioral evals and documentation

Add provider-neutral eval cases for every modified skill and update repository documentation and validation commands.

### [x] task-evals-docs: Add eval cases across touched skills and update README.md

- Serves: ac-evals-and-docs
- Files: `skills/sol-loop/evals/evals.json`, `skills/full-send/evals/evals.json`, `skills/half-send/evals/evals.json`, `skills/file-pr/evals/evals.json`, `skills/planf3/evals/evals.json`, `skills/project-course/evals/evals.json`, `README.md`
- Add behavioral eval cases (preserving every existing case ID):
  - `sol-loop-structural-and-drift`: diff adds an unnecessary dependency / single-use wrapper and stretches an accepted `COURSE.md` Non-Goal; verifies `footprint.py`, inline `Course:` brief, tagged `should` with concrete replacement, and `DRIFT: warn` escalation.
  - `full-send-split-tripwires`: covers both branches of the split policy — pauses via question tool on an unrequested runtime dependency or `DRIFT: warn`, while shipping with a logged warning (and no `COURSE.md` edit) when a touched file crosses 1,000 lines.
  - `half-send-tripwire-handoff`: hands off `Blocked` on a `DRIFT: warn` or unrequested runtime dependency, and lists a warn-only 1,000-line crossing under remaining risks.
  - `file-pr-footprint-line`: puts `Footprint:` directly above `Review:` while keeping the problem-first description opening.
  - `planf3-purpose-and-cut-review`: Step 5 catches a purpose-stretching request (moves to `Open decisions`) and eliminates an unnecessary abstraction/dependency before finalizing the plan.
  - `project-course-drift-complexity`: runs `check_drift.py --repo-root . --complexity`, reports oversized files and `simplicity:`/`ponytail:` markers under `Certain`, ranked cuttable bloat under `Evidence`, and per-area growth/dependencies since `Verified:` under `Inference`.
- Update `README.md`: add `skills/sol-loop/evals/test_footprint.py` to the `unittest` validation command, and add concise notes under `PR workflow` and `Project course` describing the `Footprint:` / split-tripwire checks and `--complexity` drift audit.
- Check (agent): `m=0; grep -qF 'test_footprint.py' README.md || { echo "README missing test_footprint.py"; m=1; }; for id in sol-loop-structural-and-drift full-send-split-tripwires half-send-tripwire-handoff file-pr-footprint-line planf3-purpose-and-cut-review project-course-drift-complexity; do grep -rqF "\"$id\"" skills/*/evals/evals.json || { echo "missing eval: $id"; m=1; }; done; test "$m" -eq 0 && node evals/scripts/validate-cases.mjs && python3 -m unittest evals/scripts/test_validate_cases.py`
- Expect: exit 0; `README.md` includes `test_footprint.py`, all 6 new eval case IDs are present, `validate-cases.mjs` prints `VALID: 30 skills` with at least `179` cases and zero broken links, and `test_validate_cases.py` passes.
- Evidence: README test_footprint.py + 6 new eval IDs + validate-cases.mjs (VALID: 30 skills, 179 cases) + test_validate_cases.py (Ran 4 tests OK): exit 0.

## Validation

- Check (agent): `node evals/scripts/validate-cases.mjs && python3 -m unittest evals/scripts/test_validate_cases.py`
- Expect: exit 0; all 30 non-ignored skills, links, and eval schemas validate cleanly.
- Evidence: node evals/scripts/validate-cases.mjs (VALID: 30 skills, 179 cases, 537 runs) && unittest test_validate_cases.py (Ran 4 tests OK): exit 0.
- Check (agent): `python3 -m unittest skills/planf3/evals/test_plan.py skills/planf3/evals/test_legacy_html.py skills/planf3/evals/test_spec_guard.py skills/project-course/evals/test_check_drift.py skills/babysit-pr/evals/test_pr_wait.py skills/sol-loop/evals/test_footprint.py`
- Expect: exit 0; every skill unit test suite passes.
- Evidence: python3 -m unittest test_plan test_legacy_html test_spec_guard test_check_drift test_pr_wait test_footprint: exit 0, Ran 151 tests OK (skipped=1).
- Check (agent): `python3 skills/project-course/scripts/check_drift.py --repo-root .`
- Expect: exit 0; `PASS: 0 failure(s)`.
- Evidence: python3 skills/project-course/scripts/check_drift.py --repo-root .: exit 0, PASS: 0 failure(s), 2 warning(s), 2 skipped.
- Check (owner): Run the new behavioral eval cases against a live model profile or test on one real project PR to confirm reviewer signal-to-noise on structural `should` findings and `DRIFT: warn` pauses.
- Expect: structural bloat findings cite concrete replacements without false-positive stuck loops on clean PRs, and `full-send` pauses on an unrequested dependency or `DRIFT: warn` while letting a warn-only 1,000-line crossing through with a visible warning.
- Evidence: Not run.

## Notes

### Architecture of the three control points

```mermaid
flowchart LR
  P["1. Prevent (planf3 + change-bar)"] -->|"Purpose fit, Cut/reuse, Simplicity ladder"| G["2. Gate & Warn (sol-loop + footprint.py)"]
  G -->|"Local bloat: tagged should + replacement"| F["Fix in PR"]
  G -->|"Unrequested dep or DRIFT: warn"| H["Pause & ask (full-send) / Blocked (half-send)"]
  G -->|"File > 1000 lines"| W["Warn-only: Footprint line + report"]
  W --> R["3. Reclaim (project-course drift-audit --complexity)"]
  F --> R
  R -->|"Flagged hotspot"| T["/thermo-nuclear-code-quality-review or cleanup plan"]
```

### Settled design decisions (2026-12-09)

1. **Split systemic-tripwire policy for `full-send` (user selected):**
   - Pause and ask (same trade-off summary as Stuck; `half-send` hands off Blocked) on: (a) an unrequested new runtime dependency from `footprint.py`, or (b) a `DRIFT: warn` from a `sol-loop` reviewer.
   - Warn-only (never pauses `full-send` alone) on: a touched code file crossing or growing past 1,000 lines — recorded in the PR description's `Footprint:` line and final report.
2. **No `specs/COURSE.md` edits during routine feature PRs for file-size warnings:**
   - Appending `> PROPOSED` to `specs/COURSE.md` inside unrelated PRs would create merge conflicts across concurrent PRs and trigger `spec_guard.py` on otherwise unguarded PRs. Instead, `Footprint:` surfaces the warning immediately on the PR, and `check_drift.py --complexity` deterministically catches all >1,000-line files across the repo during drift audits.
3. **Zero-git contract preserved in `check_drift.py`:**
   - `check_drift.py` remains pure read-only filesystem Python (stdlib only, no `git` or shell commands) with `--complexity` opt-in so existing callers and unit tests stay unaffected. Per-area git growth and dependency deltas since `Verified:` stay in `drift-audit.md` Step 3 (`Inference`), where `git log` already runs.
4. **Shared shortcut-marker convention (harvested from `ponytail-debt`):**
   - Canonical syntax in new code: `<comment-prefix> simplicity: <ceiling>; <upgrade trigger>` (e.g., `// simplicity: linear scan up to 1k rows; add index when p95 > 50ms`).
   - Both `footprint.py` and `check_drift.py` match `^\s*(?:#|//|--|/\*|<!--)\s*(?:simplicity|ponytail):` (case-insensitive) so existing `ponytail:` comments are harvested too, while prose mentioning the convention is ignored. A marker counts as having a trigger when the body after `:` contains a ceiling/trigger split (`;`, `,`, or a `when`/`if`/`until` clause).
5. **Python 3.9+ manifest parsing in `footprint.py`:**
   - `package.json`: JSON diff on top-level `dependencies` keys (ignore formatting-only edits and `devDependencies`).
   - `pyproject.toml`: `tomllib` on Python 3.11+, with a focused fallback parser for `[project]` `dependencies = [...]` and `[tool.poetry.dependencies]` keys on Python 3.9–3.10.
   - `requirements*.txt`: normalized package names (strip comments, version specifiers, `-r`/`--` flags).
   - `Cargo.toml`: keys under `[dependencies]`.
   - `go.mod`: `require` entries skipping lines ending in `// indirect`.
6. **File-size exclusion defaults (`footprint.py` and `check_drift.py --complexity`):**
   - Skip binary files, lockfiles (`package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `Cargo.lock`, `poetry.lock`, `uv.lock`, `go.sum`, `Gemfile.lock`, `Package.resolved`), minified files (`*.min.*`), `specs/*.plan.md`, and vendor/build directories (`.git`, `node_modules`, `dist`, `build`, `target`, `vendor`, `.venv`, `__pycache__`). In `check_drift.py --complexity`, also honor simple top-level directory patterns from `.gitignore` (such as `skills/synced/` in this repository).
7. **Links and line-budget hygiene:**
   - Seven sibling skills link `skills/sol-loop/references/change-bar.md` and its `#scope-simplicity-tests` anchor; never rename those headings.
   - Keep `change-bar.md` <= 120 lines (currently 100) and `sol-loop/SKILL.md` <= 198 lines (currently 163).

## Amendments

- 2026-12-09: task-drift-docs: added `--` before `"$t"` in the `grep -qiF` loop so BSD grep does not parse `--complexity` as an option flag.

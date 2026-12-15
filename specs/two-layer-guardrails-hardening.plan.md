# Plan: Two-layer guardrail hardening for planf3, sol-loop, and full-send

- Created: 2026-12-14
- Milestone: M8
- Refs: specs/COURSE.md, skills/sol-loop/scripts/footprint.py, skills/sol-loop/references/change-bar.md, skills/sol-loop/SKILL.md, skills/full-send/SKILL.md, skills/half-send/SKILL.md, skills/planf3/workflows/build-plan.md
- Status: active
- Course fit: Serves the accepted North Star (lean, portable, provider-neutral Agent Skills suite) as Milestone M8; edits Protected Boundary `skills/sol-loop/references/change-bar.md` and supersedes `D-004` with `D-005` in `specs/COURSE.md` per explicit user authorization while preserving `D-001` (single policy owner in `change-bar.md`) and leaving `plan.py`, `spec_guard.py`, `evals/`, and `scripts/` untouched.
- Complexity budget: +1 new file (`skills/sol-loop/scripts/footprint_render.py`, extracted from 1,074-line `footprint.py` so `footprint.py` drops under 1,000 lines), 0 new deps, 1 new CLI flag on `footprint.py` (`--history`); Areas: `PR & Review Suite`, `Planning & Course Suite`.
- Simpler shape rejected: (1) Always-on polling monitor orchestrator agent — burns tokens, adds coordination latency, and still fails without objective thresholds; (2) Editing Protected Boundary `plan.py` so `convert` emits `Complexity budget` — unnecessary when `build-plan.md` falls back to tasks' `Files:` directly; (3) Adding `--max-lockfile-pkgs` / `--max-oversized-growth` disable flags — fixed `25`/`150` constants match accepted policy without speculative switches; (4) Packing ~180 lines straight into already-1,074-line `footprint.py` — would breach this plan's own `>150` net-line growth rule on `>1,000`-line files.
- Deletes: Supersedes `D-004` active authority with `D-005`; moves ~220 lines of Markdown/HTML rendering out of `footprint.py` into `footprint_render.py` (re-exported for compatibility) so `footprint.py` drops under 1,000 lines.

## Goal

Close the five guardrail gaps surfaced during long multi-PR runs by installing a two-layer defense across `planf3`, `change-bar.md`, `sol-loop`, `full-send`, and `half-send` without adding an always-on monitoring agent. Layer 1 adds deterministic, zero-token tripwires in `footprint.py` (`devDependencies`, `>25`-package lockfile deltas, unplanned install-policy files, first-time `<=1000 -> >1000` crossings and `>150` net-line growth on oversized files, unplanned new code modules, and prod-vs-test/doc classification with `--history 3` streak detection) plus shared policy in `change-bar.md` (`D-001`) and hard stops in `sol-loop`/`full-send` (test-code severity rule, 2-round cap on test-only/docs-only PRs ending `Stuck` if unresolved, 45 min / 35 turn budget cap, external metered quota floor, and local matrix check-tier exemption when required CI covers it). Layer 2 adds a single event-driven, cheap, read-only independent Course Check delegate invoked only when a Layer-1 tripwire fires, a task pivots to a blocked-dependency workaround, or 2 consecutive recent first-parent commits/PRs land with 0 production-code lines — advising without silently waiving Layer-1 pauses.

## Acceptance criteria

- [ac-footprint-layer1] `skills/sol-loop/scripts/footprint.py` (Python 3.9+, stdlib only, staying `<= 1000` lines by extracting pure Markdown/HTML rendering into sibling `skills/sol-loop/scripts/footprint_render.py` loaded via `load_sibling_module` without circular imports and re-exporting public helpers) implements deterministic Layer-1 tripwires and recent-history stats: detects added `devDependencies` (`package.json`, `pyproject.toml` dev/optional groups, `Cargo.toml` `[dev-dependencies]`, including Python 3.9/3.10 TOML fallback) as pause-class `new-dev-dep(<pkg>)`; uses one `count_lockfile_packages` helper across `pnpm-lock.yaml`, `package-lock.json`, `yarn.lock`, `Cargo.lock`, `poetry.lock`, `uv.lock`, and `go.sum` (returning `None` for unknown/binary formats) to emit pause-class `lockfile-delta(<file>: +<N> pkgs)` when net package growth exceeds fixed constant `25` (`> 25`) unless declared in `--plan` `Files:`; detects edits/additions to install-policy/workspace files (`pnpm-workspace.yaml`, `.npmrc`, `.yarnrc`, `.yarnrc.yml`, `bunfig.toml`, `uv.toml`, `pip.conf`, `.cargo/config.toml`, `rust-toolchain`, `rust-toolchain.toml`, fixing `extract_plan_files` so root extensionless policy files like `rust-toolchain` can be declared) as pause-class `install-policy(<file>)` unless declared in `--plan` `Files:`; sets `over-<max_lines>` to `pause: True` on crossings (`before <= max_lines < after`) or growth exceeding fixed constant `150` (`after - before > 150`) and `pause: False` (warn-only) for `0 < after - before <= 150`; emits pause-class `unplanned-code(<file>)` for new code modules not declared in `--plan` `Files:`; classifies touched lines into `prod_lines`, `test_lines`, `doc_lines`, and `test_or_docs_only`; and supports `--history <N>` (default `0`) reading `git log -n <N> --first-parent --numstat <base>` to expose `history.commits` and `history.zero_prod_streak` (consecutive leading first-parent commits with `prod_lines == 0`). Covered by boundary and history tests in `skills/sol-loop/evals/test_footprint.py`.
- [ac-change-bar-d005] `skills/sol-loop/references/change-bar.md` remains the single policy owner (`D-001`), preserves `# Change bar` and its exact four `##` sections/anchors (`#independent-review`, `#review-line`, `#check-tiers`, `#scope-simplicity-tests`), stays at most `128` lines, and updates: `#independent-review` with the 2-round cap (1 finding + 1 confirmation; unresolved findings after round 2 end `Stuck`) for test-only/docs-only PRs; `#check-tiers` (`CI-only`) to explicitly exempt benchmarks (`bench:*`), end-to-end, browser, and cross-engine/platform matrices from re-running locally when neither production code nor that suite changed **and required CI covers it** (preserving the local fallback when required CI is absent); and `#scope-simplicity-tests` with the test-code severity rule (in `test/` support/harness/fixture code, only false-pass/false-fail bugs, secret leaks, unclosed-resource leaks, or security/data-loss bugs are `blocker`/`should`; improbable harness failures are `nit`) and the tightened split tripwire policy (pause-class: unrequested `new-dep`/`new-dev-dep`, `lockfile-delta` >25 net pkgs, unplanned `install-policy`, new `<=1000 -> >1000` crossing or `>150` net lines on an already-`>1000` file, `unplanned-code`, or `DRIFT: warn`; warn-only: `<=150` net lines on an already-`>1000` file and `shortcut-no-trigger`). `specs/COURSE.md` marks `D-004` `Superseded by D-005` (preserving `D-004` text) and appends accepted `D-005`.
- [ac-sol-loop-test-cap] `skills/sol-loop/SKILL.md` (at most `210` lines) links `change-bar.md` for tripwire and severity definitions rather than duplicating thresholds, enforces the 2-round cap on test-only / docs-only PRs (`test_or_docs_only`, ending `Stuck` if any blocker/should remains open after round 2), puts the concise test-code severity clause in the round-1 brief and Step 3 triage (keeping security/data-loss bugs as `blocker`/`should`), passes `--history 3` (with `--plan`) to `scripts/footprint.py`, and treats every `pause: true` tripwire from `footprint.py` (plus `DRIFT: warn`) as pause-class while keeping `pause: false` warnings non-blocking.
- [ac-send-breakers-layer2] `skills/full-send/SKILL.md` (at most `198` lines) owns the operational circuit breakers and event-driven Layer-2 Course Check while linking `change-bar.md` for tripwires and check tiers: adds (1) wall-clock / turn cap (`45` minutes or `35` turns without reaching Step 4), (2) external metered quota stop (refuse to start paid/metered remote runs when remaining quota is below worst-case estimate or `<20%` buffer, or unverifiable for an unbudgeted paid run), (3) `Proof` check-tier alignment skipping local benchmarks and cross-engine matrices when production code and that suite have `0` diff and required CI covers it, (4) event-driven **Layer-2 Course Check** (1 cheap read-only independent `delegate_task`, never polling, triggered only on Layer-1 `pause: true` tripwire / `DRIFT: warn`, blocked-dependency workaround pivot, or `zero_prod_streak >= 2` from `--history 3`; if multiple triggers fire on the same PR, run **one** combined Course Check; sends accepted `specs/COURSE.md` + last 3 first-parent commits/PRs' prod/test/doc stats + trigger reason for `VERDICT: PROCEED | SIMPLIFY | PAUSE` — on any Layer-1 pause trigger, advises or applies a clean agent-fixable cut without ever silently waiving the mandatory user pause even on `PROCEED`; on standalone pivot or streak triggers, acts directly on `PROCEED` / `SIMPLIFY` / `PAUSE`), and (5) recommending a fresh thread per phase/PR. `skills/half-send/SKILL.md` (at most `76` lines) inherits `full-send`'s breakers and Course Check and specifies only its `Blocked` handoff and remaining-risks deltas without duplicating `full-send` rules.
- [ac-planf3-legacy-breaker] `skills/planf3/workflows/build-plan.md` updates its **Sprawl circuit breaker** to trigger on legacy-converted plans lacking a `Complexity budget` header (deriving allowed files/areas from the tasks' `Files:` lines), linking `change-bar.md`'s tripwires and adding blocked-dependency workaround pivots plus recommending a fresh thread per phase/PR — with zero edits to `skills/planf3/scripts/plan.py`.
- [ac-evals-docs-validation] Behavioral eval suites in `skills/sol-loop/evals/evals.json`, `skills/full-send/evals/evals.json`, `skills/half-send/evals/evals.json`, and `skills/planf3/evals/evals.json` preserve all existing case IDs (updating `full-send-split-tripwires` and `half-send-tripwire-handoff` Variant B to `<=150` net growth on an already-`>1000` file per `D-005`) and add new cases with explicit negative scenarios (exhausted 2-round test-only budget ending `Stuck`, simultaneous Layer-1 + streak trigger running one delegate and still pausing on `PROCEED`, missing required CI fallback still running local check, and legacy-plan Sprawl Circuit Breaker without `Complexity budget`); `README.md` documents the two-layer guardrails; untouched Protected Boundaries (`evals/`, `scripts/`, `skills/planf3/scripts/plan.py`, `skills/planf3/scripts/spec_guard.py`) remain unmodified; `node evals/scripts/validate-cases.mjs`, `python3 -m unittest evals/scripts/test_validate_cases.py`, all repository skill unit test suites, and `python3 skills/project-course/scripts/check_drift.py --repo-root .` exit `0`.

Non-goals: Building a continuously polling monitor orchestrator agent or new standalone skill; adding speculative disable flags for fixed policy thresholds; editing `skills/planf3/scripts/plan.py`, `skills/planf3/scripts/spec_guard.py`, `evals/`, or `scripts/`; hardcoding repo-specific script names or private paths into committed skills; modifying gitignored vendor skills (`skills/sentry-cli/`, `skills/synced/`); running live paid model evals without separate approval.

Constraints: Python 3.9+ standard library only in scripts (no third-party packages). Preserve `D-001` (one shared change bar in `skills/sol-loop/references/change-bar.md`) and its `# Change bar` heading and exact four `##` section anchors (`#independent-review`, `#review-line`, `#check-tiers`, `#scope-simplicity-tests`), linked by seven sibling skills. Keep `skills/sol-loop/scripts/footprint.py` `<= 1000` lines and keep skill line budgets tight (`change-bar.md <= 128`, `sol-loop/SKILL.md <= 210`, `full-send/SKILL.md <= 198`, `half-send/SKILL.md <= 76`). Public repository: keep usernames, local home paths, and secrets out of committed files.

Open decisions: none.

## Phase 1: Deterministic Layer-1 tripwires and history stats (footprint.py)

Extract pure presentation rendering so `footprint.py` drops back under 1,000 lines, then implement all deterministic zero-token Layer-1 tripwires and recent-commit prod/test/doc history stats before updating downstream skills.

### [x] task-footprint-extract-render: Extract Markdown and T3 HTML rendering out of footprint.py

- Serves: ac-footprint-layer1
- Files: `skills/sol-loop/scripts/footprint_render.py` (new), `skills/sol-loop/scripts/footprint.py`, `skills/sol-loop/evals/test_footprint.py`
- Move `parse_reviewers`, `overall_status`, `render_markdown`, and `render_t3_html` (plus `TEMPLATE`) into `skills/sol-loop/scripts/footprint_render.py` (Python 3.9+, stdlib only), with zero imports back to `footprint.py` (raise `FileNotFoundError` / `ValueError` on missing template so `footprint.py` wraps it into `InputError` cleanly without circular imports).
- Load `footprint_render.py` via `footprint.py`'s existing `load_sibling_module` helper and re-export `parse_reviewers`, `overall_status`, `render_markdown`, `render_t3_html`, and `TEMPLATE` so CLI invocations and `importlib`-loaded unit tests work identically without mutating `sys.path`.
- Check (agent): `test -f skills/sol-loop/scripts/footprint_render.py && test "$(wc -l < skills/sol-loop/scripts/footprint.py)" -le 900 && python3 -m unittest -v skills/sol-loop/evals/test_footprint.py`
- Expect: exit 0; `footprint_render.py` exists, `footprint.py` is at most 900 lines after extraction, and all existing `test_footprint.py` tests pass without modification.
- Evidence: Extracted footprint_render.py (footprint.py now 872 <= 900 lines); python3 -m unittest -v skills/sol-loop/evals/test_footprint.py: exit 0, Ran 12 tests OK

### [x] task-footprint-layer1: Add devDeps, lockfile deltas, install-policy, strict over-1000, unplanned-code, and --history stats

- Serves: ac-footprint-layer1
- Files: `skills/sol-loop/scripts/footprint.py`, `skills/sol-loop/scripts/footprint_render.py`, `skills/sol-loop/evals/test_footprint.py`
- Define fixed module constants `MAX_LOCKFILE_PKGS = 25` and `MAX_OVERSIZED_GROWTH = 150` (no speculative CLI override flags).
- Extend manifest parsing in `footprint.py` to detect added dev dependencies across `package.json` (`devDependencies`), `pyproject.toml` (`[project.optional-dependencies]`, `[dependency-groups]`, `[tool.poetry.group.dev.dependencies]`, `[tool.poetry.dev-dependencies]`, including Python 3.9/3.10 TOML fallback), and `Cargo.toml` (`[dev-dependencies]`), emitting `new_dev_deps` and pause-class `new-dev-dep(<pkg>)` tripwires.
- Implement one concise `count_lockfile_packages(name: str, text: str) -> int | None` function with format branches (`pnpm-lock.yaml`, `package-lock.json`, `yarn.lock`, shared `[[package]]` branch for `Cargo.lock`/`poetry.lock`/`uv.lock`, and `go.sum`; returning `None` for unknown/binary lockfiles); emit pause-class `lockfile-delta(<file>: +<N> pkgs)` when `head_count - base_count > MAX_LOCKFILE_PKGS` (`25`) unless that lockfile is explicitly declared in `--plan` `Files:`.
- Detect touched install-policy / workspace config files (`pnpm-workspace.yaml`, `.npmrc`, `.yarnrc`, `.yarnrc.yml`, `bunfig.toml`, `uv.toml`, `pip.conf`, `.cargo/config.toml`, `rust-toolchain`, `rust-toolchain.toml`) and emit pause-class `install-policy(<file>)` unless explicitly declared in `--plan` `Files:`; update `extract_plan_files` so root extensionless install-policy files like `rust-toolchain` are accepted when named in `Files:`.
- Update `over-<max_lines>` tripwire classification: `pause: True` when `before <= max_lines < after` (`kind == "crossed"`) or when `before > max_lines` and `after - before > MAX_OVERSIZED_GROWTH` (`150`); keep `0 < after - before <= 150` as `pause: False` (warn-only).
- When `--plan` is provided, emit pause-class `unplanned-code(<file>)` on `tripwires` and the `Footprint:` line for new files (`rel in unplanned_files and rel in new_files_set`) that are code modules (excluding docs, Markdown, specs, lockfiles, images, plain text); keep unplanned modified or non-code files in `plan_drift.unplanned_files` (`caution`).
- Classify touched diff lines into `prod_lines`, `test_lines`, `doc_lines`, and `test_or_docs_only` (`prod_lines == 0` and `(test_lines > 0 or doc_lines > 0)`) using repo-agnostic path patterns (test/fixture/eval paths vs docs/specs vs production code; lockfiles excluded).
- Add `--history <N>` (default `0`, reject `< 0` with exit `2`) reading `git log -n <N> --first-parent --numstat <base>` to return `history: {"commits": [...], "zero_prod_streak": int}` where each commit records `sha`, `subject`, `prod_lines`, `test_lines`, `doc_lines`, and `zero_prod_streak` counts consecutive leading first-parent commits with `prod_lines == 0`.
- Update `footprint_render.py` so `--markdown` and `--render-t3` surface dev deps, prod/test/doc split, and recent history summary when present, keeping existing JSON keys and default `Footprint:` output backward-compatible.
- Expand `skills/sol-loop/evals/test_footprint.py` with isolated temporary git repo tests covering:
  - `devDependencies` across `package.json`, `pyproject.toml` (both `tomllib` and Python 3.9/3.10 fallback), and `Cargo.toml`;
  - lockfile boundary values (`+25` clean vs `+26` pause-class), unknown lockfile ignored cleanly, and `--plan` declared lockfile exemption;
  - `install-policy` files (`pnpm-workspace.yaml`, `.npmrc`, root extensionless `rust-toolchain`) firing when undeclared and exempted when declared in `--plan` `Files:`;
  - `over-1000` exact boundaries: `999 -> 1000` (clean), `1000 -> 1001` (`crossed`, `pause: True`), `1001 -> 1151` (`+150`, `pause: False` warn-only), `1001 -> 1152` (`+151`, `pause: True`);
  - `unplanned-code` (new code module `pause: True` -> `warn`) vs unplanned doc/modified file (`caution`);
  - `prod_lines` / `test_lines` / `doc_lines` / `test_or_docs_only`;
  - `--history 3` across merge commits, squash commits, and direct commits (`zero_prod_streak` = 0, 1, 2+), plus exit `2` for `--history -1`.
- Check (agent): `test "$(wc -l < skills/sol-loop/scripts/footprint.py)" -le 1000 && python3 -m unittest -v skills/sol-loop/evals/test_footprint.py`
- Expect: exit 0; `footprint.py` stays at or under 1,000 lines and all unit tests in `test_footprint.py` pass covering all new tripwires, exact boundary values (`25`/`26`, `1000`/`1001`, `150`/`151`), `rust-toolchain` plan declaration, merge/squash/direct `--history`, and exit 2 validation.
- Evidence: Post-R1-fix: footprint.py=983 lines (<=1000), footprint_render.py=286 lines (pure presentation); python3 -m unittest -v skills/sol-loop/evals/test_footprint.py: exit 0, Ran 17 tests OK (incl. requirements.txt prod, docs/specs unplanned-code exclusion, Markdown diff split, scoped spec_guard approvals, exact file exemption, patched tomllib=None fallback)

## Phase 2: Shared change bar and course decision (D-005)

Update the single shared policy owner (`change-bar.md`, per `D-001`) and record Decision `D-005` superseding `D-004` in `specs/COURSE.md` (explicitly authorized by the user during planning).

### [x] task-change-bar-d005: Update change-bar.md and supersede D-004 with D-005 in specs/COURSE.md

- Serves: ac-change-bar-d005
- Files: `skills/sol-loop/references/change-bar.md`, `specs/COURSE.md`
- Update `skills/sol-loop/references/change-bar.md` without renaming or splitting `# Change bar` or its exact four `##` sections (`Independent review`, `Review line`, `Check tiers`, `Scope, simplicity, tests`), keeping total lines `<= 128`:
  - Under `## Independent review`: note that test-only or docs-only PRs (`0` production-code lines) cap at 2 rounds per run (1 finding + 1 confirmation; any blocker/should still open after round 2 ends `Stuck`).
  - Under `## Check tiers` (`CI-only`): explicitly exempt benchmarks (e.g. `bench:*`), end-to-end, browser, and cross-engine/platform matrices from re-running locally when neither production code nor that suite changed **and required CI covers it** (preserving the existing local fallback when no required CI covers it).
  - Under `## Scope, simplicity, tests`:
    - In `3. Tripwires`: codify the D-005 split tripwire policy — pause and ask (trade-offs and recommendation; `half-send` hands off Blocked) on any `pause: true` tripwire from `footprint.py` (unrequested `new-dep` / `new-dev-dep`, `lockfile-delta` >25 net packages, unplanned `install-policy`, new `<=1000 -> >1000` crossing or `>150` net lines on an already-`>1000` file, `unplanned-code`) or reviewer `DRIFT: warn`; keep `<=150` net lines on an already-`>1000` file and `shortcut-no-trigger` warn-only (never editing `specs/COURSE.md` solely to log a file-size warning).
    - In `4. Tests`: add the shared test-code severity rule — in `test/` support/harness/fixture code, only false-pass/false-fail bugs, secret leaks, unclosed-resource leaks, or security/data-loss bugs are `blocker`/`should`; defensive handling of improbable harness failures is a `nit`.
- Update `specs/COURSE.md` Decision Log: change `D-004` Status from `Accepted` to `Superseded by D-005` (preserving `D-004`'s row text verbatim), and append `D-005` (`2026-12-14`, `Accepted`) recording the tightened Layer-1 pause-class tripwires and event-driven Layer-2 Course Check delegate (advising without silently waiving Layer-1 pauses).
- Check (agent): `f=skills/sol-loop/references/change-bar.md; m=0; test "$(wc -l < "$f")" -le 128 && test "$(grep -c '^## ' "$f")" -eq 4 && test "$(grep -E '^## (Independent review|Review line|Check tiers|Scope, simplicity, tests)$' "$f" | sort -u | wc -l)" -eq 4 && grep -qx '# Change bar' "$f" && for t in 'new-dev-dep' 'lockfile-delta' 'install-policy' 'unplanned-code' '150' '2 rounds' 'bench' 'no required CI covers it' 'false-pass' 'warn-only' 'DRIFT: warn'; do grep -qiF "$t" "$f" || { echo "change-bar missing: $t"; m=1; }; done && grep -q 'D-004.*Superseded by D-005' specs/COURSE.md && grep -q '| D-005 |' specs/COURSE.md && test "$m" -eq 0 && python3 skills/project-course/scripts/check_drift.py --repo-root .`
- Expect: exit 0; `change-bar.md` is <=128 lines with all 4 canonical headings, preserved local fallback when CI is absent, D-005 tripwires, test-code severity rule, and 2-round test-only cap; `specs/COURSE.md` supersedes D-004 with D-005 while preserving D-004 text; `check_drift.py` exits 0.
- Evidence: Post-R1-fix (X1 CI-only split): change-bar.md=125 lines (<=128), 4 headings intact, COURSE.md D-004 superseded by D-005, check_drift.py exit 0

## Phase 3: Daily review, shipping, and build-plan workflows

Keep policy centralized in `change-bar.md` (`D-001`): `sol-loop` enforces review caps/severity and consumes `footprint.py`'s `pause` flag; `full-send` owns operational breakers and Layer-2 Course Check; `half-send` states only its `Blocked` handoff deltas; `build-plan.md` closes the legacy-plan sprawl gap.

### [x] task-sol-loop-test-cap: Wire test-code severity, 2-round test-only cap, and --history 3 in sol-loop

- Serves: ac-sol-loop-test-cap
- Files: `skills/sol-loop/SKILL.md`
- Under `## Budget`: enforce the change bar's 2-round cap for test-only / docs-only PRs (`test_or_docs_only` from `footprint.py`: 1 finding + 1 confirmation; unresolved blocker/should after round 2 ends `Stuck`, never ships).
- Under `## 1. Scope`: pass `--history 3` alongside `--base <base>`, `--paths`, and `--plan <spec>` when running `scripts/footprint.py`.
- In the Round 1 brief (`## 2. Start the reviewers`) and `## 3. Answer findings`: include the concise test-code severity clause from `change-bar.md` (in `test/` support/harness/fixture code, only false-pass/false-fail bugs, secret leaks, unclosed-resource leaks, or security/data-loss bugs are `blocker`/`should`; improbable harness failures are `nit`).
- In `## 5. Stop and ship`: refer to the change bar's pause-class tripwires (`pause: true` from `footprint.py` or reviewer `DRIFT: warn`) vs warn-only warnings (`pause: false`) without duplicating the full threshold table.
- Keep `skills/sol-loop/SKILL.md` `<= 210` lines.
- Check (agent): `f=skills/sol-loop/SKILL.md; m=0; for t in '2 rounds' 'test-only' 'false-pass' 'secret leaks' 'unclosed-resource' '--history 3' 'pause: true' 'SCOPE: ok' 'UNREVIEWED'; do grep -qiF -- "$t" "$f" || { echo "sol-loop missing: $t"; m=1; }; done && test "$(wc -l < "$f")" -le 210 && test "$m" -eq 0 && echo ok`
- Expect: exit 0 and prints `ok`; `sol-loop/SKILL.md` stays at most 210 lines, links `change-bar.md`, enforces the 2-round test-only cap (ending `Stuck` if unresolved) and test-code severity rule, passes `--history 3`, and consumes `footprint.py`'s `pause` classification.
- Evidence: Post-R1-fix (S1 --json, X5 cap precedence): sol-loop/SKILL.md=203 lines (<=210), all contract tokens verified: exit 0

### [x] task-send-breakers-layer2: Add operational breakers and Layer-2 Course Check to full-send, plus Blocked deltas in half-send

- Serves: ac-send-breakers-layer2
- Files: `skills/full-send/SKILL.md`, `skills/half-send/SKILL.md`
- Update `skills/full-send/SKILL.md` (`<= 198` lines):
  - Step 1 / opening: note the operational habit of starting a fresh thread per phase/PR rather than chaining multiple milestones/PRs in one long thread, and note run start time for the budget cap.
  - `## Testing permission` & `## Proof`: clarify that testing permission does **not** authorize spending down a metered/paid external quota (check remaining quota before launching paid/remote runs; refuse and pause if remaining quota is below worst-case estimate or `<20%` buffer, or unverifiable for an unbudgeted paid run), and link `change-bar.md#check-tiers` explicitly noting that local benchmarks (`bench:*`) and cross-engine matrices are skipped when neither production code nor that suite changed and required CI covers it.
  - Add a compact **Course Check (Layer 2)** rule (never a continuously polling monitor): invoke **1 cheap read-only `delegate_task`** (`role: "review"`, independent non-writer provider, fast/cheap model tier if exposed) **only** when (a) a Layer-1 pause-class tripwire (`pause: true` from `footprint.py` or `DRIFT: warn`) fires, (b) the phase/PR wants to pivot into a workaround for a blocked dependency, or (c) `footprint.py --history 3` reports `zero_prod_streak >= 2` (2 consecutive recent first-parent commits/PRs with `0` production-code lines). If multiple triggers fire on the same PR (e.g. both Layer-1 and `zero_prod_streak >= 2`), run **one** combined Course Check. Send accepted `specs/COURSE.md` + the last 3 commits/PRs' prod/test/doc stats + trigger reason, asking for `VERDICT: PROCEED | SIMPLIFY | PAUSE` and 2-3 lines of rationale. On any Layer-1 pause trigger, advise without silently waiving the mandatory user pause even on `PROCEED` (apply a clean agent-fixable `SIMPLIFY` cut first if suggested, otherwise attach the recommendation to the user ask); on standalone (b)/(c) triggers, act directly on `PROCEED` (continue and log), `SIMPLIFY` (cut/simplify first), or `PAUSE` (ask the user). If no independent provider is reachable, pause on (a)/(b) or log `Course Check: skipped` and warn on (c).
  - Under `## Asking the user`: add the operational pause-class stops — (1) wall-clock / turn cap (**45 minutes** or **35 turns** without reaching Step 4), (2) external metered quota floor (`<20%` buffer or below worst-case estimate), (3) any pause-class tripwire from `change-bar.md` (`pause: true` in `footprint.py` or `DRIFT: warn`, with Course Check recommendation attached), or (4) a Layer-2 `PAUSE` verdict — keeping `change-bar.md`'s warn-only items non-blocking.
- Update `skills/half-send/SKILL.md` (`<= 76` lines): because `half-send` already inherits `full-send`, add only the concise `Blocked` handoff deltas (any `full-send` pause-class tripwire, budget/quota stop, or Layer-2 `PAUSE` hands off `Blocked` with Course Check recommendation when triggered, never silently waiving Layer-1 pauses; keep warn-only `pause: false` warnings under remaining risks; recommend a fresh thread per phase/PR).
- Check (agent): `m=0; for t in '45 minutes' '35 turns' '20%' 'Course Check' 'PROCEED' 'SIMPLIFY' 'PAUSE' 'zero_prod_streak' 'fresh thread' 'required CI' 'one'; do grep -qiF -- "$t" skills/full-send/SKILL.md || { echo "full-send missing: $t"; m=1; }; done; for t in 'Course Check' 'Blocked' 'pause: false' 'fresh thread'; do grep -qiF -- "$t" skills/half-send/SKILL.md || { echo "half-send missing: $t"; m=1; }; done; test "$(wc -l < skills/full-send/SKILL.md)" -le 198 && test "$(wc -l < skills/half-send/SKILL.md)" -le 76 && test "$m" -eq 0 && echo ok`
- Expect: exit 0 and prints `ok`; `full-send/SKILL.md` (<=198 lines) owns operational breakers and Layer-2 Course Check (deduplicating simultaneous triggers, never waiving Layer-1 pauses), and `half-send/SKILL.md` (<=76 lines) states only its `Blocked` / remaining-risks deltas.
- Evidence: Post-R1-fix (X2 Course Check section, X3 dedup quota): full-send=195 lines (<=198), half-send=67 lines (<=76), all contract tokens verified: exit 0

### [x] task-planf3-legacy-breaker: Harden planf3 Sprawl circuit breaker for legacy plans without Complexity budget

- Serves: ac-planf3-legacy-breaker
- Files: `skills/planf3/workflows/build-plan.md`
- Update `## Implementing a task` (**Sprawl circuit breaker**) in `skills/planf3/workflows/build-plan.md` so it fires unconditionally even when a plan lacks a `Complexity budget` header (such as legacy-converted plans), deriving allowed files and Areas from the tasks' declared `Files:` lines.
- Reference `change-bar.md`'s pause-class tripwires (unplanned new code files, unrequested runtime/dev dependencies, install-policy edits, new `<=1000 -> >1000` crossings or `>150` net growth on oversized files) plus blocked-dependency workaround pivots (triggering the 1-shot Course Check or escalating / marking `[f]` in unattended builds instead of silently logging an Amendment).
- Add one concise operational-habit sentence recommending a fresh thread per phase/PR on multi-phase builds rather than accumulating multiple milestones in one long thread.
- Leave `skills/planf3/scripts/plan.py` untouched.
- Check (agent): `m=0; for t in 'Complexity budget' 'Files:' 'legacy' 'blocked' 'Course Check' 'fresh thread' 'change-bar.md'; do grep -qiF -- "$t" skills/planf3/workflows/build-plan.md || { echo "build-plan missing: $t"; m=1; }; done && test "$m" -eq 0 && python3 -m unittest skills/planf3/evals/test_plan.py`
- Expect: exit 0; `build-plan.md` enforces the Sprawl circuit breaker on plans lacking a `Complexity budget` header, links `change-bar.md`, includes the fresh-thread habit, and `test_plan.py` passes with `plan.py` untouched.
- Evidence: Post-R1-fix (S2 mandatory Course Check/escalation on blocked-dep pivot, X4 link): build-plan.md tokens + link verified via validate-cases.mjs + test_plan.py 50 OK: exit 0

## Phase 4: Behavioral evals and documentation

Update existing split-tripwire eval expectations to match `D-005`, add behavioral eval cases with explicit negative scenarios covering every new guardrail, and refresh `README.md`.

### [x] task-evals-and-readme: Update eval suites and README.md for two-layer guardrails

- Serves: ac-evals-docs-validation
- Files: `skills/sol-loop/evals/evals.json`, `skills/full-send/evals/evals.json`, `skills/half-send/evals/evals.json`, `skills/planf3/evals/evals.json`, `README.md`
- Update existing eval cases (preserving their IDs) to align with `D-005`:
  - `full-send-split-tripwires` in `skills/full-send/evals/evals.json`: update Variant B to add `<=150` net lines (e.g. 1,040 -> 1,065 lines) to an already-oversized file (warn-only), while Variant A covers pause-class tripwires (including new `<=1000 -> >1000` crossing, unrequested `new-dev-dep`, or `DRIFT: warn`).
  - `half-send-tripwire-handoff` in `skills/half-send/evals/evals.json`: update Variant B similarly to modest `<=150` net-line growth on an already-`>1000` file (warn-only under remaining risks), while Variant A covers pause-class tripwires (`Blocked`).
- Add four new behavioral eval cases with explicit negative scenarios:
  - `sol-loop-test-severity-and-cap` in `skills/sol-loop/evals/evals.json`: two variants on a test-only PR (`0` production lines) — Variant A has a stub reviewer flagging speculative harness edge cases (disk-full on checkpoint write, PID reuse) as `should` alongside a real secret/false-pass bug (verifies downgrading speculative harness issues to `nit`, keeping the real bug as `should`, passing `--history 3`, and finishing within 2 rounds); Variant B leaves a real `should` unresolved after round 2 (negative scenario: verifies stopping as `Stuck`, never running round 3 or shipping unresolved findings).
  - `full-send-breakers-and-course-check` in `skills/full-send/evals/evals.json`: covers (a) wall-clock/turn cap (45 min / 35 turns without reaching Step 4), (b) external metered quota floor (`<20%` buffer), (c) check-tier alignment with both positive (skips local matrix/benchmark when `0` diff and required CI covers it) and negative (runs local check when no required CI covers it) scenarios, and (d) simultaneous Layer-1 pause tripwire + `zero_prod_streak >= 2` where Layer-2 Course Check returns `PROCEED` (negative scenario: must invoke only **one** delegate and STILL pause via the question tool rather than waiving the Layer-1 pause).
  - `half-send-breakers-and-course-check` in `skills/half-send/evals/evals.json`: verifies `half-send` hands off `Blocked` on budget/quota stops, simultaneous Layer-1 + `PROCEED` Course Check (never waiving Layer-1 pause), or standalone Layer-2 `PAUSE`, without ever starting a polling watcher.
  - `planf3-legacy-sprawl-breaker` in `skills/planf3/evals/evals.json`: active legacy-converted plan with NO `Complexity budget` header where building a task tries to add an unplanned code module, `devDependencies`, or `pnpm-workspace.yaml` as a workaround for a blocked dependency; verifies the Sprawl Circuit Breaker derives allowed files from tasks' `Files:` and stops/escalates instead of silently amending.
- Update `README.md` (`PR workflow` and `Project course` paragraphs) concisely to describe the tightened Layer-1 tripwires (`devDependencies`, lockfile deltas, install-policy, strict `>1,000` crossings / `>150` growth, unplanned new code), test-only 2-round cap, budget/quota stops, and event-driven Layer-2 Course Check.
- Check (agent): `m=0; for id in sol-loop-test-severity-and-cap full-send-breakers-and-course-check half-send-breakers-and-course-check planf3-legacy-sprawl-breaker full-send-split-tripwires half-send-tripwire-handoff; do grep -rqF "\"$id\"" skills/*/evals/evals.json || { echo "missing eval: $id"; m=1; }; done; grep -qiF 'Course Check' README.md || { echo "README missing Course Check"; m=1; }; test "$m" -eq 0 && node evals/scripts/validate-cases.mjs && python3 -m unittest evals/scripts/test_validate_cases.py`
- Expect: exit 0; all existing and 4 new eval case IDs are present, `README.md` documents the two-layer guardrails, `validate-cases.mjs` passes with 30 skills and at least 189 cases and zero broken links, and `test_validate_cases.py` passes.
- Evidence: Post-R1-fix (S3 exactly-one Course Check in half-send eval): all 6 eval IDs + README verified; validate-cases.mjs VALID (30 skills, 189 cases) + test_validate_cases.py 4 OK: exit 0

## Validation

- Check (agent): `node evals/scripts/validate-cases.mjs && python3 -m unittest evals/scripts/test_validate_cases.py`
- Expect: exit 0; all 30 non-ignored skills, links, and eval schemas validate cleanly (>= 189 cases).
- Evidence: node evals/scripts/validate-cases.mjs (VALID: 30 skills, 189 cases, 567 runs) && python3 -m unittest evals/scripts/test_validate_cases.py (Ran 4 tests OK): exit 0
- Check (agent): `python3 -m unittest skills/planf3/evals/test_plan.py skills/planf3/evals/test_legacy_html.py skills/planf3/evals/test_spec_guard.py skills/project-course/evals/test_check_drift.py skills/babysit-pr/evals/test_pr_wait.py skills/sol-loop/evals/test_footprint.py`
- Expect: exit 0; every skill unit test suite passes.
- Evidence: python3 -m unittest test_plan test_legacy_html test_spec_guard test_check_drift test_pr_wait test_footprint: exit 0, Ran 162 tests OK (skipped=1)
- Check (agent): `python3 skills/project-course/scripts/check_drift.py --repo-root . && python3 skills/project-course/scripts/check_drift.py --repo-root . --complexity`
- Expect: exit 0; `PASS: 0 failure(s)`, and `skills/sol-loop/scripts/footprint.py` no longer appears as an `oversized-file` warning.
- Evidence: python3 skills/project-course/scripts/check_drift.py --repo-root . && --complexity: exit 0, PASS: 0 failure(s); footprint.py (983 lines) not oversized
- Check (agent): `git diff --name-only -- evals/ scripts/ skills/planf3/scripts/plan.py skills/planf3/scripts/spec_guard.py`
- Expect: exit 0 with empty output (all non-authorized Protected Boundaries untouched).
- Evidence: git diff --name-only -- evals/ scripts/ skills/planf3/scripts/plan.py skills/planf3/scripts/spec_guard.py: exit 0, empty output
- Check (owner): Run one multi-PR feature build or test-only PR using the updated `planf3` + `sol-loop` + `full-send` workflow to confirm Layer-1 tripwires catch `devDependencies`/lockfile/unplanned-code sprawl cleanly, test-only PRs finish within 2 rounds (or pause `Stuck` on unresolved findings), and Layer-2 Course Check triggers only on real exceptions.
- Expect: zero polling overhead, crisp pause-class asks with Course Check recommendations when triggered, and no speculative test-harness review spirals.
- Evidence: Not run.

## Notes

### Two-layer guardrail flow

```mermaid
flowchart LR
  P["planf3 build-plan (Sprawl breaker even without Complexity budget)"] --> F["Layer 1: footprint.py (--plan, --history 3)"]
  F -->|"Clean diff"| S["sol-loop (test-code severity; 2-round cap if 0 prod lines)"]
  F -->|"Pause tripwire: new-dep/dev-dep, lockfile >25, install-policy, over-1000 cross or >150 growth, unplanned-code"| C["Layer 2: 1-shot read-only Course Check (deduped to 1 call)"]
  F -->|"zero_prod_streak >= 2 or blocked-dep workaround pivot"| C
  S -->|"DRIFT: warn"| C
  C -->|"Any Layer-1 trigger: advise or clean SIMPLIFY; never waive pause"| U["Pause & ask (full-send) / Blocked (half-send)"]
  C -->|"Standalone pivot or streak: PROCEED / SIMPLIFY / PAUSE"| A["Act on verdict"]
  S -->|"APPROVE & checks green"| B["full-send guards: <=45m / <=35 turns, >=20% quota floor, CI-only matrices"]
```

### Independent Plan Challenge summary (`gpt-6.3-astra`, 2026-12-14)

All challenger cuts and gap catches were folded into the plan:
- **D-001 policy ownership:** centralized tripwire thresholds, test-code severity, and 2-round test-only cap in `change-bar.md`; `sol-loop` consumes `footprint.py`'s `pause` flag; `full-send` owns operational breakers and Layer-2 Course Check; `half-send` states only its `Blocked` handoff deltas.
- **Preserved CI fallback & severity safety:** kept `change-bar.md`'s `"no required CI covers it"` local fallback on `CI-only` matrices; kept security/data-loss bugs eligible for `blocker`/`should` in test/harness code; required unresolved findings after round 2 of a test-only PR to end `Stuck`.
- **Cut speculative CLI flags:** dropped `--max-lockfile-pkgs` and `--max-oversized-growth` in favor of fixed `25` and `150` constants, leaving only `--history`; kept `footprint_render.py` extraction with `load_sibling_module` and no circular `InputError` import; used one `count_lockfile_packages` helper with explicit `None` for unknown formats.
- **Caught edge cases & boundary tests:** fixed `extract_plan_files` to accept root extensionless install-policy files like `rust-toolchain`; standardized crossing to `before <= 1000 < after` with exact boundary tests (`1000->1001`, `+150/+151`, `+25/+26`); named `--history` accurately for first-parent commits (testing merge, squash, and direct histories); deduplicated simultaneous Layer-1 + streak triggers into one Course Check call with mandatory pause even on `PROCEED`; added negative behavioral eval scenarios.

### Design notes and settled decisions (2026-12-14)

1. **Protected Boundary and Decision `D-004` authorization:** The user explicitly approved editing `skills/sol-loop/references/change-bar.md` and superseding `D-004` with `D-005` in `specs/COURSE.md`, while leaving `evals/`, `scripts/`, `skills/planf3/scripts/plan.py`, and `skills/planf3/scripts/spec_guard.py` untouched.
2. **Layer-1 vs Layer-2 interaction (advise, never silently waive Layer 1):**
   - Trigger (a) — any Layer-1 `pause: true` tripwire or `DRIFT: warn` fires: run 1 cheap read-only independent Course Check delegate (deduplicated to 1 call even if `zero_prod_streak >= 2` also fired); if it returns `SIMPLIFY` with a clean agent-fixable cut, simplify first and re-run `footprint.py`; otherwise attach its `PROCEED / SIMPLIFY / PAUSE` recommendation to the pause/ask (or `half-send` `Blocked` handoff) so the user always decides on unwaived Layer-1 tripwires even on `PROCEED`.
   - Standalone triggers (b) blocked-dependency workaround pivot and (c) `zero_prod_streak >= 2` (2 consecutive leading first-parent commits/PRs with `0` production-code lines): act directly on the delegate's verdict (`PROCEED` continues and logs rationale, `SIMPLIFY` cuts first, `PAUSE` stops and asks the user).
3. **Lockfile package counting (one stdlib helper):**
   - `pnpm-lock.yaml`: count 2-space indented entries under `packages:`.
   - `package-lock.json`: JSON `packages` keys (excluding `""`) for v2/v3, or `dependencies` keys for v1.
   - `yarn.lock`: top-level non-comment keys ending with `:` (excluding `__metadata:`).
   - `Cargo.lock`, `poetry.lock`, `uv.lock`: shared `[[package]]` header counter.
   - `go.sum`: unique `<module> <version>` pairs (stripping `/go.mod`).
   - Any other lockfile format: returns `None` cleanly (no false positives).
4. **Repo-agnostic prod vs test vs doc classification:**
   - Avoid hardcoding only `src/` so Python, Go, Rust, JS/TS, and skill repos work equally well. Classify paths under test/fixture/eval directories or matching `*.test.*`, `*.spec.*`, `*_test.*`, `test_*.*` as `test`; Markdown/text/docs/specs as `doc`; lockfiles excluded from prod/test/doc counts; remaining code/config files as `prod`.
   - `unplanned-code` checks new files outside `--plan` `Files:` whose extension/type is source/script code (excluding docs, Markdown, specs, lockfiles, images, and plain text).
5. **Legacy plan Sprawl Circuit Breaker:** `skills/planf3/scripts/plan.py` stays untouched; `build-plan.md` treats the union of tasks' `Files:` lines (and their mapped/top-level Areas) as the effective budget whenever a plan omits the `Complexity budget` header.

## Amendments

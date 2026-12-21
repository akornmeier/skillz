# Plan: Workflow v3 pipelined flow — parallel tasks/CI, single-shot prep/ship scripts, and pre-packed tiered review

- Created: 2026-12-21
- Milestone: M10
- Refs: specs/COURSE.md, skills/sol-loop/scripts/footprint.py, skills/sol-loop/scripts/footprint_render.py, skills/planf3/scripts/spec_guard.py, skills/planf3/scripts/plan.py, skills/project-course/scripts/check_drift.py, skills/babysit-pr/scripts/pr-wait, skills/sol-loop/references/change-bar.md, skills/sol-loop/SKILL.md, skills/full-send/SKILL.md, skills/half-send/SKILL.md, skills/file-pr/SKILL.md, skills/babysit-pr/SKILL.md, skills/planf3/SKILL.md, skills/planf3/templates/plan.md, skills/planf3/workflows/create-plan.md, skills/planf3/workflows/build-plan.md, skills/hillclimb/SKILL.md, skills/catch-up/SKILL.md
- Status: active
- Pre-authorized: none
- Complexity budget: +0 new files, 0 new deps; combined surviving 15 workflow prose files `<= 65,456` bytes (net `<= 0` growth under `D-007`), combined core Python LOC (`plan.py`, `spec_guard.py`, `course_parser.py`, `legacy_html.py`, `footprint.py`, `footprint_render.py`, `check_drift.py`, `pr-wait`) `<= 4,600` lines (honest surgical additions without reformat-gaming, vs `4,000` baseline); Areas: `PR & Review Suite`, `Planning & Course Suite`.
- Simpler shape rejected: (1) Standalone orchestration daemon/wrapper CLI — adds a new framework layer duplicating `footprint.py`/`spec_guard.py`; (2) General cycle-detecting task DAG — unnecessary when `Depends:` allows only earlier tasks in document order; (3) Skipping Round 2 confirmation completely — weakens verification on non-trivial fixes; (4) Auto-stacking phases by default without opt-in — removes human checkpoints when unwanted; (5) Dropping `patch-id --verbatim` — would reopen Python/YAML whitespace bypasses.
- Deletes: N+1 per-file `git diff -U0` loop and duplicate `git show` calls in `footprint.py`; full-transcript JSON parse on non-`planf3` sessions in `plan.py gate`; separate `gh pr checks` + redundant startup `gh pr view` in `pr-wait`; redundant `evaluate_plan`/`validate` passes in `check_drift.py`; manual multi-turn git/brief/PR-body glue prose across `sol-loop`, `full-send`, `file-pr`, `babysit-pr`, `catch-up`; unconditional re-review of unchanged already-satisfied members in `hillclimb`.

## Goal

Eliminate the end-to-end latency, turn-count, and script bottlenecks in the development flow (`D-008`) at `<= 0` net workflow prose growth and minimal honest script additions (`D-007`) without weakening any independent review or guardrail gate: pipeline early draft-PR CI alongside single-shot pre-packed flagship Round 1 / bounded fast-or-mid-tier Round 2 `sol-loop` review, collapse deterministic prep and ship-gate plumbing into existing scripts, add earlier-only `Depends:` + `plan.py ready` file-disjoint task parallelism (plus opt-in full-plan phase pipelining), pre-diff canonicalize plan `Evidence:` bookkeeping in `patch-id`, and remove script N+1/scan hotspots. Ship in two self-consistent phases so `main` stays 100% green between PRs.

## Acceptance criteria

- [ac-prep-and-footprint-fast] `skills/sol-loop/scripts/footprint.py` replaces its N+1 per-file `git diff -U0` loop with one batched `git diff -U0` (filtering paths in Python to avoid `ARG_MAX`) plus cached `base_blob` lookups (verified `<= 1` `git diff -U0` call), and adds `--review-bundle <out|->` (with optional `--delta-from <sha>`, `--context <file>`, and a fixed constant diff-byte cap) emitting a self-contained Round 1/Round 2 review brief: `Footprint:`, accepted `COURSE.md` invariants, plain-doc `Review: none` eligibility, inline diff, untracked contents **only** for declared plan `Files:` (other untracked files listed by name only), and explicit list of all omitted paths on truncation. All unit and negative-control tests pass.
- [ac-ship-gate-and-evidence-patchid] `skills/planf3/scripts/spec_guard.py` canonicalizes `specs/(completed/)?*.plan.md` base and head blobs **before** diffing (replacing `- Evidence:` values with a placeholder, dropping continuations, mapping `### [x]` -> `### [ ]`, leaving `### [f]` untouched), diffs canonical texts via `difflib.unified_diff` appended to the non-plan git diff, stays byte-identical to raw `git patch-id --verbatim` when no `.plan.md` changed, and remains strictly fail-closed on `[f]`, code, indentation, `ac-*`, `Check`, `Expect`, `Files`, actions, notes, or amendments; updates `change-bar.md:23` in Phase 1 so docs match immediately; and adds `prepare` requiring `--reviewed-head <sha>` for `approved`/`waived` receipts (exiting `1` if `patch-id(reviewed-head) != patch-id(HEAD)`), updating only `Review:` in the PR body, permitting `unreviewed` only under `--draft`, and running `run_check` in one invocation. All `test_spec_guard.py` tests pass.
- [ac-plan-dag-and-script-speedups] `skills/planf3/scripts/plan.py` parses and validates optional `- Depends: none | task-...` allowing only earlier tasks in document order (`PF3_DEPENDS_INVALID` rejects unknown/forward/self refs with zero cycle-graph code; unannotated tasks implicitly depend on the immediately preceding task), adds `plan.py ready <plan> [--all-phases] [--json]` returning the unblocked current-phase frontier with path-prefix and glob `Files:` overlap conflict detection, and adds a raw-string fast-path in `cmd_gate` skipping `json.loads` on non-`planf3` transcripts. `skills/project-course/scripts/check_drift.py` caches `evaluate_plan` results while preserving symlink-safe `resolve()` and strictly zero git/shell calls. `skills/babysit-pr/scripts/pr-wait` folds `statusCheckRollup` into `QUERY` (preserving `gh pr checks` bucket/`RANK` parity and fast exit-2 failure on missing PRs) and drops redundant startup `gh pr view`. All unit tests pass.
- [ac-pipelined-skills-and-ratchet] `change-bar.md` (preserving `# Change bar` and exact 4 `##` anchors), `sol-loop`, `full-send`, `half-send`, `file-pr`, `babysit-pr`, `planf3` (+ `templates/plan.md`, `create-plan.md`, `build-plan.md`), `hillclimb`, `catch-up`, matching `evals.json` suites, `README.md`, and `specs/COURSE.md` (`M10` `Done`) cut over atomically in Phase 2: early draft-PR (`Review: unreviewed (in review)` only after local `footprint.py`, `spec_guard.py check`, and secret checks; single writer per branch; CI green on receipt's exact `head`); flagship R1 with pre-packed bundle (forbidding `APPROVE` unless omitted truncated paths were read from repo) + fast/mid-tier routine R2 **only** when delta addresses R1 findings with `<= 150` changed lines and `0` new files (high-risk and contested R2 stay flagship); `plan.py ready` + pre-integration `compute_plan_drift` check + opt-in full-plan phase stacking/fan-out (Next-Step Buttons default); `hillclimb` skips unchanged satisfied members. Combined 15 prose files `<= 65,456` bytes, core Python LOC `<= 4,600`, and all validators/unit suites pass.

Non-goals: Adding new top-level skill directories or third-party dependencies; weakening Round 1 review to non-flagship models or dropping Round 2 confirmation; relying on GitHub bots as merge gates; touching `evals/` or `scripts/` Protected Boundaries; changing `check_drift.py`'s zero-git invariant.

Constraints: Python 3.9+ stdlib only (`check_drift.py` runs zero git/shell commands). Preserve `change-bar.md`'s 4 section anchors (`#independent-review`, `#review-line`, `#check-tiers`, `#scope-simplicity-tests`). Public repo: zero private paths, usernames, or secrets. Rollback strategy: Phase 1 (backward-compatible script upgrades + `change-bar.md:23`) and Phase 2 (atomic skill/eval/doc cutover) each land as an independent PR; to roll back both, revert Phase 2 before Phase 1.

Open decisions: none.

## Phase 1: Core script engine — single-shot prep/ship-gate, plan DAG, Evidence-exempt patch-id, and N+1 speedups

Ship all deterministic script upgrades and speedups with backward-compatible CLI behavior plus the matching `change-bar.md:23` line so `main` stays 100% self-consistent before Phase 2 cuts over callers.

### [x] task-footprint-single-diff-and-bundle: Batch git diff in footprint.py and add --review-bundle

- Serves: ac-prep-and-footprint-fast
- Files: `skills/sol-loop/scripts/footprint.py`, `skills/sol-loop/scripts/footprint_render.py`, `skills/sol-loop/evals/test_footprint.py`
- Replace per-file `scan_shortcuts_in_diff` subprocess calls with one batched `git diff -U0 --no-renames <base>` (filtering touched paths in Python to avoid `ARG_MAX`), and cache `base_blob` per path across oversized/manifest/lockfile checks.
- Add `--review-bundle <out|->` (with optional `--delta-from <sha>` and `--context <file>`, using a fixed documented `MAX_BUNDLE_DIFF_BYTES` constant, zero network calls) writing a ready-to-paste Round 1/Round 2 brief with `Footprint:`, accepted `COURSE.md` invariants, plain-doc `Review: none` indicator, inline unified diff, untracked file contents **only** for declared plan `Files:` (all other untracked files listed by name only, never inlining `.env*`/undeclared scratch files), and explicit list of all omitted paths on truncation.
- Add unit & negative-control tests in `test_footprint.py`: `<= 1` `git diff -U0` call on a multi-file PR (fails under old per-file loop), Round 1 & `--delta-from` bundles, undeclared untracked `.env` excluded from body, truncation omitted-path list, and plain-doc eligibility.
- Check (agent): `python3 -m unittest -v skills/sol-loop/evals/test_footprint.py`
- Expect: exit 0; negative-control subprocess-count test fails before fix and passes after; undeclared untracked content is never inlined; all bundle and existing footprint tests pass.
- Evidence: Post-R118-fix unittest test_footprint.py: exit 0, Ran 12 tests OK (<=1 git diff -U0, symlink reject R11, git-addition delta_new R15, quoted/midpoint header decode R16, .env* regex R110, hunk-only header & line counting R112, LF-only diff & plan-drift split R114/R118, positive Files: match for untracked --plan R116).

### [x] task-spec-guard-evidence-and-prepare: Pre-diff Evidence canonicalization, spec_guard.py prepare, and change-bar.md:23

- Serves: ac-ship-gate-and-evidence-patchid
- Files: `skills/planf3/scripts/spec_guard.py`, `skills/planf3/evals/test_spec_guard.py`, `skills/sol-loop/references/change-bar.md`
- Update `compute_patch_id` to canonicalize base & head blobs of each touched `specs/(completed/)?*.plan.md` **before** diffing (replacing `- Evidence:` values with a placeholder, dropping continuations, mapping `### [x]` -> `### [ ]`, leaving `### [f]` untouched), diff canonical texts via `difflib.unified_diff` appended to the non-plan git diff, and stay byte-identical to raw `git patch-id --verbatim` when no `.plan.md` is touched. Update line 23 of `change-bar.md` in the same PR so docs match live behavior immediately.
- Add `spec_guard.py prepare --base <ref> [--head <sha>] [--reviewed-head <sha>] [--spec <path>...] --body-in <file> [--body-out <file>] --review-line <str> [--draft] [--json]` requiring `--reviewed-head` for `approved`/`waived` receipts (exiting `1` if `patch-id(reviewed-head) != patch-id(HEAD)`), updating only `Review:` in the existing body file, permitting `unreviewed` only with `--draft`, and running full `run_check`.
- Add unit & negative-control tests in `test_spec_guard.py`: (a) Evidence edit inside a reviewed hunk next to a real edit; (b) multi-line Evidence continuation added post-review; (c) plan with Evidence-only change matches unchanged `patch-id`; (d) plan file not last in diff; (e) `[ ] -> [f]` still changes `patch-id`; (f) no-plan diff byte-identical to raw `git patch-id --verbatim`; (g) `prepare` exits 1 when code changed after `--reviewed-head`; (h) `--draft` allows `unreviewed` while non-draft exits 1.
- Check (agent): `python3 -m unittest -v skills/planf3/evals/test_spec_guard.py`
- Expect: exit 0; all negative controls (post-review code/indent/`[f]`/`Check`/`Expect`/`ac-*` edits and non-draft `unreviewed`) fail closed with exit 1 while Evidence-only updates preserve `patch-id`.
- Evidence: Post-R117-fix unittest test_spec_guard.py: exit 0, Ran 7 tests OK (parser-exact Evidence & continuation lines R12/R25/R115, LF-keepends & terminal newline/Unicode sep fidelity R117, new/deleted mode headers R13, HEAD stamp R17, pure [f] control R18, --draft prepare-only R27, dead assert removed R29, isolated Check-edit baseline R113).

### [x] task-plan-dag-and-gate-fastpath: Add earlier-only Depends:, plan.py ready, and cmd_gate fast-path

- Serves: ac-plan-dag-and-script-speedups
- Files: `skills/planf3/scripts/plan.py`, `skills/planf3/evals/test_plan.py`
- Parse optional `- Depends: none | task-a, task-b` allowing only earlier task IDs in document order (`PF3_DEPENDS_INVALID` rejects unknown, self, or forward references with zero cycle-graph code; unannotated tasks depend on the immediately preceding task).
- Add `plan.py ready <plan> [--all-phases] [--json]` returning unblocked current-phase `[ ]` tasks (or all phases with `--all-phases`), flagging `Files:` conflicts on exact match, directory-prefix containment (`dir/` vs `dir/a.py`), and glob intersections (`parallel_safe` / `conflicts`).
- Add raw substring fast-path (`if START not in transcript: return 0`) in `cmd_gate` before JSONL parsing. Trim minor helper redundancy in `plan.py` to hold LOC neutral.
- Add unit & negative-control tests in `test_plan.py`: unknown/forward/self `Depends:` fail `PF3_DEPENDS_INVALID`; legacy unannotated plans stay sequential; `ready` detects prefix and glob `Files:` conflicts; `cmd_gate` makes zero `json.loads` calls when `START` is absent.
- Check (agent): `python3 -m unittest -v skills/planf3/evals/test_plan.py skills/planf3/evals/test_legacy_html.py`
- Expect: exit 0; negative controls verify invalid/forward `Depends:` fail validation, prefix/glob overlaps flag conflicts, and `cmd_gate` skips JSON parsing on non-`planf3` transcripts.
- Evidence: Post-R2-fix unittest test_plan.py + test_legacy_html.py: exit 0, Ran 64 tests OK (skipped=1; partial-prefix glob overlap R14, glob-vs-dir overlap & disjoint dir/glob R111, dotdir norm R23, gate fast-path, clean diff R22).

### [x] task-drift-and-pr-wait-speedups: Cache check_drift evaluations and merge pr-wait GraphQL rollup

- Serves: ac-plan-dag-and-script-speedups
- Files: `skills/project-course/scripts/check_drift.py`, `skills/project-course/evals/test_check_drift.py`, `skills/babysit-pr/scripts/pr-wait`, `skills/babysit-pr/evals/test_pr_wait.py`
- In `check_drift.py`: cache `evaluate_plan` results alongside parsed plans in `plan_cache` (eliminating 3–4× redundant validations per plan) while keeping symlink-safe `resolve()` and strictly zero git/shell calls.
- In `pr-wait`: fold `statusCheckRollup` (`CheckRun` + `StatusContext`, falling back to `gh pr checks` only if truncated/absent) into `QUERY`, delete duplicate `fetch_checks()` on normal polls, and remove the redundant startup `gh pr view` preflight while failing fast (exit 2, non-transient) when GraphQL reports a missing PR.
- Add unit & parity tests in `test_check_drift.py` and `test_pr_wait.py`: single `evaluate_plan` per plan + zero subprocesses in `check_drift.py`; single `gh` call per `pr-wait` poll, fast exit-2 on nonexistent PR, and full `CheckRun`/`StatusContext` bucket + worst-first `RANK` duplicate-name parity.
- Check (agent): `python3 -m unittest -v skills/project-course/evals/test_check_drift.py skills/babysit-pr/evals/test_pr_wait.py && python3 skills/project-course/scripts/check_drift.py --repo-root . --complexity`
- Expect: exit 0; all unit, parity, and negative-control tests pass, and `check_drift.py` reports 0 failures.
- Evidence: Post-R117-fix unittest test_check_drift.py + test_pr_wait.py: exit 0, Ran 62 tests OK (cached tuple plan_cache R28, absent-rollup fallback R19, gh aggregate.go re-run dedupe & buckets R21, zero test-only branches R24); py_loc=4597<=4600.

## Phase 2: Atomic workflow cutover — pipelined skills, matching evals, README, and D-007 ratchet

Cut over `change-bar.md`, every caller skill, matching `evals.json`, `README.md`, and `COURSE.md` (`M10` `Done`) together in one atomic PR at `<= 0` net prose and code growth.

### [x] task-cutover-review-and-shipping-skills: Update change-bar, sol-loop, full-send, half-send, file-pr, babysit-pr, hillclimb, catch-up + evals

- Serves: ac-pipelined-skills-and-ratchet
- Files: `skills/sol-loop/references/change-bar.md`, `skills/sol-loop/SKILL.md`, `skills/sol-loop/evals/evals.json`, `skills/full-send/SKILL.md`, `skills/full-send/evals/evals.json`, `skills/half-send/SKILL.md`, `skills/half-send/evals/evals.json`, `skills/file-pr/SKILL.md`, `skills/file-pr/evals/evals.json`, `skills/babysit-pr/SKILL.md`, `skills/babysit-pr/evals/evals.json`, `skills/hillclimb/SKILL.md`, `skills/hillclimb/evals/evals.json`, `skills/catch-up/SKILL.md`, `skills/catch-up/evals/evals.json`
- Update `change-bar.md` (preserving `# Change bar` and exact 4 `##` anchors, `5-of-20` blind sampling, and 2-flagship high-risk quorum): flagship R1 with pre-packed bundle (forbidding `APPROVE` unless omitted truncated paths were read from repo); fast/mid-tier non-writer routine R2 **only** when `--delta-from` addresses R1 findings with `<= 150` changed lines and `0` new files (high-risk and contested R2 stay flagship); early draft-PR (`Review: unreviewed (in review)`) CI+review overlap opened only after local `footprint.py`, `spec_guard.py check` (without `--pr-body`), and secret check pass, with single writer per branch (`babysit-pr` fixes feed into R2 delta) and never marking ready or merging until both review and CI pass on the receipt's exact `head`.
- Update `sol-loop`, `full-send`, `half-send`, `file-pr`, `babysit-pr`, and `catch-up` to use `footprint.py --review-bundle` / `--delta-from` and `spec_guard.py prepare`, replacing manual multi-turn prep/ship glue; update `hillclimb` to skip already-satisfied members whose scored items are unchanged.
- Update matching `evals.json` suites in lockstep (including negative control requiring flagship R2 when delta `> 150` lines or adds a new file).
- Check (agent): `f=skills/sol-loop/references/change-bar.md; test "$(grep -c '^## ' "$f")" -eq 4 && grep -qx '# Change bar' "$f" && for t in '5-of-20' '2 independent reviewers' 'never mark ready' '150' 'unreviewed (in review)' 'omitted'; do grep -qiF "$t" "$f" || { echo "missing: $t"; exit 1; }; done && grep -q 'review-bundle' skills/sol-loop/SKILL.md && grep -q 'prepare' skills/full-send/SKILL.md && node evals/scripts/validate-cases.mjs`
- Expect: exit 0; all 4 anchors and preserved/new change-bar contracts present, callers use single-shot scripts, and `validate-cases.mjs` VALID.
- Evidence: change-bar 4 anchors + required tokens, review-bundle/prepare refs, validate-cases.mjs: exit 0 (VALID: 31 skills, 186 cases)

### [x] task-cutover-planf3-readme-and-ratchet: Update planf3 DAG/opt-in stacking, README, COURSE M10 Done, and enforce D-007 ratchet

- Serves: ac-pipelined-skills-and-ratchet
- Files: `skills/planf3/SKILL.md`, `skills/planf3/templates/plan.md`, `skills/planf3/workflows/create-plan.md`, `skills/planf3/workflows/build-plan.md`, `skills/planf3/evals/evals.json`, `README.md`, `specs/COURSE.md`
- Update `planf3/SKILL.md`, `templates/plan.md`, `create-plan.md`, `build-plan.md`, and `skills/planf3/evals/evals.json`: document earlier-only `- Depends:`, `plan.py ready` file-disjoint task fan-out, mandatory `footprint.py compute_plan_drift` check on each parallel worktree before integration (failing if files outside `Files:` were edited), and opt-in full-plan phase stacking/fan-out while keeping Next-Step Buttons default at phase boundaries.
- Update `README.md` to match Workflow v3 (`D-008`) and mark `M10` `Done` in `specs/COURSE.md` (bookkeeping once all tasks/validation pass).
- Enforce `D-007` budgets across all 15 edited/workflow prose files (`<= 65,456` bytes) and all 8 core Python scripts (`<= 4,600` lines, honest surgical additions without reformat-gaming).
- Check (agent): `prose_bytes=$(wc -c skills/sol-loop/references/change-bar.md skills/sol-loop/SKILL.md skills/full-send/SKILL.md skills/half-send/SKILL.md skills/file-pr/SKILL.md skills/babysit-pr/SKILL.md skills/planf3/SKILL.md skills/planf3/templates/plan.md skills/planf3/workflows/create-plan.md skills/planf3/workflows/build-plan.md skills/planf3/workflows/update-plan.md skills/finish-line/SKILL.md skills/project-course/SKILL.md skills/hillclimb/SKILL.md skills/catch-up/SKILL.md | tail -n 1 | awk '{print $1}'); py_loc=$(wc -l skills/planf3/scripts/plan.py skills/planf3/scripts/spec_guard.py skills/planf3/scripts/course_parser.py skills/planf3/scripts/legacy_html.py skills/sol-loop/scripts/footprint.py skills/sol-loop/scripts/footprint_render.py skills/project-course/scripts/check_drift.py skills/babysit-pr/scripts/pr-wait | tail -n 1 | awk '{print $1}'); echo "prose_bytes=$prose_bytes py_loc=$py_loc"; test "$prose_bytes" -le 65456 && test "$py_loc" -le 4600 && node evals/scripts/validate-cases.mjs`
- Expect: exit 0; `prose_bytes <= 65456`, `py_loc <= 4600`, and `validate-cases.mjs` VALID.
- Evidence: Post-R1-fix: prose_bytes=65388<=65456, py_loc=4597<=4600, validate-cases.mjs exit 0 (31 skills, 187 cases), templates/plan.md VALID & Parallel safe: yes

## Validation

- Check (agent): `python3 -m unittest skills/planf3/evals/test_plan.py skills/planf3/evals/test_legacy_html.py skills/planf3/evals/test_spec_guard.py skills/project-course/evals/test_check_drift.py skills/babysit-pr/evals/test_pr_wait.py skills/sol-loop/evals/test_footprint.py evals/scripts/test_validate_cases.py`
- Expect: exit 0; all 7 unit suites pass with zero regressions.
- Evidence: unittest 7 suites: exit 0, Ran 149 tests in 15.179s OK (skipped=1)
- Check (agent): `node evals/scripts/validate-cases.mjs && python3 skills/project-course/scripts/check_drift.py --repo-root . --complexity`
- Expect: exit 0; all non-ignored skills validate with zero broken links and `check_drift.py` reports 0 failures.
- Evidence: validate-cases.mjs (31 skills, 187 cases) + check_drift.py --complexity: exit 0, 0 failures
- Check (agent): `test -z "$(git diff --name-only "$(git merge-base HEAD origin/main)" -- evals/ scripts/)"`
- Expect: exit 0 with empty diff on non-authorized Protected Boundaries (`evals/`, `scripts/`), covering both committed and working-tree edits.
- Evidence: git diff merge-base..HEAD -- evals/ scripts/: exit 0, empty diff
- Check (owner): Measure wall-clock time, orchestration turns, and defect escapes across the next 10 PRs using Workflow v3 (draft-PR CI overlap + pre-packed R1 / bounded fast-or-mid-tier R2 + `plan.py ready`) vs M9 baseline.
- Expect: materially lower wall-clock and turn count with zero increase in post-merge defects.
- Evidence: Not run.

## Notes

- **User approvals (2026-12-21):** Explicitly authorized `specs/COURSE.md` (`D-008` refining `D-006`, Milestone `M10`), Protected Boundaries `skills/sol-loop/references/change-bar.md`, `skills/planf3/scripts/plan.py`, and `skills/planf3/scripts/spec_guard.py`, plus `#1D` (`Evidence:`-exempt `patch-id`) and script N+1 speedups. `evals/` and `scripts/` remain untouched.
- **Observed incidents (`D-007` basis):** (1) `full-send` Step 4 post-review costly-proof `Evidence:` update broke `spec_guard` `patch-id`; (2) `full-send` burned 15–25 of its 35 turns on manual git/footprint/spec-guard glue (`prepare` + `--review-bundle`); (3) `plan.py next` serialized disjoint tasks (`PF3_DEPENDS_INVALID` + `ready`); (4) `footprint.py` measured 28× slower on `HEAD~5` (392ms vs 14ms) from N+1 `git diff -U0`; (5) `plan.py gate` measured 19× slower on a 20 MB non-`planf3` transcript; (6) `pr-wait` fired 2 `gh` calls per poll.
- **Plan Challenge provenance (2026-12-21, `claude-opus-5-5`):** Folded all 14 findings: required `--reviewed-head` in `prepare`; switched Evidence canonicalization to pre-diff `difflib.unified_diff` with 6 edge-case tests; moved `change-bar.md:23` to Phase 1; tightened core Python budget to `<= 4,000` LOC and 15-file prose budget to `<= 65,456` bytes; restricted `Depends:` to earlier tasks (deleting cycle-check code); added `compute_plan_drift` pre-integration check; restricted `--review-bundle` untracked inlining to declared `Files:` + truncation approval ban; bounded fast/mid-tier R2 to routine deltas `<= 150` lines with `0` new files; added public-repo draft & head-pinned CI rules; fixed `evals/`/`scripts/` diff check against merge-base; added `pr-wait` missing-PR and `RANK` parity tests; dropped symlink-risky `check_drift` pre-resolve filter.
- **Cutover & rollback note:** Open PRs touching `.plan.md` must recompute their `Review:` receipt after Phase 1 merges. To roll back both phases, revert Phase 2 before Phase 1.
- **PR batch proposal:** Batch 1 = Phase 1 (core scripts + speedups + `change-bar.md:23` + unit tests); Batch 2 = Phase 2 (atomic workflow skills, evals, `README.md`, `COURSE.md` `M10` `Done`).

## Amendments

- 2026-12-21: ac-pipelined-skills-and-ratchet, task-cutover-planf3-readme-and-ratchet: per R2 review (R22), reverted reformat-only line-packing hunks in `plan.py`, `spec_guard.py`, `check_drift.py`, `footprint.py`, and `pr-wait` to preserve docstrings, `argparse` help text, and minimal revertible diffs, updating the honest core Python LOC budget from `<= 4,000` to `<= 4,600` (retaining `<= 65,456` zero-growth prose ratchet).

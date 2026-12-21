# Change bar

Every change meets this bar before it ships. `sol-loop` owns it (`D-001`, `D-006`, `D-008`).

## Independent review

- **Writers & independence:** writers include every model in the diff, subagents, and PR/commit attribution (none = human; harness without model = unknown provider). An **independent** reviewer is read-only and from a different maker provider (OpenAI, Anthropic, Google, Meta — not the harness) than every writer.
- **Risk-tiered quorum:**
  - **Routine:** 1 flagship independent reviewer, up to **2 rounds** (1 finding + 1 confirmation). Blind-sample **5-of-20** routine PRs with a 2nd flagship independent reviewer (distinct assignment) and log unique yield.
  - **High-risk** (protected path, auth/payments/migrations/concurrency/data-loss, unknown writer, new runtime dep, paid/live run, or `>800` behavior LOC): **2 independent reviewers** with distinct assignments (1: correctness & security; 2: spec fit & rollback), flagship every round, up to **3 rounds**.
  - **Test/docs-only** (`0` behavior lines): 1 independent reviewer, **2 rounds** max; open blocker/should ends `Stuck`.
- **Pre-packed bundles & tiered R2 (`D-008`):** build single-shot briefs via `footprint.py --review-bundle` (inlines declared non-symlink untracked `Files:` only; others appear by name). Reviewers must read every listed **omitted** path (on truncation) and intended `Untracked (names only)` path from repo before `APPROVE`. Round 1 is always flagship; fast/mid-tier non-writer models are allowed for **routine Round 2 confirmation only** when `--delta-from <prev-reviewed-sha>` (committed R1 baseline required) addresses R1 findings only (not unrelated CI edits) with `<= 150` changed lines, `0` new files, and zero contested findings (else flagship).
- **Run cap:** up to 4 `sol-loop` runs/PR (`run <k>: <outcome>; fixed <what>`); ask before a 5th. Turn off auto-merge before editing an uncovered PR.

## Review line

Keep exactly one `Review:` line above the model/harness footer, stamped and checked via `spec_guard.py prepare` (`--base`, `--body-in`, `--review-line`, plus `--reviewed-head <sha>` for `approved`/`waived` or `--draft` for `unreviewed`) and `spec_guard.py check --pr-body`. On exit `1` with only user-authorized handoff hits (`protected_path_hits`, `governed_course_changes`, `accepted_criteria_changed`), `review_receipt.status` `ok` (or `unreviewed` with `--draft`), and empty `validation`/`bound_spec_deletions`, apply JSON `review_line` to PR body, file, and hand off (never auto-merge).

- `Review: approved patch-id=<id> head=<sha> by <models> (run <k>, <N> rounds; written by <providers>).`
- `Review: none patch-id=<id> (non-behavior change).` (plain docs only: no code, MDX, config, tests, manifests, or agent instructions; `spec_guard.py` fails closed)
- `Review: waived by user patch-id=<id> head=<sha> (run <k>; <reason>).`
- `Review: unreviewed (<reason>).` (draft PR only — e.g. `unreviewed (in review)`, `council pending`, `spike`; use `prepare --draft` or `check` without `--pr-body` pre-push)

**Early draft-PR CI+review overlap (`D-008`):** open a draft PR marked `Review: unreviewed (in review)` only after local `footprint.py`, `spec_guard.py check` (no `--pr-body`), and secret checks pass on a committed branch. Keep one writer per branch (`babysit-pr` CI fixes fold into R2 `--delta-from`, never racing active reviewers) and **never mark ready** or merge until both covering review (`approved`/`waived`: receipt `head` matching live `HEAD`) and required CI pass on that exact `head`.

Clean non-overlapping rebases and `specs/(completed/)?*.plan.md` `- Evidence:`/`[x]` updates preserve `patch-id`; on clean rebases, restamp live `head` via `prepare --reviewed-head <reviewed-sha>` and update PR body before readiness/merge (unreachable `<reviewed-sha>` requires fresh `sol-loop` + restamp — never mark ready/merge with a stale receipt `head`). Other post-review content, mode, or indentation edits change `patch-id` and require renewed review.

| Outcome | File | Push | Ready or merge |
| --- | --- | --- | --- |
| Covering approved, none, or waived | ready PR (early drafts: mark ready once CI green on live `head`) | yes | yes |
| Unreviewed | draft PR | draft PR only | no |
| Stuck | no | no | no |

## Check tiers

Reuse results while inputs match. Reviewers stay read-only and run no suites.
- **Pre-review (cheap first):** focused checks, lint/typecheck, unit tests, and an observed **negative control** (fails before fix) run before review.
- **Post-review (costly once):** expensive soaks, live probes, and paid runs execute **once** on the reviewed candidate.
- **CI-only:** e2e, matrices, and slow suites (plus unchanged `bench:*`) stay in CI when required CI covers them; run locally if targeted or uncovered.
- On CI failure, rerun only the narrowest failing check; 1 rerun per flake.

## Scope, simplicity, tests

Run `sol-loop`'s `scripts/footprint.py --base <base>` (`--plan`/`--phase`/`--paths`) before review and push; place `Footprint:` above `Review:`.

1. **Scope & simplicity:** every changed file serves a request clause; revert drive-by edits. Ladder: need -> existing repo helper -> stdlib/platform -> installed dep -> minimum new code. Fix shared root causes over caller guards; mark shortcuts `simplicity: <ceiling>; <upgrade trigger>`.
2. **Hard pauses (`D-006`) vs advisory:**
   - **Handoff (never auto-merge):** protected path, governed `COURSE.md` edit, accepted `ac-*` change, high-risk change, or `>800` behavior LOC (advisory split note, never blocks filing).
   - **Pause & ask:** unapproved `new-dep`/`new-dev-dep`, `>25`-pkg `lockfile-delta`, or `install-policy` not in plan `Pre-authorized:`; `unplanned-code` or blocked-dependency pivot; `Stuck` review; 2 consecutive failed fix attempts on same failure; or `<20%` provider quota.
   - **Advisory only:** `over-1000` (skips tests & evidence/staging JSON) and `shortcut-no-trigger`.
3. **Tests & severity:** verify via real entry point with negative control; never weaken/skip tests. In `test/` support/harness/fixture code, only false-pass/false-fail, secret/resource leaks, or security/data-loss are `blocker`/`should`; improbable harness edge cases are `nit`.
4. **Spike mode:** for throwaway exploration (`spike`/`--spike`), skip plans/reviews; leave unpushed or draft (`Review: unreviewed (spike)` via `prepare --draft`), never push to protected branches or mark ready/merge without re-entering the bar.

# Change bar

Every change meets this bar before it ships. `sol-loop` owns it (`D-001`, `D-006`).

## Independent review

- **Writers & independence:** writers include every model in the diff, subagents, and PR/commit attribution (no attribution = human; harness without model = unknown provider). An **independent** reviewer is read-only and from a different maker provider (OpenAI, Anthropic, Google, Meta — not the harness) than every writer.
- **Risk-tiered quorum:**
  - **Routine:** 1 independent reviewer; up to **2 rounds** (1 finding + 1 confirmation). Blind-sample **5 of every 20** routine PRs with a 2nd independent reviewer to track 2nd-reviewer yield.
  - **High-risk** (protected path, auth/payments/migrations/concurrency/data-loss, unknown writer, new runtime dep, paid/live run, or `>800` behavior LOC): **2 independent reviewers with distinct assignments** (1: correctness & security; 2: spec fit & rollback); up to **3 rounds**.
  - **Test/docs-only** (`0` behavior lines): 1 independent reviewer, **2 rounds** max; an open blocker/should ends `Stuck`.
- **Run cap:** up to 4 `sol-loop` runs per PR (`run <k>: <outcome>; fixed <what>`); ask before a 5th. Turn off auto-merge before editing an uncovered PR.

## Review line

Keep exactly one `Review:` line above the model/harness footer, verified mechanically by `spec_guard.py check --pr-body`. Compute `<id>` with `spec_guard.py patch-id --base <base> --head <sha>` (`git patch-id --verbatim`).

- `Review: approved patch-id=<id> head=<sha> by <models> (run <k>, <N> rounds; written by <providers>).`
- `Review: none patch-id=<id> (non-behavior change).` (plain docs only: no code, MDX, config, tests, manifests, or agent instructions; `spec_guard.py` fails closed on non-doc paths)
- `Review: waived by user patch-id=<id> head=<sha> (run <k>; <reason>).`
- `Review: unreviewed (<reason>).` (draft PR only; run `spec_guard.py check` without `--pr-body` before pushing a draft so other guardrails still apply, and require `--pr-body` coverage before marking ready or merging)

Clean non-overlapping rebases and `specs/(completed/)?*.plan.md` `- Evidence:` / `[x]` marker updates preserve `patch-id`; any other post-review content, mode, or indentation edit changes `patch-id` and requires renewed review.

| Outcome | File | Push | Ready or merge |
| --- | --- | --- | --- |
| Covering approved, none, or waived | ready PR | yes | yes |
| Unreviewed | draft PR | draft PR only | no |
| Stuck | no | no | no |

## Check tiers

Reuse results while inputs match. Reviewers stay read-only and run no suites.

- **Pre-review (cheap first):** focused checks, lint/typecheck, unit tests, and an observed **negative control** (test fails before the fix) run *before* launching review.
- **Post-review (costly once):** expensive soaks, live probes, and paid runs execute **once** on the reviewed candidate.
- **CI-only:** e2e, browser/platform matrices, and slow suites (plus unchanged `bench:*` and cross-engine matrices) stay in CI when required CI covers them; run locally if targeted or uncovered by required CI.
- On CI failure, rerun only the narrowest failing check; a flake gets 1 rerun.

## Scope, simplicity, tests

Run `sol-loop`'s `scripts/footprint.py --base <base>` (with `--plan`/`--phase`/`--paths` when scoped) before review and before push; put `Footprint:` above `Review:` in the PR body.

1. **Scope & simplicity:** every changed file serves a request clause; revert drive-by edits. Follow the ladder: need -> existing repo helper -> stdlib/platform -> installed dep -> minimum new code. Fix shared root causes over caller guards; mark deliberate shortcuts `simplicity: <ceiling>; <upgrade trigger>`.
2. **Hard pauses (`D-006`) vs advisory:**
   - **Handoff (never auto-merge):** protected path, governed `COURSE.md` edit, accepted `ac-*` change, high-risk change, or `>800` behavior LOC (advisory split suggestion, never blocks filing).
   - **Pause & ask:** unapproved `new-dep` / `new-dev-dep`, `>25`-pkg `lockfile-delta`, or `install-policy` file not listed under `Pre-authorized:` in the active plan/phase; unplanned new behavior module (`unplanned-code`) or blocked-dependency pivot; `Stuck` review; 2 consecutive failed fix attempts for the same failure; or `<20%` remaining provider quota.
   - **Advisory only:** `over-1000` (skips tests & evidence/staging JSON) and `shortcut-no-trigger`.
3. **Tests & severity:** verify through a real entry point with a negative control; never weaken/skip tests to pass. In `test/` support/harness/fixture code, only false-pass/false-fail, secret/resource leaks, or security/data-loss bugs are `blocker`/`should`; defensive improbable-failure checks are `nit`.
4. **Spike mode:** for throwaway exploration (`spike` / `--spike`), skip plans and reviews; leave unpushed or draft-only (`Review: unreviewed (spike)`, running `spec_guard.py check` without `--pr-body` if pushed), and never push to protected branches or open a ready PR / merge without re-entering the normal bar.

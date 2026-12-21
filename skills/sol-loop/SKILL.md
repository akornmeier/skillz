---
name: sol-loop
description: Reviews a change with independent non-writer models in a bounded fix-and-re-review loop before or after filing a PR. Use when the user says "sol loop".
---

# sol-loop

Non-writer models review a diff in a bounded loop against the [change bar](references/change-bar.md). Keep fixes small (prefer shared-path fixes over ad-hoc patches), guard against scope creep, and push back with evidence.

## Budget & Risk Tier

Follow [change-bar.md](references/change-bar.md#independent-review):
- **Routine:** 1 flagship independent reviewer, 2 rounds (1 finding + 1 confirmation); 5-of-20 blind sample with a 2nd flagship reviewer (distinct assignment, log unique yield). Fast/mid-tier non-writer R2 allowed only when eligible per change bar.
- **High-risk:** 2 flagship independent reviewers with distinct assignments (`R1`: correctness, edge cases, security; `R2`: spec fit, rollback, simplicity), 3 rounds.
- **Stop rules:** stop early on nits-only; confirmation counts within the 2/3-round cap (extend only if asked); unconfirmed final-round behavior edits or open blockers/shoulds end `Stuck`. Max 4 runs/PR; reviewers start no subagents. Keep a ledger (`id`, reviewer, severity, outcome, usage if returned — never guess).

## 1. Scope & Bundle

Run `git status --short`; never stash, discard, or mix unrelated edits (scope if clean, else stop and ask). Fetch `origin` and resolve merge-base (`origin/<baseRefName>` for PRs confirming `HEAD` leads only by this change, `origin/<default>` or supplied base locally; pass caller-supplied covered SHA as `--delta-from` only while its `Review:` receipt verifies via `spec_guard.py check` and it is an ancestor of `HEAD` — else review full diff from base).

Run focused + negative-control checks (costly soaks/paid runs wait until after review). Commit the clean candidate (`<r1-sha>`) before building the bundle (or stage intended new files so diffs include them; reuse a caller-supplied bundle when base/`HEAD`/context match). Write intent, out-of-scope (1–2 sentences with spec non-goals), and observed `Checks:` to a scratch context file, then run:
`python3 scripts/footprint.py --base <base> [--paths ...] [--plan <spec> --phase <N>] [--delta-from <covered-sha>] --context <ctx> --review-bundle <file> --json`

Check `line`, `plain_doc_only`, `high_risk_size`, `test_or_docs_only`, `tripwires[*].pause`, and `bundle.{truncated,omitted_paths}`. If `plain_doc_only` is `true`, skip reviewers and return `Review: none patch-id=<id> (non-behavior change).` via `../planf3/scripts/spec_guard.py patch-id` or `prepare`.

## 2. Start Reviewers

In T3 Code, call `orchestrator_capabilities`; pick flagship non-writer provider(s) (honor user-named non-writer models; never hardcode IDs or substitute a writer) via `delegate_task` (`role: "review"`, `mode: "async"`, new `clientRequestId` per call; never `t3_thread_send`, `create_threads`, or `t3_thread_launch`). Outside T3, a native subagent counts only on a non-writer provider's model.

Drop after 2 failures; stop `UNREVIEWED` if fewer independent providers remain than required. Start all reviewers for a round together; never leak findings across reviewers. Keep one writer per branch (no edits while review runs; wait without polling; timeout/error/no-reply != approval).

Send `--review-bundle` inline (carries `Footprint:`, `Base:`, accepted `Course:`, diff, declared untracked `Files:`) with this header:

```
Review only. Do not edit, commit, push, comment on PRs, or start subagents.
Role: <Routine full review | R1: correctness, edge cases, security | R2: spec fit, rollback, simplicity>
Repo: <abs path>
Read-only: run no test suites (Checks in bundle); at most one focused inspection — EXCEPT if TRUNCATED or `Untracked (names only)` lists intended files, you MUST read every omitted and intended names-only path from repo before APPROVE.
Skip style unless it hides a bug. Prefer simpler code; flag unneeded code/tests/guards.
blocker = intended case wrong. should = real bug in intent, unrequested behavior, weak test passing without fix, diff bloat (tag delete|reuse|stdlib/native|yagni|wrong-layer|spaghetti-branch + concrete replacement), or accepted Course violation.
Test/harness/fixture code: only false-pass/false-fail, secret/resource leaks, or security/data-loss are blocker/should; improbable edge cases are nits. nit = everything else.
Reply:
VERDICT: APPROVE or CHANGES
SCOPE: ok | creep: <file:line> <why>
<P>1 [blocker|should|nit] <file>:<line> <claim>. Fix: <suggestion>
```

## 3. Answer Findings

Verify every finding and severity yourself (apply test-code rule; a downgraded blocker/should contested after 2 replies is `Stuck`).
- **Agree:** smallest fix (prefer delete/narrow); add failing-then-passing test if intent needs it.
- **Disagree:** explain with file:line or observed command evidence.
- **Out of scope / nit:** decline in one line as follow-up.

Update ledger, re-run focused checks, cut first if fixes grew diff. Never force drive-by refactors for pre-existing `over-1000` files.

## 4. Next Round

While budget remains, stage (or commit) intended R2 fixes so new files appear in `## Diff` and `delta_new_files`, then rebuild with `--delta-from <prev-reviewed-sha>` (or `<base>` if R1 was uncommitted) and updated ledger + `Checks:` in `<r2-ctx>`:
`python3 scripts/footprint.py --base <base> [--paths ...] [--plan <spec> --phase <N>] --delta-from <prev-reviewed-sha> --context <r2-ctx> --review-bundle <file> --json`

Pick R2 model per [change-bar.md](references/change-bar.md#independent-review) using `bundle.{delta_changed_lines,delta_new_files}` (fast/mid-tier from same non-writer provider **only** for routine R1-finding fixes — not unrelated CI edits — with `<= 150` lines, `0` new files, zero contested findings; else flagship). Send a fresh round (`delegate_task` or saved native ID) only to non-dropped reviewers with open blockers/shoulds or uncovered behavior edits, including the Step 2 header, the R1 bundle (or `git diff <base>` as context), the R2 delta bundle, and that reviewer's ledger (`fixed:`/`disagree:`/`declined:` + evidence). Ask it to verify open IDs + changed code only (reading omitted/intended names-only paths before `APPROVE`) and mark each ID `resolved` or `still open: <reason>`. Re-check independence if a new writer joined (never resetting budget).

## 5. Stop and Ship

- **Agreed:** every active reviewer approves current behavior diff, quorum met, zero open blockers/shoulds, zero unwaived `pause: true` tripwires, and no concern of your own (resolve any dropped reviewer's open findings yourself).
- **Stuck:** disputed blocker/should after 2 replies, unwaived `pause: true` tripwire, or budget exhausted; show stuck summary and ask.

Do not push unreviewed behavior edits during the loop (beyond caller's early draft of `<r1-sha>`); commit the exact reviewed tree (`<reviewed-sha>`) after agreement, then stamp and verify [Review line](references/change-bar.md#review-line) via `python3 ../planf3/scripts/spec_guard.py prepare --base <base> --head HEAD --reviewed-head <reviewed-sha> [--spec <plan>] --body-in <in> --body-out <out> --review-line "approved by <models> (run <k>, <N> rounds; written by <providers>)." --json` (add `on <effort>` only if verified; use `patch-id` without a PR body). Run `scripts/footprint.py --base <base> --markdown` (+ `--reviewer`) for optional `<details>` (omit when empty); render `--render-t3` (`html_preview` + `html_render`) **only when explicitly asked**.

Report: rounds, models & assignments, what changed, `Footprint:`, fixed/declined findings, usage if exposed, blind-sample yield (if sampled), pushed or not.

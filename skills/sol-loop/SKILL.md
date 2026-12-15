---
name: sol-loop
description: Reviews a change with independent non-writer models in a bounded fix-and-re-review loop before or after filing a PR. Use when the user says "sol loop".
---

# sol-loop

Models from providers that did not write the code review a diff in a bounded
loop against the [change bar](references/change-bar.md). Keep fixes small,
preferring a cleaner shared-path fix over an ad-hoc patch; guard against scope
creep and push back with evidence when warranted.

## Budget & Risk Tier

- **Routine:** **1** independent non-writer reviewer, **2 rounds** (1 finding +
  1 confirmation). Blind-sample 5 of every 20 routine PRs with a 2nd independent
  reviewer (distinct assignment) and record whether it adds unique findings.
- **High-risk** ([change-bar.md](references/change-bar.md#independent-review): protected paths, auth/payments/migrations/concurrency/data-loss, unknown writer, new runtime dep, paid run, or `>800` behavior LOC): **2** independent non-writer reviewers with **distinct assignments** (`R1`: correctness, edge cases, security; `R2`: spec fit, rollback, simplicity), **3 rounds**.
- **Early stop & confirmation:** Stop early on nits-only. Confirmation rounds count **within** the 2-round routine / 3-round high-risk cap (extend only if the user explicitly asks). If a final-round fix changes behavior with no confirmation round left, or any blocker/should remains open, stop `Stuck`.
- Max 4 runs per PR (check the change bar's run cap). Reviewers may not start
  subagents. Keep a ledger: `id`, reviewer, severity, outcome, usage if returned
  (never guess it).

## 1. Scope

Run `git status --short`. Do not stash, discard, or include unrelated changes;
scope to the change paths if clean, otherwise stop and ask.

Find base after `git fetch origin`:
- PR: `git merge-base HEAD origin/<baseRefName>` (confirm `HEAD` is PR head or
  ahead only by this change).
- Local / supplied: `git merge-base HEAD <supplied or origin/default-branch>`
  (never an unrebased tip; without remote, use named base or `HEAD`).
- Covered SHA (caller-supplied): Round 1 reviews `git diff <covered sha>`, with
  base diff as context, while that line still counts and is an ancestor of `HEAD`.

State intent and out-of-scope in 1–2 sentences (folding in any linked spec or
non-goals). Run focused + negative-control checks (costly soaks and paid runs
wait until after review), and run:
`python3 scripts/footprint.py --base <base> --json` (pass `--paths` when scoped,
`--plan <spec>` and `--phase <N>` when linked). Read `line` (`Footprint:`),
`high_risk_size`, `test_or_docs_only`, and `tripwires[*].pause`. If the whole diff is plain docs only (no code, config, tests, manifests, or
agent instructions), stop before picking reviewers, compute `patch-id` via
`../planf3/scripts/spec_guard.py patch-id --base <base>`, and return
`Review: none patch-id=<id> (non-behavior change).`

## 2. Start Reviewers

In T3 Code, call `orchestrator_capabilities`. Pick non-writer provider(s) by
the change bar's independence rule (latest flagship per provider; honor
user-named non-writer models; never hardcode IDs or substitute a writer
provider). Invoke each reviewer with `delegate_task` (`role: "review"`,
`mode: "async"`, new `clientRequestId` per call; never `t3_thread_send`,
`create_threads`, or `t3_thread_launch`). Outside T3, a native subagent counts
only if it runs a non-writer provider's model.

Drop a reviewer after 2 failures and note it in the report. Stop `UNREVIEWED`
when fewer independent providers remain than required (1 routine; 2 high-risk or
unknown writer). Start all reviewers for the round together; never show one
reviewer another's findings. Do not edit scoped files while review runs; wait
for notices without polling. Timeout, error, or no reply is not approval.

Round 1 brief (`<P>` is `R1` or `R2`; omit `Course:` if no `specs/COURSE.md`):

```
Review only. Do not edit, commit, push, comment on PRs, or start subagents.
Role: <Routine full review | R1: correctness, edge cases, security | R2: spec fit, rollback, simplicity>
Repo: <abs path> Base: <sha> Intent: <intent> Out of scope: <scope>
Checks: <observed focused + negative-control results>
Footprint: <footprint.py line>
Course: <accepted North Star, relevant Non-Goals, touched-area Invariants; never Inferred or PROPOSED>
See: git diff <base> [-- <paths>]; git status --short (read untracked).
Covered: <sha or none>. When set, review git diff <covered sha> with base diff as context.
Read-only: run no test suites (Checks has results); at most one focused inspection command.
Skip style unless it hides a bug. Prefer simpler code over ad-hoc patches. Flag unneeded code/tests/guards.
blocker = intended case wrong. should = real bug callers hit in intent, unrequested behavior, a test passing
without the fix, or diff-introduced bloat (tag delete|reuse|stdlib/native|yagni|wrong-layer|spaghetti-branch
with a concrete replacement), or violation of accepted Course Non-Goal/Decision/Invariant.
Test/harness/fixture code: only false-pass/false-fail, secret leaks, unclosed resources, or security/data-loss
are blocker/should; improbable harness edge cases are nits. nit = everything else.
Reply:
VERDICT: APPROVE or CHANGES
SCOPE: ok | creep: <file:line> <why>
<P>1 [blocker|should|nit] <file>:<line> <claim>. Fix: <suggestion>
```

## 3. Answer Findings

Verify every finding and severity yourself (apply the test-code severity rule).
Downgraded blockers/shoulds that a reviewer still contests after 2 replies are
`Stuck`, not nits.
- **Agree:** smallest fix (prefer delete/narrow over new option/helper); add a
  focused failing-then-passing test if intent needs it.
- **Disagree:** explain with file:line or observed command evidence.
- **Out of scope / nit:** decline in one line and list as follow-up.

Update the ledger, re-run focused checks + the exact Step 1 `footprint.py`
command, and cut first if fixes grew the diff. Never force drive-by refactors
for pre-existing `over-1000` files.

## 4. Next Round

While budget remains, send a fresh round (`delegate_task` in T3, or saved native
ID) only to non-dropped reviewers with an open blocker/should or whose approval
no longer covers the current behavior diff. Include the Round 1 brief, that
reviewer's ledger (`fixed:` / `disagree:` / `declined:` + evidence), base diff,
and delta since its last round; ask it to check open IDs and changed code only
and mark each old ID `resolved` or `still open: <reason>`. Re-check independence
if a new writer joined (never resetting the round budget).

## 5. Stop and Ship

- **Agreed:** every active reviewer gives `APPROVE` on the current behavior
  diff, required independent providers approved, zero open blockers/shoulds,
  zero unwaived `pause: true` tripwires (`footprint.py --json`), and no concern
  of your own. Resolve any dropped reviewer's open findings yourself.
- **Stuck:** disputed blocker/should after 2 replies, unwaived `pause: true`
  tripwire, or budget exhausted. Show the change bar's stuck summary; user decides.

Do not push during the loop; commit the exact reviewed tree after agreement and
compute `patch-id` with `python3 ../planf3/scripts/spec_guard.py patch-id --base <base> --head <sha>`.
Record the canonical [Review line](references/change-bar.md#review-line) with
`patch-id=<id> head=<sha>` and `run <k>` counted from the PR's run lines (add
`on <effort>` only if verified).

Run `scripts/footprint.py --base <base> --markdown` (same scope + `--reviewer`
entries) to produce the optional PR `<details>` block (returns empty on clean
diffs; omit when empty). Render the T3 HTML Drift Card (`--render-t3 <path>` +
`html_preview` + `html_render`) **only when the user explicitly asks**.

Report: rounds, models & assignments, what changed, `Footprint:`, fixed/declined
findings, usage if exposed, blind-sample yield (if sampled), and pushed or not.

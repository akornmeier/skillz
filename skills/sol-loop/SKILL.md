---
name: sol-loop
description: Reviews a change with independent models (OpenAI's latest flagship unless OpenAI wrote it, plus a cross-check from another provider) in a bounded fix-and-re-review loop before or after filing a PR. Use when the user says "sol loop".
---

# sol-loop

This is a workflow for making your code changes more correct before (or
sometimes after) filing a pull request: models from providers that did not
write the code review it in a loop, by the [change bar](references/change-bar.md).

Keep fixes small, preferring a cleaner shared-path fix in touched code over
an ad-hoc patch. Guard against scope creep and don't be scared to push back.

## Budget

- Default: 3 rounds total. Round 1 is full. Later rounds check only
  changed code and open findings.
- Test-only / docs-only PRs (`test_or_docs_only` from `footprint.py`, `0`
  production-code lines): cap at 2 rounds (1 finding + 1 confirmation),
  overriding extension; any blocker or should still open after round 2 ends
  Stuck, never ships.
- Extend to 5 only for security, permissions, auth, data loss, or
  state/concurrency, while a blocker or should stays open with evidence. Or when
  the user asks.
- Stop early if a round returns only nits. Declined nits and non-behavior
  fixes need no new round.
- Budget counts finding rounds. When the last finding round's fixes change
  behavior, run one confirmation round on open ids and changed code only.
  Any blocker or should still open or new there means stuck.
- Two reviewers, chosen in step 2. A round runs one or both.
  Neither may start subagents or reviewers.
- A PR gets at most four runs; check the change bar's run cap first.
- Keep a ledger: id, reviewer, severity, outcome, usage if returned. Never
  guess it.

## 1. Scope

Run `git status --short`. Do not stash, discard, or include unrelated
changes. Limit review to the change paths if they separate cleanly.
Otherwise stop and ask.

Find the base after `git fetch origin`:

- PR: `gh pr view <n> --json baseRefName,headRefOid`. Check out the branch
  only if clean. Confirm `HEAD` is the PR head, or ahead only by this
  change. Base: `git merge-base HEAD origin/<baseRefName>`.
- Local: `git merge-base HEAD origin/<default-branch>`. No remote: a base
  the user names, or `HEAD` for uncommitted changes only.
- Supplied: when a calling skill or the user gives a base commit/ref, use
  `git merge-base HEAD <supplied>`, never the unrebased tip itself. A caller
  may also supply a covered sha. Round 1 then reviews
  `git diff <covered sha>`, with the base diff as context only, while that
  line still counts and its commit is an ancestor of `HEAD`.

The change is base to working tree in those paths, with untracked files.
Use one diff command all rounds. State intent and out-of-scope in 1-2
sentences, folding in any caller-supplied spec/course paths and non-goals.
Run the [change bar](references/change-bar.md), `scripts/footprint.py --base <base> --history 3 --json`
(with `--paths` when scoped and `--plan <spec>` when a linked plan is supplied),
and its pre-push checks; put their results and `line` (`Footprint:`) in the brief,
and read `test_or_docs_only`, `tripwires[*].pause`, and `history` (forwarding
`history` to Course Check when triggered). When `specs/COURSE.md` exists, include an
inline `Course:` block with only accepted text (North Star, relevant Non-Goals,
and touched-area Invariants; never `Inferred` or `> PROPOSED` text). Do not
send code this change breaks. If the whole diff is non-behavior, stop before
picking reviewers, run Step 5's drift report without reviewer entries, and
return `Review: none (non-behavior change)`.

## 2. Start the reviewers

In T3, call `orchestrator_capabilities`. Pick reviewers by the change bar's
independence rule. Primary OpenAI reviewer (`S`): use the OpenAI model the user
names, else OpenAI's latest flagship listed by `orchestrator_capabilities`
(preferring the newest flagship line, such as Astra, over older lines); skip
OpenAI when an OpenAI model wrote code. Cross-checks (`X`, then `Y`): one the
user names if its provider is not a writer, else the latest flagships of
providers that are neither OpenAI nor writers. When OpenAI is out, use two
cross-checks. Do not hardcode an ID. Record provider, model, and
effort only if exposed. Use `delegate_task` for each reviewer every round
(`role: "review"`, `mode: "async"`). Save each `taskId`. New
`clientRequestId` per call. `childThreadId` is storage, not the next target.
Do not use `t3_thread_send`, `create_threads`, or `t3_thread_launch` for
review.

If T3 tools are not listed, try one direct capability call. Outside T3, a
native subagent counts only if it runs a non-writer provider's model. Never
substitute a writer's provider. A reviewer that fails twice is dropped.
Continue with the independent reviewers that remain, and say so in the
report. Stop with `UNREVIEWED` (via Step 5's drift report) when fewer
independent providers remain than required: one, or two when a writer's
provider is unknown.

Start both at once with the same round 1 brief. Ids are `S1`, `S2`... for
OpenAI, and `X1`, `X2`... and `Y1`, `Y2`... for cross-checks. Never show one
reviewer the other's findings.

Do not edit scoped files while review runs. Wait for every notice. Do not
poll or start a third reviewer. Timeout, error, or no reply is not
approval. On failure, cancel, verify stop, restart that reviewer with only
its own ledger entries.

Round 1 brief (T3 children get no history; `<P>` is `S`, `X`, or `Y`):

```
Review only. Do not edit, commit, push, comment on PRs, or start subagents.
Repo: <abs path> Base: <sha> Intent: <intent> Out of scope: <scope> Checks: <results>
Footprint: <footprint.py line>
Course: <accepted North Star, relevant Non-Goals, touched-area Invariants; or none>
See: git diff <base> [-- <paths>]; git status --short (read untracked).
Covered: <sha or none>. When set, review git diff <covered sha>; the base diff is context only.
Run no test suites; Checks has the results. Run at most one focused command to confirm a claim.
Read surrounding code. Find bugs, broken callers, mismatch with intent.
Skip style unless it hides a bug. Prefer simpler resulting code over ad-hoc patches. Flag code,
tests, or guards the intent does not need. Other paths, rare cases, small
perf, extra compat: nits, unless they risk security, data loss, or corrupted state.
blocker = intended case wrong. should = real bug callers will hit, in intent;
or unrequested behavior, a test that passes without the change, or diff-introduced
bloat (unneeded new dep, duplicated repo helper or stdlib/native feature,
single-implementation abstraction or pass-through wrapper, ad-hoc branching in a
busy flow, wrong-layer logic, or violating an accepted Course Non-Goal, Decision,
or Invariant). Tag each structural finding (delete, reuse, stdlib/native, yagni,
wrong-layer, spaghetti-branch) and name a concrete replacement; skip vague notes.
In test/harness/fixture code, only false-pass/false-fail bugs, secret leaks,
unclosed-resource leaks, or security/data-loss bugs are blocker/should; defensive
handling of improbable harness failures is a nit.
nit = rest, including style preferences.
Reply:
VERDICT: APPROVE or CHANGES
SCOPE: ok | creep: <file:line> <why>
DRIFT: ok (<1-line fit note against North Star, Non-Goals, and architecture>) | warn: <purpose stretch, architectural leak, or compounding tangle>
<P>1 [blocker|should|nit] <file>:<line> <claim>. Fix: <suggestion> (stable ids <P>1, <P>2...)
```

## 3. Answer findings

Check each finding and severity yourself (applying the change bar's test-code
severity rule to `test/` support and harness files). Another path, rare case, or
small cost is a nit, whatever label it came with, unless it can cause a
security hole, data loss, or corrupted state in the intended change. A
reviewer's blocker or should that you downgrade and the reviewer still
contests after two replies is stuck, not a nit.

- Agree: smallest fix. Prefer delete or narrow over new lock, cache,
  helper, or option. Fix the case that happened. Add one focused test
  that fails without the fix, if intent needs it.
- Disagree: say why, with evidence (file:line, test, output).
- Out of scope or nit: decline in one line. List as follow-up.

Update the ledger. Re-run focused checks, the exact Step 1 `scripts/footprint.py`
command (preserving any `--paths` scope), and `git diff --shortstat <base>` (same
scope). If review grew the diff, cut first. Do not agree just to end the loop. Do
not force drive-by refactors for pre-existing sprawl flagged in `DRIFT: warn` or
`over-1000`.

## 4. Next round

If budget remains, send a next round to each reviewer, except a
dropped reviewer, that has a blocker or should open, or whose approval does
not cover the current behavior diff. A behavior fix made for the other
reviewer counts. Use a fresh `delegate_task`
in T3, or follow up the saved native ID. Send the round 1 brief, that
reviewer's ledger entries (`fixed:` / `disagree:` / `declined:` + evidence),
the same base diff, and the change since its last round. Tell it: open ids
and changed code only. Mark each old id `resolved` or `still open: <reason>`.

If a new writer joined, re-check each reviewer's independence and the
covered line's approvers. Replace a reviewer that no longer qualifies with a
round 1 brief on the whole diff, and review the whole diff if the covered line
stops counting. Replacing a reviewer never resets the run's round budget.

## 5. Stop and ship

Agreed: every reviewer still in the loop gives APPROVE on the current
behavior diff, at least the required number of independent providers
approved, no blocker or should open, no unwaived pause-class tripwire
(`pause: true` from `footprint.py` or reviewer `DRIFT: warn`, per the change
bar), and no concern of your own. A dropped reviewer's open findings stay in
the ledger for you to resolve. Stuck: a blocker or should stays disputed after
two replies, a pause-class tripwire stays unwaived, or budget ends (including
round 2 on a test-only/docs-only PR). Show the change bar's stuck summary. The
user decides. Budget end is not approval. Warn-only (`pause: false`) tripwires
do not block agreement; surface them in `Footprint:`.

Do not push during the loop. Push after agreement only if the user asked
to push, ship, or update the PR. Report agreement for the reviewed tree.
Whoever publishes it (the caller, or sol-loop when the user asked it to
push) commits that tree with no other edits, after any pre-commit guard,
and records the change bar's Review line on that commit, with `run <k>`
counted from the PR's run lines. Add `on <effort>` after a model only if
verified.

On every exit (agreed, stuck, `UNREVIEWED`, or non-behavior), run
`scripts/footprint.py --base <base>` (same `--paths` and `--plan` scope) with
one `--reviewer "<model>|<verdict>|<drift>"` per available reviewer: pass
`--markdown` to emit the collapsible `<details>` block for PR descriptions, and
in T3 Code also pass `--render-t3 <scratch-html>` (outside the repo) and show it
via `html_preview` + `html_render`.

Report: rounds, models, what each reviewer changed, `Footprint:` and diff size
before/after, any tripwires or `DRIFT:` warnings, fixed and declined findings
with reasons, usage if exposed (else say not), why OpenAI or a cross-check was
skipped if one was, pushed or not.

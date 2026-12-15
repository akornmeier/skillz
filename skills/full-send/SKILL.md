---
name: full-send
description: "Takes a change unattended from its current state to a merged PR: prove it, file it, babysit review and CI, then merge. Use when the user says \"full send\"."
---

# Full Send

If the user triggered this, it's because they are not watching this thread, and
they want you to complete the work end-to-end autonomously. Your updates and
your final message go unread until long after you stop. You own the work from
its current state to a merged PR.

If the user did not explicitly request "full send" in some clear way, do not
assume full autonomy. If they did, everything below applies.

The user grants you permission to:

- Merge the PR once the merge gate passes.
- Force-push the PR's own branch after a rebase, only with the checked lease
  `--force-with-lease=refs/heads/<branch>:<pending_lease>` from the guard.
- Use the test methods that Proof needs, without asking first.

## Testing permission

A "full send" request is the permission. If a project file or other
instruction says to ask before a test method, or to leave testing to the
user, this request replaces that rule for this task.

That includes ask-first rules for computer use, browser automation,
simulators and devices, running the app or a dev server, screenshots, and
visual checks. Use the method that gives direct proof. List it in the
report.

Rules about how to test still apply. Follow rules that name the correct
command, fixture, or check. This permission only removes the ask-first or
leave-it-to-the-user step. If a preferred method cannot prove the change,
use a gated method under this permission.

It covers only the tests needed for this task. It does not add permission
for the steps under "Asking the user", such as production changes, data
deletion, or exhausting paid/metered external quotas (cloud browsers, paid APIs
or runners). It also does not bypass a harness or system approval prompt if
one appears.

## Steps

1. **Finish the change.** Start a fresh thread per phase/PR rather than
   chaining milestones in one long thread, and note the run start time for the
   budget cap. Complete the goal from the user's request by the
   change bar's [scope and simplicity rules](../sol-loop/references/change-bar.md#scope-simplicity-tests).
   If you are on the default branch, create a branch first. On the
   branch, run `spec_guard.py pin` per [linked-spec-guard.md](../planf3/references/linked-spec-guard.md).
   On `guard: n/a` (no `prior_runs`), re-run `pin --run-start-head` at later
   gates. Otherwise carry `guard_prefix` and `invocation_id`, read protected
   boundaries before editing, run the takeover check (disable auto-merge,
   dequeue), and gate commits and pushes. On an existing PR, apply the
   [change bar](../sol-loop/references/change-bar.md)'s auto-merge rule, even
   on `guard: n/a`.
2. **Prove it.** Get proof for every change you made. See "Proof".
3. **Get feedback.** Use the `sol-loop` skill to verify changes. It reviews
   with independent models (change bar). Pass it the merge base, linked plan
   and `specs/COURSE.md` paths (so `footprint.py --plan` checks unplanned files
   and `sol-loop` inlines accepted North Star, Non-Goals, and touched-area
   Invariants), and a one-sentence non-goal. Follow the change bar's outcome
   table. `sol-loop` Step 5 owns rendering the T3 Code HTML Drift Card (to a
   scratch path outside the repo) on every exit, including before pausing on
   Stuck or a pause-class tripwire (`pause: true` from `footprint.py` or
   `DRIFT: warn`); re-render from `full-send` only if an exit skipped `sol-loop`
   or the publish candidate changed afterward. Run [Course Check (Layer 2)](#course-check-layer-2)
   when triggered. Stuck: ask with its stuck
   summary, record the answer, and continue. `UNREVIEWED`: file a draft through
   Step 4 (on an existing PR, apply the change bar's draft rule before pushing),
   then ask with the unreviewed options before Step 5. Decide disputed nits
   yourself and list them in the report.
4. **File the PR.** On a clean tree, run the guard's rebase gate (`rebase-pin`,
   or `pin --pre-rebase-head` on `guard: n/a`), rebase onto its `base_sha`, run
   `survival` if guarded, apply the change bar's rebase rule (a new round
   when it says), then `check --stage pre-push`. Push that `cand_sha`,
   then use `file-pr` publish-only (no commits or pushes in it). If guarded,
   run `bind-pr` and pass its `guard_prefix` and `invocation_id` to Step 5.
   Add one short line to the description that says how you proved the change,
   the collapsible `<details>` Architecture & Course Drift block (from
   `footprint.py --markdown`), the `Footprint:` line, and the Review line. Keep
   warn-only (`pause: false`) tripwires in `Footprint:` and the report;
   never edit `specs/COURSE.md` solely to log a file-size warning.
5. **Babysit the PR** with the `babysit-pr` skill. Fix real findings and CI
   failures. Get proof for each fix before you push it. Before each push,
   follow babysit-pr's fix rule (change bar).
6. **Merge** when the merge gate passes.
7. **Report** in your final message: the PR link, the merge commit, your proof,
   the `Footprint:` line and any warn-only tripwires, each decision you made for
   the user, doc or plan updates, course proposals.

Stay active from step 1 to step 7. If you end your turn while checks or reviews
are pending, the work stops, because nobody will prompt you again. Wait with the
watcher from `babysit-pr`, so something wakes you when the PR changes. In T3
Code that is `watch_pull_request`. Keep the watch active while you wait. If you
stop before the merge to hand off or ask, call `unwatch_pull_request` first.

## Proof

Proof is evidence you observed yourself in this session: command output, a
reproduction, a screenshot. Use the most direct proof the change allows:

- Reproduce the original failure, apply the fix, then watch the same
  reproduction pass.
- Run checks by the change bar's
  [check tiers](../sol-loop/references/change-bar.md#check-tiers), skipping
  local benchmarks (`bench:*`) and cross-engine matrices when neither
  production code nor that suite changed and required CI covers it.
- Before launching any paid or metered remote run, check remaining quota when
  observable; refuse to start and ask if remaining quota is below the run's
  worst-case estimate, leaves `<20%` buffer, or cannot be verified for an
  unbudgeted paid run.
- Add one focused test that fails without the fix, when the behavior has none
  and the repo has a test setup.
- For UI and runtime behavior, run the app and look at the change. Green mocked
  tests do not prove that the user experience works. Attach screenshots to the
  PR when they help and you have a way to upload them.

Follow the change bar's [test rules](../sol-loop/references/change-bar.md#scope-simplicity-tests).
If you cannot find a way to prove a change, you lack full confidence. Ask the user.

## Course Check (Layer 2)

Never run a polling monitor. Invoke **one** cheap, read-only `delegate_task`
(`role: "review"`, independent non-writer provider, fast/cheap model tier if
exposed) **only** when: (a) a Layer-1 pause-class tripwire fires, (b) a task
wants to pivot into a workaround for a blocked dependency, or (c)
`footprint.py --history 3 --json` reports `zero_prod_streak >= 2`. If multiple
triggers fire on the same PR, run **one** combined check. Send accepted
`specs/COURSE.md` + the last 3 commits/PRs' prod/test/doc stats + trigger
reason for `VERDICT: PROCEED | SIMPLIFY | PAUSE` (2-3 lines of rationale). On
any Layer-1 trigger (a), advise or apply a clean agent-fixable `SIMPLIFY` cut
without ever silently waiving the mandatory user pause even on `PROCEED`; on
standalone (b)/(c), act directly on `PROCEED` (continue and log), `SIMPLIFY`
(cut first), or `PAUSE` (ask the user). Without an independent provider, pause
on (a)/(b) or log `Course Check: skipped` and warn on (c).

## Merge gate

Full confidence means all of these are true on the latest commit:

- Your proof covers every change in the diff.
- The Review line covers the head: approved, none, or waived (change bar).
- Required checks are green.
- Each review finding is fixed or dismissed with a written reason.
- Required approvals are satisfied, and no human review still requests changes.
- The branch is up to date with its base branch, and GitHub reports it as
  mergeable.

Merge with the method the repo uses. Check the allowed methods and recent merged
PRs. First run the guard's final check (`check --stage final`, or `pin` on
`guard: n/a`), and never enable auto-merge while checks or reviews are pending.
Head-pin a direct merge to the checked `cand_sha` (`expectedHeadSha` with
`auto: false`, or `--match-head-commit`). Use auto-merge or a merge queue only
as the guide's CI-guard rule allows, and stay until GitHub reports it merged.
Merge through branch protection as configured. Never use `--admin` or other
bypasses.

## Asking the user

A question in a normal message goes unseen, and the thread looks done. To ask
the user something, use the harness's question tool so the thread shows that
it is waiting: `AskUserQuestion` in Claude Code, `request_user_input` in Codex,
or the question tool your harness has. Put all the context in the question:
the PR link, what blocks you, and the options with your recommendation first.

Ask only when you cannot continue alone:

- You cannot prove the change.
- The merge gate cannot pass, and you cannot fix that yourself.
- The next step is outside the grant above: deleting data, touching production,
  changing things outside the repo, closing a PR, or force-pushing any other
  branch.
- The goal is ambiguous in a way that changes the result.
- Another PR makes this one obsolete.
- A deliberate blocker: protected code paths, withheld access, a guard takeover
  or merge-queue Ask, or an unrequested change to accepted criteria, course, or
  ADRs, never overriding Testing Permission for test methods.
- A pause-class systemic tripwire from the [change bar](../sol-loop/references/change-bar.md#scope-simplicity-tests)
  (`pause: true` from `footprint.py --json` or reviewer `DRIFT: warn`, asked
  with trade-offs, recommendation, and Layer-2 Course Check note; `pause: false`
  warnings stay non-blocking).
- **Wall-clock / turn cap:** **45 minutes** or **35 turns** elapse without
  reaching Step 4 (pause with progress summary and options).
- **External quota floor** (see Proof) or a **Course Check (Layer 2)** `PAUSE` verdict.
- A failure reaches the change bar's [two-attempt stop](../sol-loop/references/change-bar.md#scope-simplicity-tests).

Decide everything else yourself with sensible defaults, and list those decisions
in the report.

If no question tool is available, or the tool returns no answer, take the safe
path: leave the PR open and unmerged, and start your final message with the
question.

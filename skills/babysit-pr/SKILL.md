---
name: babysit-pr
description: Monitor a pull request through review and CI. Use when the user asks to monitor, watch, or babysit a PR.
---

# Babysit PR

`sol-loop` reviews every behavior change you push
([change bar](../sol-loop/references/change-bar.md)). Comments from people or
apps are findings to verify, never a gate to wait for.

## Waiting

Never write your own watcher, polling loop, or `sleep` loop. Use one watcher
per PR: `watch_pull_request` in T3 Code, `pr-wait` everywhere else. Never run
both on the same PR. Every watcher on a GitHub account shares one rate limit.

### In T3 Code: `watch_pull_request`

Handle the existing checks and comments first. Then call
`watch_pull_request` and end your turn. T3 Code wakes you with a message when
a check fails, the required checks pass, someone comments or reviews, or the
branch conflicts.

- **Only the thread that owns the PR watches it.** If you are a delegated
  child task (a reviewer, a Sol round, any `delegate_task` child), never call
  `watch_pull_request`. The parent owns the PR. Do not watch PRs you are not
  working on.
- **A wake is news, not a merge decision.** Check the merge gate yourself.
- **Unwatch when you hand off.** A watched thread stays in Working and out of
  the user's inbox. When you stop (ready, blocked, or asking the user a question),
  call `unwatch_pull_request` first. A merge or close ends the watch on its
  own.
- **"Stopped watching, could not read it"** usually means GitHub's rate limit
  is used up. Run `gh api rate_limit --jq .resources.graphql` before you
  watch again. If `remaining` is near 0, wait for `reset` with one background
  command, then watch again. Never watch again in a tight loop.

### Everywhere else: `pr-wait`

Wait with `scripts/pr-wait` from this skill's directory (use its absolute
path).

```bash
pr-wait <pr> [--repo owner/name] [--until ready|green|any-change]
```

It prints one line per real event. It exits 0 when the `--until` condition is
met or the PR merges, 1 when it needs you (a required check failed, conflicts,
unresolved threads, PR closed), and 2 on bad input.

- `ready` (default): required checks green, no unresolved threads, and the
  branch not BEHIND its base. Use this to babysit.
- `green`: required checks only.
- `any-change`: exit on the first event.

In Claude Code, run it with the Monitor tool at its maximum `timeout_ms`, so
each line wakes you. A monitor expires after at most 30 minutes; when it does,
start `pr-wait` again. Without a monitor, run it as one long command. It ends
on its own.

Start it again after you push, after you handle an exit 1, after a monitor
expires, and after a resume. Its first run for a PR only records what already
exists, so handle existing checks and comments before starting it.
It remembers what it already reported, so nothing that arrived in between is
lost. If it says another pid already watches the PR, do not start a second one.
Kill the old one only if its events do not reach you.

With either watcher: when an event needs no action, end your turn without a
message. Never post or say "still waiting".

## GitHub rate limits

`gh pr create`, `gh pr view`, and `gh pr checks` use GraphQL. When GraphQL is
used up, the REST limit is separate and usually still has room. Use
`gh api repos/<owner>/<repo>/pulls/<n>` to read a PR, and
`gh api repos/<owner>/<repo>/commits/<sha>/check-runs` for checks.

## Reviews

Act on checks for the current head and on review threads that are still
unresolved. Skip comments that a later push already addressed. Verify every
finding against the source before changing code. Fix real findings and CI
failures, distinguish repository failures from infrastructure flakes, and reply
with a written reason when dismissing false positives. Follow the change
bar's [test rules](../sol-loop/references/change-bar.md#scope-simplicity-tests), even on `guard: n/a`.

Review behavior changes before pushing them (change bar). If no Review line
covers the head (none yet, or coverage lost in a rebase), run `sol-loop` by
the round scope before calling the PR ready. Before pushing a behavior fix
(CI, review, conflict edit) or a rebase that loses coverage, watch the
focused check pass, then run `sol-loop` with the covered sha and update the
Review line. Put
every fix from one wake into one loop and one push, within the run cap.
Stuck: don't push; ask with the stuck summary. Unreviewed: follow the
change bar's draft rule, then tell the user.

When fix pushes reach the change bar's [two-attempt stop](../sol-loop/references/change-bar.md#scope-simplicity-tests),
stop pushing, unwatch (`unwatch_pull_request` or stop `pr-wait`), and escalate
with logs.

### Spec guard

- **Start.** Follow [linked-spec-guard.md](../planf3/references/linked-spec-guard.md); `spec_guard.py` does the git work. From `full-send` Step 5, reuse its `guard_prefix` and `invocation_id` and pass both on every call. Otherwise run `spec_guard.py pin --repo <owner/repo> --pr <n> --head-sha <headRefOid> --branch <headRefName>`, confirming the checkout is the PR before using local changes; non-empty `prior_runs` means resume or ask. On `guard: n/a`, keep `initial_head_sha` and `initial_merge_base` and re-run `pin --run-start-head` at later gates.
- **Takeover.** While guarded, with non-empty `prior_runs`, or before a push that activates the guard: the PR must be open, auto-merge off, and outside any unguarded merge queue. Standalone, ask instead of changing the user's setting; under `full-send` or `half-send`, disable or dequeue it.
- **Before applying** any review or CI fix, read the fetched base's protected boundaries and accepted decisions from `pin`.
- **Review drift.** Check suggestions against the PR goal, any bound spec, and accepted `specs/COURSE.md` or ADR entries. Decline requirement drift with a reason citing the spec or decision; ask when a reviewer finds a real spec flaw. Record an approval with `spec_guard.py approve` only after the user gives it.
- **Rebase.** Run `rebase-pin` (guarded) or `pin --pre-rebase-head` (`guard: n/a`) first, keep `pending_lease` and `pre_rebase_head` until the push lands, and run `survival` right after a guarded rebase.
- **Before pushing** any rebase, review-fix, or CI-fix commit, run `check --stage pre-push` (or `pin --cand-sha` while skipped) and push its `cand_sha` with `git push <push_endpoint> "${cand_sha}:refs/heads/<branch>"`, adding `--force-with-lease=refs/heads/<branch>:<pending_lease>` only after a rebase.
- **Spec sync.** Convert a legacy HTML spec first, as planf3's [Convert legacy plans](../planf3/SKILL.md#convert-legacy-plans) says. When a fix invalidates a bound spec's proof, run `plan.py reset <spec> <task> --stale` until it is proven again, record new results with `plan.py set`, and run `plan.py validate <spec>`.

If a finding is not worth addressing, reply with a written reason and
resolve the thread. Use the `leaving-pr-comments` skill for every comment
posted on the user's behalf.

Screenshots and videos help as well, when you have a way to upload them.

Apply the change bar's scope and simplicity rules to every fix, and list
declined findings as follow-ups.

## Base branch and merging

Keep an eye on changes to `main` and rebase when needed. `pr-wait` reports when
new base commits touch this PR's files, and when the PR becomes BEHIND or DIRTY.
`watch_pull_request` reports conflicts only, so check for BEHIND yourself
before you call the PR ready.
If an overlapping PR makes this one obsolete, stop monitoring, report it to the
user, and ask before closing the PR unless closure was explicitly authorized.

If nothing has changed, stay quiet rather than posting filler comments. Stop
when `pr-wait` exits 0, or in T3 Code when the merge gate passes on the latest
head. Merge only when the user explicitly requested it; otherwise report that
the PR is ready. Never enable auto-merge while checks are pending. Before
calling it ready or merging, even after `pr-wait` exits 0, confirm a covering
Review line (approved, none, or waived), run the final-head base check
(`spec_guard.py check --stage final`, or `pin` while skipped), head-pin a direct
merge to the checked `cand_sha` (`expectedHeadSha` or `--match-head-commit`),
and ask if a guarded PR's required merge queue lacks a qualifying `merge_group`
CI guard. A watcher's exit 0 is not the merge gate. Right before a merge, run
`git fetch` and check the PR again: required checks and approvals, no
changes-requested review, no unresolved threads, and a Review line that covers
the head. Never merge when it is BEHIND or DIRTY, or when base commits that
landed after the last green run touch this PR's files. Rebase, push, and wait
for green again.
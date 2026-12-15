# Change bar

Every change meets this bar before it ships. `sol-loop` owns it.

## Independent review

- **Writers:** every model that wrote code in the diff, including subagents
  and models named in commit trailers or PR attribution lines. No AI
  attribution means human-written. A harness named without a model is an
  unknown provider. Independence quorum: one non-writer provider, or two
  when any writer's provider is unknown.
- **Independent:** a read-only reviewer whose provider (OpenAI, Anthropic,
  Google, Meta: the maker, not the harness) wrote none of the diff. A fresh
  context or another model from a writer's provider is not independent. An
  approval stops counting if a later writer shares the approver's provider.
- **Behavior:** code, tests, config, build files, agent instructions.
  Non-behavior: comments, formatting, and prose no program or agent reads.
- **Round scope:** a PR with no covering line gets a round on its whole diff.
  Later rounds review `git diff <covered sha>` while that line still counts
  and its commit is an ancestor of the head; else the whole diff again. A
  fix-only round's line lists only still-counting models that approved both
  the earlier line and this round; if fewer than the quorum overlap, review
  the whole diff.
- **Auto-merge:** before working on an existing PR with no covering line,
  turn auto-merge off and leave any merge queue (standalone: ask first).
- **Run cap:** a PR gets four sol-loop runs: its first review plus three
  more. Add one line per run to the PR description (`run <k>: <outcome>;
  fixed <what>`). Before a fifth, ask the user with those lines. Test-only or
  docs-only PRs (`0` production-code lines) cap at 2 rounds per run (1 finding
  + 1 confirmation; any blocker/should still open after round 2 ends `Stuck`).

## Review line

Keep exactly one, above the model and harness line or at the end of the
description. `<sha>` is the commit made from the reviewed tree with no other
edits: commit, write the line, then push that commit. Outside the rebase
rule, `<sha>` must be the head or an ancestor of it.

- `Review: approved at <sha> by <models> (run <k>, <N> rounds; written by <providers>).`
  A satisfied council meeting the quorum writes `... by council (<members>).`
- `Review: none (non-behavior change).` Every commit since the base.
- `Review: waived by user at <sha> (run <k>; <reason>).` Also records an
  answer to a stuck ask as `(run <k>; <id>: <decision>)`.
- `Review: unreviewed (<reason>).` No independent reviewer was reachable.

A line covers the head when every later commit is non-behavior. After a
rebase it still covers when `git range-diff <old-base>..<sha> <base>..HEAD`
shows the same patch and no new base commit touches the PR's files; set
`<sha>` to the head and add `rebased from <old sha>`. Else run a new round,
before pushing the rebase if the old head was covered.

| Outcome | File | Push | Ready or merge |
| --- | --- | --- | --- |
| Covering approved, none, or waived | ready PR | yes | yes |
| Unreviewed | draft PR | to a draft PR only | no |
| Stuck | no | no | no |

Convert a ready PR to a draft before an unreviewed push, or don't push. Once a
later round covers a draft you opened unreviewed, update the line and mark it
ready. Stuck: ask with the finding, both positions, trade-offs of each choice
(risk if wrong, diff size and scope, time), and a recommendation. Unreviewed:
give the reason, options (wait for a route, waive, leave as draft), trade-offs,
and a recommendation.

## Check tiers

Reuse any tier's result while its inputs match. Reviewers run no suites.

- **Focused:** the reproduction, plus tests, types and lint for touched
  files, after each coherent fix.
- **Pre-push:** CI's fast jobs (typecheck, lint, unit tests), before the
  first round and before each push.
- **CI-only:** end-to-end, browser or platform matrices and slow suites,
  unless the change targets that area or no required CI covers it. Benchmarks
  (e.g. `bench:*`) and full cross-engine matrices also stay CI-only when
  neither production code nor that suite changed and required CI covers them.
- After a CI failure, rerun only the narrowest failing check (a test,
  typecheck or build step); a flake gets one rerun of that job.

## Scope, simplicity, tests

Before the first round and before each push, check the change's paths in
`git diff <base>` plus untracked files, run `sol-loop`'s `scripts/footprint.py --base <base>`
(adding `--paths` when scoped), and put the result, `Footprint:` line, and
`git diff --shortstat <base>` before and after in the brief. Put `Footprint:`
above `Review:` in the PR description.

1. **Scope:** name the request clause each changed file serves. Revert your
   own edits that serve none (drive-by refactors, renames, reformatting,
   "while here" fixes) and list them as follow-ups. Leave the user's
   unrelated work alone and out of the change.
2. **Simplicity:** follow the ladder, stopping at the first rung that holds:
   need and purpose fit → existing repo helper/pattern → stdlib or native
   platform → already-installed dependency → minimum new code. Simpler
   resulting code beats smallest diff: fix the shared root cause over caller
   guards, and delete or narrow branches in touched files before adding a
   helper, flag, layer, wrapper, cache, or dependency. Keep trust-boundary
   validation and data safety. Mark deliberate shortcuts with a comment:
   `simplicity: <ceiling>; <upgrade trigger>`. If review grew the diff, cut first.
3. **Tripwires:** pause and ask with the stuck summary (trade-offs and a
   recommendation; `half-send` hands off Blocked) on any `pause: true`
   tripwire from `footprint.py` — unrequested runtime or dev dependencies
   (`new-dep`, `new-dev-dep`), lockfile growth `>25` net packages
   (`lockfile-delta`), unplanned install-policy edits (`install-policy`), new
   `<=1,000 -> >1,000` crossings or `>150` net lines added to an
   already-`>1,000` file (`over-1000`), or unplanned new code modules
   (`unplanned-code`) — or a reviewer `DRIFT: warn`. Growth `<=150` net lines
   on an already-`>1,000` file and `shortcut-no-trigger` markers are warn-only:
   surface them in `Footprint:` and the report; never edit `specs/COURSE.md`
   solely to log a file-size warning.
4. **Tests:** each new or changed behavior assertion goes through a real
   entry point and fails without the change (seen once, before or after the
   fix). Reject tests that mock the unit under test, assert implementation
   details instead of behavior, snapshot non-contract output, duplicate a
   case, or only raise coverage. Never weaken, skip or delete a test to get
   green; an intentional behavior change may update tests, noted in the report.
   **Test-code severity:** in `test/` support/harness/fixture code, only
   false-pass/false-fail bugs, secret leaks, unclosed-resource leaks, or
   security/data-loss bugs are `blocker`/`should`; defensive handling of
   improbable harness failures is a `nit`.
5. **Two attempts:** stop after 2 consecutive failed fix attempts for the
   same diagnosed failure (same check and failing test or error signature),
   and report both attempts with their logs instead of trying a third. The
   initial failure, infrastructure flakes, duplicate wakes, and different
   failures do not count.

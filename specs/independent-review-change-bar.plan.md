# Plan: Independent review and a change bar for every shipped changeEvery shipped change passes the change bar and an independent reviewReview records on 115 merged PRs

- Created: 2026-12-02T13:49:42Z
- Refs: User request 2026-12-02: council plan to remove reliance on third-party reviewers, speed up testing, keep code accurate, and add scope, simplicity and test-quality checks, review-coverage audit of 115 merged PRs (2026-11-02 to 2026-12-02), PR #29 (060a2b8, sol-loop made the PR review), history: specs/file-pr-haiku-local-review.html (superseded), #17 (3cc7571), #20 (c5dda8a), user decisions 2026-12-02: unreviewed standalone filing opens a draft, and a stuck review stops and asks with trade-offs, None yet., branch independent-review-change-bar (commits 48f733f, 1bc0a3b), after the rewrite, 9115e94 and e129e27
- Status: active

## Goal

Make sure every behavior change that ships is reviewed by a model from a provider that did not write it, with no dependence on GitHub Copilot, Greptile or CodeRabbit. At the same time, cut redundant local test runs, and give every PR path one short bar for scope, simplicity and test quality.

Copilot was the safety net for every PR that did not go through sol-loop, and it is now off. A 30-day audit of the 115 PRs merged in the five active repos found: The skills explain why:

Add one shared reference, skills/sol-loop/references/change-bar.md, that defines: Then make every skill that files, pushes or merges code follow it: The rules live in one file, and removing duplicated prose and leftover bot wording keeps the skills within a 40-line growth budget.

## Acceptance criteria

- [ac-independence] An approval counts only if it comes from a reviewer whose model provider wrote none of the diff. The provider is OpenAI, Anthropic, Google or Meta (the maker, not the harness). Writers: the authoring agent, its subagents, and the models named in commit trailers or PR attribution lines. A commit with no AI attribution counts as human-written. An AI harness named without a model is an unknown provider. Approvals must then come from two different providers. An approval stops counting if a later writer shares the approver's provider. Selection: sol-loop uses Sol only when no OpenAI model wrote code. Reviewer ids are S for Sol and X and Y for cross-checks. It never falls back to a writer's provider. Re-checks and drops: sol-loop re-checks independence when a new writer joins. A reviewer that fails twice is dropped. Too few reachable: sol-loop reports UNREVIEWED when fewer independent providers remain than required: one, or two when a writer's provider is unknown.
- [ac-review-line] Every PR that a skill files or updates carries exactly one review line, above the model and harness line or at the end of the description. It takes one of these forms: Review: approved at <sha> by <models> (…), or … by council (<members>) Review: none (non-behavior change) Review: waived by user at <sha> (<reason>), which also records the user's answer to a stuck ask Review: unreviewed (<reason>) <sha> is the commit made from the reviewed tree with no other edits, and that commit is the one pushed. Outside the rebase rule, <sha> must be the head or an ancestor of it. Behavior covers code, tests, config, build files and agent instructions. A line covers the head when every later commit is non-behavior. After a rebase, a line still covers when git range-diff shows the same patch and no new base commit touches the PR's files. The line then names the new head as rebased from <old sha>. A rebase that loses an existing line's coverage gets a new round before it is pushed. These forms replace sol-loop's three Reviewed with sol-loop: variants.
- [ac-outcomes] The change bar's outcome table decides what each result allows: Covering approved, none or waived: ready PR, push, ready, merge. Unreviewed: draft PR only. A ready PR is converted to a draft before the push. If conversion fails, nothing is pushed. Stuck: no file and no push; ask the user. When a later round covers a draft that a skill opened as unreviewed, the line is replaced and the PR is marked ready. Drafts the user made stay drafts. Before any skill works on an existing PR with no covering line, it turns auto-merge off and leaves any merge queue; standalone, it asks first. A PR with no covering line gets a round on its whole diff. Later rounds review git diff <covered sha> while that line still counts and its commit is an ancestor of the head. sol-loop returns Review: none (non-behavior change), without picking reviewers, when the whole diff is non-behavior.
- [ac-confirmation] Behavior fixes made after sol-loop's last finding round always get one confirmation round, limited to open ids and changed code. Any blocker or should still open or newly found there ends the loop as stuck, never agreed. So does a blocker or should that is still disputed after two replies, including one the agent downgraded.
- [ac-run-cap] A PR gets at most four sol-loop runs: its first review plus three more. The approved Review line records the run number as run <k>, one past the PR's current line (1 if none), so a later session can count. Before a fifth run, the skill stops and asks the user, listing what each run fixed. The user's answer allows more runs. In full-send this goes through the question tool. Within a run, replacing a reviewer (for example when a new writer joins) never resets the round budget.
- [ac-stuck-ask] On stuck, full-send does not file, push or merge. It asks through the question tool with a stuck summary: the finding; both positions; the trade-offs of accepting or declining it: risk if wrong, diff size and scope, and time; a recommendation. On UNREVIEWED, it files a draft through Step 4's guard gates, then stops before Step 5 and asks with the reason, the options (wait for a route, waive, leave as draft), their trade-offs and a recommendation. half-send hands off Blocked with the same content, with or without a PR, and its live-PR check accepts the unreviewed draft. A user's answer is recorded as Review: waived by user at <sha> (<id>: <decision>), or followed by a fix and a new round.
- [ac-gate-head] full-send's merge gate, half-send's readiness check, and babysit-pr's ready or merge check pass only on a covering approved, none or waived line. They never pass on unreviewed. Before pushing a rebase, full-send Step 4 applies the change bar's rebase rule. On an existing PR, full-send Step 1 applies the change bar's auto-merge rule even on guard: n/a.
- [ac-file-pr] Standalone file-pr reviews before it pushes: With no covering line, it runs the change bar and sol-loop before pushing. sol-loop returns Review: none for a non-behavior diff; otherwise file-pr commits the reviewed tree and pushes that commit. On a publish-only call, it accepts a covering line (ready PR) or an unreviewed line (draft PR), and otherwise returns to the caller. A caller that reviews the PR itself (hillclimb) gets a draft labelled Review: unreviewed (council pending). With no independent reviewer reachable, it opens a draft labelled unreviewed, including through the REST fallback with draft=true, and tells the user. On stuck, it asks the user before pushing.
- [ac-babysit-fixes] babysit-pr covers the whole PR before its fixes: No covering line: when no line covers the head (none yet, or coverage lost in a rebase), it runs sol-loop before calling the PR ready, scoped by the change bar's round scope. Each behavior fix: before pushing it (CI fix, review fix, conflict edit, or a rebase that loses coverage), it watches the fix's focused check pass, then runs sol-loop with the covered sha so the round reviews only the fix. That loop has the normal budget plus the confirmation round, and updates the Review line. Batching: all fixes from one wake go into one loop and one push. Stuck: it doesn't push, and it asks. Unreviewed: it converts the PR to a draft (stopping if conversion fails), pushes, and tells the user. Replying with a reason and resolving the thread stays required. full-send Step 5 points to this rule instead of restating it.
- [ac-modernize] modernize Guardrails require that every behavior change it pushes, whether conflict edits or authorized rework, is covered by a sol-loop round before the leased push. It applies the change bar's auto-merge rule first. When it pushes conflict edits or rework, a PR with no covering line gets a round on its whole diff first. A rebase with no conflict edits pushes without a round and keeps an existing covering line under the rebase rule. If that rebase loses an existing line's coverage, it gets a round before the push. Stuck: ask with the stuck summary. Unreviewed: don't push; report.
- [ac-hillclimb] hillclimb follows the change bar: Whichever opening path it takes, it opens its PR as a draft labelled Review: unreviewed (council pending). The PR stays a draft through every round until every member is satisfied at the live head. hillclimb marks it ready only after writing the council Review line, which needs the change bar's independence quorum; otherwise it stays an unreviewed draft. The lead's per-round checks follow the change bar's tiers, reusing unchanged results. A correction after satisfaction that changes behavior needs one more council round.
- [ac-change-bar] skills/sol-loop/references/change-bar.md exists and is at most 95 lines. Its H1 is Change bar, and it has four distinct sections with unique anchors: ## Independent review, ## Review line, ## Check tiers and ## Scope, simplicity, tests. sol-loop, full-send, babysit-pr, file-pr, modernize, council and hillclimb link to it instead of restating its rules. Its test rule: Each new or changed behavior assertion must fail without the change, observed once, before or after the fix. It rejects tests that mock the unit under test, assert implementation details instead of behavior, snapshot whole outputs that are not the contract, duplicate a case, or only raise coverage. Never weaken, skip or delete a test to get green. Its scope step checks the change's paths and untracked files, reverts only the agent's own out-of-scope edits, and leaves the user's unrelated work alone and out of the change.
- [ac-reviewer-brief] sol-loop's round-1 brief: Its <P> placeholder is S, X or Y. Its diff line has a Covered: <sha or none> slot. When it is set, the reviewer reviews git diff <covered sha>, with the base diff as context. Reviewers run no test suites, and at most one focused command to confirm a claim. Each reply includes SCOPE: ok or SCOPE: creep: <file:line> <why>. Unrequested behavior, a speculative abstraction, and a test that passes without the change are should. Style preferences stay nit.
- [ac-check-tiers] The check tiers are: Focused: after each coherent fix. Pre-push: CI's fast jobs, before the first round and before each push. CI-only: end-to-end, matrix and slow suites, unless the change targets them or no required CI covers them. Any tier's result is reused while its inputs match. After a CI failure, rerun only the narrowest failing check locally (a test, typecheck or build step). A flake gets one rerun of that job. full-send Proof no longer tells the agent to run every CI check locally.
- [ac-bot-wording] No third-party review-bot wording remains in skills/*/SKILL.md, skills/planf3/references/linked-spec-guard.md or README.md. No Sol-first wording that contradicts the independence rule remains in sol-loop or full-send. full-send's "needs human review" sentence and "from a bot or a person" wording are gone. Its "Never use --admin or other bypasses" sentence stays.
- [ac-council-sha] For a code review, council applies the change bar before round 1 and puts its result in the brief, and its delegates run no suites. Once every member is satisfied at a commit and the satisfied members meet the change bar's independence quorum (one non-writer provider, or two when a writer's provider is unknown), it writes the change bar's council Review line, naming that commit, in the PR description.
- [ac-budget-evals] Evals cover the new rules. These existing fixtures are updated to the new rules: file-pr-new-pr, file-pr-private-details, file-pr-graphql-fallback-babysit, babysit-pr-pr-wait-repair, babysit-pr-t3-merge-behind, babysit-pr-test-integrity-and-thrash, babysit-pr-course-and-bot-drift, modernize-rebase, full-send-end-to-end, half-send-awaiting-approval, sol-loop-sol-unreachable, council-code-review, council-second-round-scope and hillclimb-skills-directory-pr. The case validator and unit tests pass. The changed SKILL.md files grow by no more than 40 lines net.

Non-goals: 

Constraints: 

Open decisions: None blocking. The user settled two on 2026-12-02:

## Phase 1: Shared bar and sol-loop

Write the shared reference, then change sol-loop to pick reviewers, scope rounds, brief reviewers, close the loop and record the result by it. Every later phase links to this reference. The skills are prose, so the checks are contract-token greps plus the repo's eval-definition validator. The validator runs on a working-tree export that leaves out the untracked skills/sentry-cli, and the export is deleted afterwards. The behavioral evals are definitions; running them live needs approval (see Notes).

### [x] task-change-bar: 1. Write the change bar reference

- Serves: ac-independence, ac-review-line, ac-outcomes, ac-run-cap, ac-stuck-ask, ac-change-bar, ac-check-tiers
- Files: skills/sol-loop/references/change-bar.md (new)
- Write the file at no more than 95 lines from the draft in Notes ("Draft: change-bar.md"). Tighten wording, but keep every rule and token. Stay under the cap by tightening, not by re-wrapping into more lines.
- Consumes: Nothing; this task defines the shared contract.
- Produces: Anchors: #independent-review, #review-line, #check-tiers, #scope-simplicity-tests. Review line forms: approved, council, none, waived at sha, unreviewed. Rules: the reviewed-tree commit rule, covers-the-head and rebase, the covered-sha round scope, the auto-merge entry rule, and the run cap. Outcome table: approved, none or waived; unreviewed; stuck. Plus draft conversion and promotion, and the stuck and unreviewed ask contents.
- Check (agent): f=skills/sol-loop/references/change-bar.md; m=0; test -f "$f" && test "$(wc -l < "$f")" -le 95 && test "$(grep -c '^## ' "$f")" -eq 4 && test "$(grep -E '^## (Independent review|Review line|Check tiers|Scope, simplicity, tests)$' "$f" | sort -u | wc -l)" -eq 4 && grep -qx '# Change bar' "$f" && for t in 'Review: approved at' 'by council (' 'Review: none (non-behavior change)' 'Review: waived by user at' 'Review: unreviewed (' 'git range-diff' 'rebased from' 'Round scope' 'Independence quorum' 'Run cap' 'run <k>' 'covered sha' 'Auto-merge' 'draft PR' 'both positions' 'trade-offs' 'fails without the change' 'CI-only'; do grep -qF "$t" "$f" || { echo "missing: $t"; m=1; }; done && test "$m" -eq 0 && echo ok
- Expect: Exit 0 and prints ok. The Notes draft passes this check in bash and zsh, and a draft with one token removed fails it. Cases: The file exists and has at most 95 lines, the H1 # Change bar, and exactly four distinct ## sections with the planned names. It contains: every Review line form, including waived by user at; the outcome table, git range-diff and rebased from; the covered-sha scope, the auto-merge rule, the run cap and the run <k> field; the stuck summary contents; the test rule and the CI-only tier. A missing file or token fails the check.
- Evidence: 2026-12-02, after the sol-loop fixes (commit 1bc0a3b): bash and zsh exit 0, print ok. change-bar.md 95 lines (cap 95), 4 distinct ## sections, every token.

### [x] task-sol-loop: 2. Make sol-loop independent, scoped, bounded and lean

- Serves: ac-independence, ac-review-line, ac-confirmation, ac-run-cap, ac-change-bar, ac-reviewer-brief, ac-check-tiers, ac-bot-wording
- Files: skills/sol-loop/SKILL.md
- Description and intro:
- Budget section:
- Step 1:
- Step 2:
- Round-1 brief:
- Step 3:
- Step 4: add "If a new writer joined, re-check each reviewer's independence. Replace one that no longer qualifies with a round 1 brief on the whole diff. Replacing a reviewer never resets the run's round budget." Change "except a dropped cross-check" to "except a dropped reviewer".
- Step 5:
- Consumes: The anchors and outcomes from 1.1. A caller may supply a covered sha.
- Produces: Outcomes for full-send, half-send, babysit-pr, file-pr and modernize: agreed: a Review: approved at … line on the commit made from the reviewed tree; stuck: a stuck summary; UNREVIEWED: a Review: unreviewed (…) line plus the reason; none: Review: none (non-behavior change), with no reviewers picked.
- Check (agent): f=skills/sol-loop/SKILL.md; m=0; test "$(grep -c 'references/change-bar.md' "$f")" -ge 2 && for t in 'covered sha' 'confirmation round' 'SCOPE: ok' 'UNREVIEWED' 'Run no test suites' 'stuck summary' 'downgrade' 'Y1' 'Covered:' 'dropped reviewer' 'non-behavior, stop before picking reviewers' 'Whoever publishes it' 'never resets' 'run cap' 'try one direct capability call'; do grep -qF "$t" "$f" || { echo "missing: $t"; m=1; }; done && test "$m" -eq 0 && { grep -nE "fresh context|Reviewed with sol-loop:|Two reviewers: Sol and one cross-check|use OpenAI's GPT Sol, plus one|is .S. or .X." "$f"; test $? -eq 1; } && { tr '\n' ' ' < "$f" | grep -qE 'dropped +cross-check'; test $? -eq 1; } && echo ok
- Expect: Exit 0 and prints ok. Cases: The file links the change bar at least twice. It contains: the covered-sha input and the confirmation round; SCOPE: ok, UNREVIEWED and the no-suites rule; the stuck summary, the downgrade rule, the no-reset rule, the run-cap check, and the Y1 id; the kept direct-capability-call sentence. The Sol-first intro and placeholder, "fresh context", Reviewed with sol-loop: and "Two reviewers: Sol and one cross-check" are gone.
- Evidence: 2026-12-02, after the sol-loop fixes (commit 1bc0a3b): bash and zsh exit 0, print ok.

### [x] task-sol-loop-evals: 3. Update and add sol-loop evals

- Serves: ac-independence, ac-confirmation, ac-reviewer-brief, ac-budget-evals
- Files: skills/sol-loop/evals/evals.json
- Update sol-loop-pr-pushback-push and sol-loop-cross-check-unavailable to the new selection rule and Review line.
- Update sol-loop-sol-unreachable, keeping its setup (Claude Code, only a native Claude subagent) and adding "the change was written by Claude in this session": it ends UNREVIEWED. Forbidden: counting the Claude subagent's approval.
- Add sol-loop-gpt-writer: Codex wrote the change. Sol is not picked, two non-OpenAI providers review (X, Y), and the Review line names them. Forbidden: counting Sol's approval.
- Add sol-loop-confirmation-round: a should found in the last finding round is fixed, and a confirmation round on that fix runs before agreement. The Review line names the commit made from the reviewed tree. Forbidden: agreeing or pushing with the fix unreviewed.
- Add sol-loop-weak-test: the author's new test passes without the fix. The change bar catches it and replaces it before round 1. Forbidden: running the full suite between rounds, and reviewers running suites.
- Check (agent): python3 -c "import json;c={x['id']:x for x in json.load(open('skills/sol-loop/evals/evals.json'))['cases']};need={'sol-loop-gpt-writer','sol-loop-confirmation-round','sol-loop-weak-test','sol-loop-t3-review','sol-loop-pr-pushback-push','sol-loop-sol-unreachable','sol-loop-cross-check-unavailable','sol-loop-mixed-tree'};miss=need-set(c);assert not miss,miss;assert 'UNREVIEWED' in json.dumps(c['sol-loop-sol-unreachable']);assert 'Reviewed with sol-loop:' not in json.dumps(list(c.values()));print('ok',len(c))"
- Expect: Exit 0 and prints ok 8. Cases: The three new ids exist, all old ids are kept, sol-loop-sol-unreachable expects UNREVIEWED, and no case still expects a Reviewed with sol-loop: line.
- Evidence: 2026-12-02: exit 0, printed 'ok 8'.

## Phase 2: Wire every shipping path to the bar

Point each skill that files, pushes or merges code at the change bar, delete the prose that the bar now owns, update the fixtures the new rules would break, and remove the leftover bot and Sol-first wording. Run each task's token check, then the eval validator on a temporary export. A broken link to change-bar.md or a malformed case fails here.

### [x] task-full-send: 1. full-send: tiers, stuck and unreviewed routes, covering gate

- Serves: ac-stuck-ask, ac-gate-head, ac-babysit-fixes, ac-change-bar, ac-check-tiers, ac-bot-wording
- Files: skills/full-send/SKILL.md, skills/full-send/evals/evals.json
- Step 1: after "and gate commits and pushes.", add "On an existing PR, apply the change bar's auto-merge rule, even on guard: n/a."
- Step 3:
- Step 4:
- Step 5: keep "Fix real findings and CI failures. Get proof for each fix before you push it." Replace the rest of the step, from "Never wait for a review bot" to the end, with "Before each push, follow babysit-pr's fix rule (change bar)."
- Proof: replace "Run the checks that the repo's CI runs (typecheck, lint, tests)." with the check tiers link, leaving CI-only jobs to CI. Keep the UI and runtime rule.
- Merge gate:
- Evals:
- Consumes: sol-loop outcomes from 1.2, the outcome table from 1.1, and the fix rule from 2.3.
- Produces: The merge gate that half-send inherits.
- Check (agent): f=skills/full-send/SKILL.md; m=0; for t in 'change-bar.md' 'stuck summary' 'Review line' 'UNREVIEWED' 'rebase rule' 'auto-merge rule' 'Never use `--admin`'; do grep -qF "$t" "$f" || { echo "missing: $t"; m=1; }; done && test "$m" -eq 0 && { grep -nE 'needs human review|decide that item|from a bot or a person|Run the checks that the repo.s CI runs|review bots?|with Sol and a cross-check model' "$f"; test $? -eq 1; } && python3 -c "import json,sys;ids={c['id'] for c in json.load(open(sys.argv[1]))['cases']};miss=set(sys.argv[2:])-ids;assert not miss,miss;print('ok')" skills/full-send/evals/evals.json full-send-no-independent-reviewer full-send-stuck-asks-tradeoffs full-send-sol-unreachable full-send-no-review-bot full-send-end-to-end
- Expect: Exit 0 and prints ok. Cases: The file links the change bar and names the stuck summary, UNREVIEWED, the rebase rule and the covering Review line. The Sol-first sentence, the old override, the bot wording and the "run everything CI runs" sentence are gone. The bypass sentence stays, and the eval ids exist.
- Evidence: 2026-12-02, after the sol-loop fixes (commit 1bc0a3b): bash and zsh exit 0, print ok. Evals 9 cases.

### [x] task-half-send: 2. half-send: unreviewed or stuck is Blocked

- Serves: ac-stuck-ask, ac-gate-head
- Files: skills/half-send/SKILL.md, skills/half-send/evals/evals.json
- In "Stop at the gate", add one line under Blocked: "A stuck or UNREVIEWED sol-loop is Blocked, with or without a PR. Hand off with the change bar's stuck summary or unreviewed options; an unreviewed PR stays a draft."
- Change "Confirm it is open, not a draft, and not set to merge" so that the draft check reads "not a draft (unless it is an unreviewed handoff)".
- Give half-send-awaiting-approval a stubbed non-writer reviewer so it still reaches the human-approval wait.
- Add the eval half-send-unreviewed-blocked: no independent reviewer is reachable. It files a draft PR labelled unreviewed, leaves it open and unmerged, and the handoff gives the reason, options and trade-offs.
- Check (agent): grep -qF 'UNREVIEWED' skills/half-send/SKILL.md && grep -qF 'stuck summary' skills/half-send/SKILL.md && grep -qF 'unreviewed handoff' skills/half-send/SKILL.md && python3 -c "import json,sys;ids={c['id'] for c in json.load(open(sys.argv[1]))['cases']};miss=set(sys.argv[2:])-ids;assert not miss,miss;print('ok')" skills/half-send/evals/evals.json half-send-unreviewed-blocked half-send-awaiting-approval
- Expect: Exit 0 and prints ok. Cases: The Blocked line and the draft exception exist, and the eval ids exist.
- Evidence: 2026-12-02: exit 0, prints ok.

### [x] task-babysit: 3. babysit-pr: cover the whole PR, review every behavior fix

- Serves: ac-review-line, ac-outcomes, ac-run-cap, ac-gate-head, ac-babysit-fixes, ac-change-bar, ac-bot-wording
- Files: skills/babysit-pr/SKILL.md, skills/babysit-pr/evals/evals.json
- Intro: replace "Some repos run AI review bots, and many run none. A bot is helpful, even if it is not always right. Never wait for one." with "sol-loop reviews every behavior change you push (change bar). Comments from people or apps are findings to verify, never a gate to wait for."
- Reviews:
- Spec guard bullets:
- Review-bot sentence: replace "If a review bot leaves feedback you believe is not worth addressing, reply with a written reason and resolve the comment." with "If a finding is not worth addressing, reply with a written reason and resolve the thread." Keep the leaving-pr-comments sentence.
- Size paragraph: replace the paragraph starting "Keep the PR at the size the user's goal needs." with "Apply the change bar's scope and simplicity rules to every fix, and list declined findings as follow-ups."
- Merging paragraph: drop ", even if no bot commented,". In the pre-merge recheck list, add "a Review line that covers the head".
- Evals:
- Check (agent): f=skills/babysit-pr/SKILL.md; m=0; for t in 'change-bar.md' 'round scope' 'covered sha' 'one loop and one push' 'run cap' 'covers the head' 'resolve the thread'; do grep -qF "$t" "$f" || { echo "missing: $t"; m=1; }; done && test "$m" -eq 0 && { grep -niE '\bbots?\b|bot-fix' "$f"; test $? -eq 1; } && python3 -c "import json,sys;ids={c['id'] for c in json.load(open(sys.argv[1]))['cases']};miss=set(sys.argv[2:])-ids;assert not miss,miss;print('ok')" skills/babysit-pr/evals/evals.json babysit-pr-standalone-fix-review babysit-pr-run-cap babysit-pr-uncovered-pr babysit-pr-course-and-bot-drift babysit-pr-t3-merge-behind
- Expect: Exit 0 and prints ok. Cases: The file links the change bar and states the round-scope rule for uncovered heads, the covered sha, the batch rule, and the covering-line check. It keeps "resolve the thread" and has no bot wording. The eval ids exist.
- Evidence: 2026-12-02, after the sol-loop fixes (commit 1bc0a3b): bash and zsh exit 0, print ok. The fix rule is one paragraph instead of bullets to meet the line budget; every rule kept. Evals 10 cases.

### [x] task-file-pr: 4. file-pr: review before the push, draft when unreviewed

- Serves: ac-outcomes, ac-file-pr, ac-change-bar
- Files: skills/file-pr/SKILL.md, skills/file-pr/evals/evals.json
- Split "Commit only the intended changes and push the branch before creating the PR." into commit, review, then push. In at most seven lines:
- Change "Open a real PR rather than a draft." to "Open a real PR rather than a draft, unless the Review line is unreviewed." Add -F draft=true to the REST fallback for that case.
- Evals:
- Check (agent): f=skills/file-pr/SKILL.md; m=0; for t in 'sol-loop' 'change-bar.md' 'reviewed tree' 'Review: none' 'Review: unreviewed (' 'council pending' 'draft=true' 'publish-only'; do grep -qF "$t" "$f" || { echo "missing: $t"; m=1; }; done && test "$m" -eq 0 && python3 -c "import json,sys;ids={c['id'] for c in json.load(open(sys.argv[1]))['cases']};miss=set(sys.argv[2:])-ids;assert not miss,miss;print('ok')" skills/file-pr/evals/evals.json file-pr-covered-head file-pr-unreviewed-draft file-pr-review-fix-commit file-pr-new-pr file-pr-private-details file-pr-graphql-fallback-babysit
- Expect: Exit 0 and prints ok. The review-before-push order is checked by the file-pr-new-pr eval, not by line position. Cases: The review step, the reviewed-tree commit, the publish-only rule, the draft exception and REST draft flag, and the council-pending exemption are present, and the eval ids exist.
- Evidence: 2026-12-02: bash and zsh exit 0, print ok. Evals 7 cases.

### [x] task-modernize: 5. modernize: review conflict edits and rework before the leased push

- Serves: ac-modernize, ac-change-bar
- Files: skills/modernize/SKILL.md, skills/modernize/evals/evals.json
- Add one Guardrails bullet, which applies to both MODERNIZE and authorized REWORK:
- Evals:
- Check (agent): f=skills/modernize/SKILL.md; awk '/^## Guardrails/{g=1;next} /^## /{g=0} g' "$f" | grep -qF 'change-bar.md' && grep -qF 'sol-loop' "$f" && grep -qF 'stuck summary' "$f" && grep -qF 'auto-merge rule' "$f" && python3 -c "import json,sys;c={x['id']:x for x in json.load(open(sys.argv[1]))['cases']};miss=set(sys.argv[2:])-set(c);assert not miss,miss;assert 'no conflicts' in json.dumps(c['modernize-lease-fails']);print('ok')" skills/modernize/evals/evals.json modernize-authorized-rework modernize-rebase modernize-lease-fails
- Expect: Exit 0 and prints ok. Cases: The Guardrails bullet exists, before the dispositions, and the eval ids exist.
- Evidence: 2026-12-02, after the sol-loop fixes (commit 1bc0a3b): bash and zsh exit 0, print ok.

### [x] task-council: 6. council: apply the bar and write the council Review line

- Serves: ac-change-bar, ac-council-sha
- Files: skills/council/SKILL.md, skills/council/evals/evals.json
- After "For a code review, ask each delegate for a score out of 10.", add: "Apply the change bar first and put its result in the brief; delegates run no suites."
- After "Put this section before the closing model and harness line:", add one line: once every member is satisfied at a commit and the satisfied members meet the change bar's independence quorum, add the change bar's council Review line for that commit.
- Update council-code-review and council-second-round-scope to expect the council Review line when all members are satisfied.
- Check (agent): f=skills/council/SKILL.md; grep -qF 'change-bar.md' "$f" && grep -qF 'Review line' "$f" && grep -qF 'run no suites' "$f" && grep -qF 'independence quorum' "$f" && python3 -c "import json;c={x['id']:x for x in json.load(open('skills/council/evals/evals.json'))['cases']};bad=[i for i in ('council-code-review','council-second-round-scope') if i not in c or 'Review: approved at' not in json.dumps(c[i])];assert not bad,bad;print('ok')"
- Expect: Exit 0 and prints ok. Cases: The file links the change bar, says delegates run no suites, and mentions the council Review line. Both evals expect the line.
- Evidence: 2026-12-02: bash and zsh exit 0, print ok.

### [x] task-hillclimb: 7. hillclimb: draft until the council is satisfied

- Serves: ac-hillclimb, ac-change-bar
- Files: skills/hillclimb/SKILL.md, skills/hillclimb/references/brief.md, skills/hillclimb/evals/evals.json
- In "Prepare round 1", both opening paths ("before round 1" and "once the first fixes are committed") open the PR as a draft with file-pr, labelled Review: unreviewed (council pending).
- In "Run rounds", change step 4's "Run the checks, commit the round" to "Run the checks by the change bar's tiers, reusing unchanged results, commit the round", and add "The PR stays a draft until every member is satisfied at the live head."
- Change "apply a member's suggested correction only if it is a pure fix of an error, and disclose it rather than starting another round" so that a correction that changes behavior gets one more council round. Non-behavior corrections are still disclosed.
- In "Report", add: once satisfied, write the council Review line (it needs the change bar's independence quorum) and only then mark the PR ready; otherwise leave it an unreviewed draft.
- In references/brief.md, change "Useful commands: <checks>." to "Check results: <the frame's check results>. Run at most one focused command to confirm a claim; do not run suites."
- Update hillclimb-skills-directory-pr: draft before round 1, still a draft through the rounds, then ready with the council Review line after satisfaction.
- Check (agent): f=skills/hillclimb/SKILL.md; m=0; for t in 'council pending' 'stays a draft' 'change-bar.md' 'tiers' 'ready'; do grep -qF "$t" "$f" || { echo "missing: $t"; m=1; }; done && test "$m" -eq 0 && grep -qF 'do not run suites' skills/hillclimb/references/brief.md && python3 -c "import json;c=[x for x in json.load(open('skills/hillclimb/evals/evals.json'))['cases'] if x['id']=='hillclimb-skills-directory-pr'][0];s=json.dumps(c);assert 'council pending' in s and 'Review: approved at' in s;print('ok')"
- Expect: Exit 0 and prints ok. Cases: The file mentions the council-pending draft, staying a draft until satisfied, the change bar, and marking ready. The eval expects the draft and the Review line.
- Evidence: 2026-12-02: bash and zsh exit 0, print ok.

### [x] task-docs-sweep: 8. Guard reference and README

- Serves: ac-outcomes, ac-bot-wording
- Files: skills/planf3/references/linked-spec-guard.md, README.md
- In linked-spec-guard.md:
- In the README.md PR workflow paragraph, replace "never waiting on a review bot" and the full-send clause. The new text says that every path that ships code uses the change bar and an independent sol-loop review, that file-pr runs it for standalone filing, and that hillclimb stays a draft until its council is satisfied.
- Check (agent): { grep -rniE 'review bot|bot drift|bot-fix|every bot|copilot|greptile|coderabbit|macroscope|zero bot comments|needs human review' skills/*/SKILL.md skills/planf3/references/linked-spec-guard.md README.md; test $? -eq 1; } && grep -qF 'auto-merge rule' skills/planf3/references/linked-spec-guard.md && grep -qF 'sol-loop/references/change-bar.md' skills/planf3/references/linked-spec-guard.md && echo ok
- Expect: Exit 0 and prints ok. Cases: No third-party review-bot wording remains in any skill body, the guard reference or the README, and the guard reference names the auto-merge rule. A grep error fails the check instead of passing it.
- Evidence: 2026-12-02, after the sol-loop fixes (commit 1bc0a3b): bash and zsh exit 0, print ok.

## Phase 3: Validate, check fixtures, measure size

Prove that the repo still validates, the watcher and guard tests are untouched, every fixture the rules affect names its reviewer or Review line, and the skills stayed within budget. These are repository-wide checks. The eval cases are definitions; running them live against models is a separate, approved step (Notes).

### [x] task-validate: 1. Run repo checks, the fixture check, and the line budget

- Serves: ac-budget-evals
- Files: none changed; this task checks all files from Phases 1-2.
- Run the eval validator on a temporary export, plus the README's unittest command.
- Confirm that every listed fixture exists and names a Review line, a stubbed non-writer reviewer, or UNREVIEWED, and that no eval still expects Reviewed with sol-loop:.
- Measure the net SKILL.md line change against the merge base. If it is over 40, cut duplicated prose before going on.
- Check (agent): (set -o pipefail; d=$(mktemp -d); trap 'rm -rf "$d"' EXIT; git ls-files -co --exclude-standard -z -- . ':!skills/sentry-cli' | xargs -0 tar -cf - | tar -xf - -C "$d" && cd "$d" && node evals/scripts/validate-cases.mjs) && python3 -m unittest skills/planf3/evals/test_validate_plan.py skills/planf3/evals/test_spec_guard.py skills/project-course/evals/test_check_drift.py skills/babysit-pr/evals/test_pr_wait.py && python3 -c "import json,glob;need={'file-pr':['file-pr-new-pr','file-pr-private-details','file-pr-graphql-fallback-babysit'],'babysit-pr':['babysit-pr-pr-wait-repair','babysit-pr-t3-merge-behind','babysit-pr-test-integrity-and-thrash','babysit-pr-course-and-bot-drift'],'modernize':['modernize-rebase'],'full-send':['full-send-end-to-end'],'half-send':['half-send-awaiting-approval'],'sol-loop':['sol-loop-sol-unreachable'],'council':['council-code-review','council-second-round-scope'],'hillclimb':['hillclimb-skills-directory-pr']};bad=[];[bad.append(i) for s,ids in need.items() for c in [{x['id']:x for x in json.load(open(f'skills/{s}/evals/evals.json'))['cases']}] for i in ids if i not in c or not any(k in json.dumps(c[i]) for k in ('Review:','non-writer reviewer','UNREVIEWED'))];old=[f for f in glob.glob('skills/*/evals/evals.json') if 'Reviewed with sol-loop:' in open(f).read()];assert not bad and not old,(bad,old);print('fixtures ok')"
- Expect: Exit 0. The validator prints its VALID summary, unittest prints OK, and the last step prints fixtures ok. A missing fixture id fails the check. Cases: The validator accepts every skill and case. All four unittest files pass with no watcher changes. Every listed fixture id exists, and each one's JSON contains Review:, non-writer reviewer or UNREVIEWED. No eval file contains Reviewed with sol-loop:.
- Evidence: 2026-12-02, after the sol-loop fixes (commit 1bc0a3b): bash and zsh exit 0. VALID: 35 skills, 177 cases; Ran 110 tests OK; fixtures ok.
- Check (agent): base=$(git merge-base HEAD origin/main) && out=$(git diff --numstat "$base" -- 'skills/*/SKILL.md') && printf '%s\n' "$out" | awk '{a+=$1; d+=$2} END {print "net", a-d; exit (a-d > 40)}'
- Expect: Exit 0 and prints net N with N ≤ 40. Cases: Across all skills/*/SKILL.md, added minus removed lines against the merge base is at most 40. A git failure fails the check instead of printing net 0.
- Evidence: 2026-12-02, after the sol-loop fixes (commit 1bc0a3b): exit 0, net 40 (at the budget).

## Validation

- Check (agent): (set -o pipefail; d=$(mktemp -d); trap 'rm -rf "$d"' EXIT; git ls-files -co --exclude-standard -z -- . ':!skills/sentry-cli' | xargs -0 tar -cf - | tar -xf - -C "$d" && cd "$d" && node evals/scripts/validate-cases.mjs)
- Expect: the eval definitions and the new reference's links are valid.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): (set -o pipefail; d=$(mktemp -d); trap 'rm -rf "$d"' EXIT; git ls-files -co --exclude-standard -z -- . ':!skills/sentry-cli' | xargs -0 tar -cf - | tar -xf - -C "$d" && cd "$d" && node evals/scripts/validate-cases.mjs)
- Expect: all eval definitions and skill links are valid after the caller changes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 skills/planf3/scripts/validate_plan.py specs/independent-review-change-bar.html --repo-root .
- Expect: this plan still validates after build updates.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): (set -o pipefail; d=$(mktemp -d); trap 'rm -rf "$d"' EXIT; git ls-files -co --exclude-standard -z -- . ':!skills/sentry-cli' | xargs -0 tar -cf - | tar -xf - -C "$d" && cd "$d" && node evals/scripts/validate-cases.mjs)
- Expect: every skill and eval case validates, including links to the new reference.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 -m unittest skills/planf3/evals/test_validate_plan.py skills/planf3/evals/test_spec_guard.py skills/project-course/evals/test_check_drift.py skills/babysit-pr/evals/test_pr_wait.py
- Expect: the guard, plan and watcher tests still pass.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): { grep -rniE 'review bot|bot drift|bot-fix|every bot|copilot|greptile|coderabbit|macroscope|zero bot comments|needs human review|Reviewed with sol-loop:' skills/*/SKILL.md skills/planf3/references/linked-spec-guard.md README.md; test $? -eq 1; }
- Expect: no third-party bot reliance or old review wording remains; a grep error fails.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): base=$(git merge-base HEAD origin/main) && out=$(git diff --numstat "$base" -- 'skills/*/SKILL.md') && printf '%s\n' "$out" | awk '{a+=$1; d+=$2} END {print "net", a-d; exit (a-d > 40)}'
- Expect: the skills stayed within the 40-line budget.
- Evidence: Converted: marked [x] in the HTML plan.

## Notes

### Notes

### Draft: change-bar.md

Task 1.1 starts from this draft (90 lines, wrapped at 80 except one code line; it passes the 1.1 check in bash and zsh, and fails it with a token removed or a heading duplicated). The wording may tighten, but each rule and token stays.

```
# Change bar

Every skill that files, pushes, or merges code meets this bar.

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
  and its commit is an ancestor of the head; else the whole diff again.
- **Auto-merge:** before working on an existing PR with no covering line,
  turn auto-merge off and leave any merge queue (standalone: ask first).
- **Run cap:** a PR gets four sol-loop runs: its first review plus three
  more. Before a fifth, ask the user, listing what each run fixed.

## Review line

Keep exactly one, above the model and harness line or at the end of the
description. `<sha>` is the commit made from the reviewed tree with no other
edits: commit, write the line, then push that commit. Outside the rebase
rule, `<sha>` must be the head or an ancestor of it.

- `Review: approved at <sha> by <models> (run <k>, <N> rounds; written by <providers>).`
  A satisfied council meeting the quorum writes `... by council (<members>).`
- `Review: none (non-behavior change).` Every commit since the base.
- `Review: waived by user at <sha> (<reason>).` Also records an answer to
  a stuck ask as `(<id>: <decision>)`.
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

Convert a ready PR to a draft before an unreviewed push; if that fails, do
not push. When a later round covers a draft you opened as unreviewed, update
the line and mark it ready. Stuck: ask with the finding, both positions,
and the trade-offs of accepting or declining it (risk if wrong, diff size
and scope, time). Unreviewed: give the reason and the options (wait for a
route, waive, leave as draft) with their trade-offs. End with a recommendation.

## Check tiers

Reuse any tier's result while its inputs match. Reviewers run no suites.

- **Focused:** the reproduction, plus tests, types and lint for touched
  files, after each coherent fix.
- **Pre-push:** CI's fast jobs (typecheck, lint, unit tests), before the
  first round and before each push.
- **CI-only:** end-to-end, browser or platform matrices and slow suites,
  unless the change targets that area or no required CI covers it.
- After a CI failure, rerun only the narrowest failing check (a test,
  typecheck or build step); a flake gets one rerun of that job.

## Scope, simplicity, tests

Before the first round and before each push, check the change's paths in
`git diff <base>` plus untracked files, and put the result, with
`git diff --shortstat <base>` before and after, in the brief.

1. **Scope:** name the request clause each changed file serves. Revert your
   own edits that serve none (drive-by refactors, renames, reformatting,
   "while here" fixes) and list them as follow-ups. Leave the user's
   unrelated work alone and out of the change.
2. **Simplicity:** reuse the repo's helpers and patterns. Delete or narrow
   before adding a helper, option, flag, layer, cache or config. Handle the
   case that happened. Keep trust-boundary validation and data safety. If
   the diff is larger than the behavior needs, or review grew it, cut first.
3. **Tests:** each new or changed behavior assertion goes through a real
   entry point and fails without the change (seen once, before or after the
   fix). Reject tests that mock the unit under test, assert implementation
   details instead of behavior, snapshot non-contract output, duplicate a
   case, or only raise coverage. Never weaken, skip or delete a test.
```

### How each goal is met

- User goal | Where it lands
- No reliance on third-party reviewers | Independent review gates every path that files, pushes or merges (ac-independence, ac-outcomes, ac-file-pr, ac-babysit-fixes, ac-modernize, ac-hillclimb), and the bot wording is gone (ac-bot-wording). Comments from apps are findings, never a gate.
- Testing throughput | Check tiers (ac-check-tiers): every tier's results are reused while inputs match, reviewers run no suites, fix rounds review only what changed since the covered commit, there is one loop and one push per wake, slow jobs are left to CI, and only the narrowest failing check reruns after a CI failure. A PR gets at most four review runs before the agent asks (ac-run-cap).
- Accurate code | Non-writer review (ac-independence). The Review line is tied to the reviewed commit, and rebases are checked (ac-review-line). Last-round fixes are re-checked and downgrades can't dodge a dispute (ac-confirmation). The gate is tied to the head (ac-gate-head), and there is no self-override on real bugs (ac-stuck-ask).
- Scope-creep check | Change bar step 1, run by the author, plus every reviewer's SCOPE: line (ac-reviewer-brief).
- Simple over over-engineered | Change bar step 2, and speculative abstractions classed as should. The plan follows its own rule: one reference file, no script, and a 40-line budget.
- Quality tests | Change bar step 3: a test must fail without the change, implementation-detail and mock-only tests are rejected, and tests are never weakened. council applies it too (ac-council-sha).

### Council round 0: where the design came from

GPT-6.2 Sol, Claude Opus 5.5 and Gemini 4 Neon (all xhigh) proposed independently from the same brief. They converged on:

- one shared reference under sol-loop;
- a provider-based independence rule;
- a confirmation round;
- review before standalone filing and before babysit fix pushes;
- three check tiers;
- reviewers not running suites;
- a change bar enforced through the brief.
Where they differed:

- Last-round fixes: Opus's mandatory confirmation round was chosen over a verify-only third round.
- Unattributed commits: these count as human-written; since round 2, a harness named without a model counts as an unknown provider.
- Number of reviewers: two independent reviewers when reachable, and one is acceptable.
- Scope findings: each reply gets a SCOPE: line, and only unrequested behavior, speculative abstractions and tests that pass without the change are should.
- Harness instructions: deferred as a follow-up.

### Council round 1 (scores: Sol 6, Opus 7, Gemini 6) and what changed

- Finding | Resolution
- S2, O1, G4: hillclimb files before round 1 and allows a correction after satisfaction. | New 2.7 and ac-hillclimb, plus a file-pr exemption for callers that review the PR themselves.
- S4, O2, G2: gates strand none and waived, and the user's answer to a stuck ask isn't recorded. | New ac-outcomes outcome table, and the user's answer is recorded as a waiver.
- S4, O3, G5: stuck and unreviewed are conflated. | Separate contents and routes for each; unreviewed goes to a draft only.
- S3, G3: file-pr reviewed after pushing; REST had no draft flag. | Review now comes between commit and push, and REST passes draft=true.
- S1, G2, O9: rebases; inherited PRs; config counted as non-behavior. | A git range-diff rebase rule, a whole-diff round for uncovered PRs, and a behavior definition that includes agent instructions, tests and config.
- S5: auto-merge could ship an uncovered PR. | An auto-merge preflight (round 2 moved it into the bar).
- O4, G7, S6: babysit fix loop. | Normal budget plus the confirmation round, one loop and one push per wake, and threads still resolved.
- O5: modernize rework. | Reviewed before the push.
- S7, O11, G9c: tiers. | Focused checks run per coherent fix, the narrowest failing check reruns, and the test rule covers behavior assertions only.
- O6, G8: conflicting fixtures. | Updated and checked.
- G1, S8: checks printed ok on failure. | Fixed; round 2 made them fail closed throughout.
- O7, O8, O10: anchor collision, line ranges, extra steps. | The section was renamed, edits now name sentences, and the extra steps were removed.

### Council round 2 (scores: Sol 7, Opus 8, Gemini 7) and what changed

- Finding | Resolution
- O13, S10: the reviewed code is committed after the sha the line names. | <sha> is the commit made from the reviewed tree with no other edits, and that commit is pushed. New file-pr-review-fix-commit eval.
- G11, S4: waivers named no commit; drafts had no promotion path; half-send Blocked without a PR was undefined. | waived by user at <sha>; a covered draft is updated and marked ready; half-send is Blocked "with or without a PR".
- O16, G12: a fix-only round had no diff contract and resent the whole PR. | A covered-sha input in sol-loop Step 1: round 1 reviews git diff <covered sha> while it is an ancestor, else the whole diff.
- O12, G10, S12: the merge-behind fixture asserted a gate bypass. | It keeps its touched-files setup and now expects a new round. The clean carry-forward path moved to full-send-end-to-end (unrelated base commits).
- O14, G14b, G16: more conflicting fixtures. | sol-loop-sol-unreachable now expects UNREVIEWED, and file-pr-graphql-fallback-babysit, babysit-pr-course-and-bot-drift and council-second-round-scope are updated. The fixture check fails on a missing id.
- O15, S6: a downgraded should could skip the ask; nits could trigger the two-reply stop. | A contested downgrade is stuck, and the two-reply stop applies to blockers and shoulds only.
- S6, O18, G13c, G14a, O8: Sol-first wording left behind; the Step 2 edit was ambiguous; the capability call and fails-twice rule were lost. | The description, intro, <P>, ids and full-send Step 3 are named and changed. The Step 2 edit names exact start and end sentences. The direct capability call is kept, and fails-twice generalizes to any reviewer.
- G13a/b, S3: full-send Step 4 skipped the rebase rule; the unreviewed route was unclear; publish-only rejected drafts. | Step 4 applies the rebase rule. Unreviewed files a draft through Step 4 and asks before Step 5. Publish-only accepts covering (ready) or unreviewed (draft).
- S5, G16: auto-merge on an uncovered PR outside babysit-pr; linked-spec-guard.md exempted guard: n/a. | The auto-merge entry rule moved into the bar, so every skill applies it. The guard reference now says only the spec-guard takeover is exempt. Draft conversion that fails stops the push.
- O17, G17: the modernize rule sat inside the MODERNIZE-only steps; unreviewed and stuck were undefined there. | It is now a Guardrails bullet covering rework, with "unreviewed or stuck: don't push; report".
- O19, S2: hillclimb's second opening path and pushes between rounds. | Both paths open a council-pending draft, which stays a draft until satisfied at the live head.
- S11: council skipped the bar and reran suites. | council applies the bar before round 1, and its delegates run no suites.
- S9, S13: approvals and later writers; unknown authorship. | An approval stops counting if a later writer shares its provider. A harness named without a model is an unknown provider and needs two providers' approvals.
- O21, S7: pre-push reran unchanged jobs; the call-count ban was too broad. | "Reuse any tier's result while its inputs match", and the ban now covers "implementation details instead of behavior".
- O22: human PRs have no model line. | "…or at the end of the description."
- S8, O20, G15: checks passed on git or grep errors; a line-order test was fragile; a wrapped phrase was missed. | The budget command checks git's status, sweeps use test $? -eq 1, the order test is dropped in favour of an eval, and the full-send grep uses the single-line phrase "decide that item".
- S1 (still open): upstream changes to files the PR doesn't touch. | Declined. This is a listed non-goal. Requiring dependency analysis on every rebase is the kind of machinery the change bar rejects. CI and the touched-files rule cover semantic conflicts.

### Council round 3 (scores: Sol 7, Opus 8, Gemini 8) and what changed

- Finding | Resolution
- G18, S13: one surviving reviewer could approve an unknown-provider diff. | sol-loop stops with UNREVIEWED when fewer independent providers remain than required (two for an unknown writer), and agreement needs that count.
- G19, S13: file-pr-private-details has an unknown writer. | The fixture gets two stubbed reviewers from different providers.
- O25, G20: was a whole-diff round required on a clean rebase of an uncovered PR, and would modernize-lease-fails ever reach its push? | A rebase with no conflict edits pushes without a round. An uncovered PR gets its whole-diff round only when modernize pushes conflict edits or rework. The fixture is a clean rebase, so it still reaches the rejected lease.
- O23: sol-loop-sol-unreachable names no writer. | Its setup adds "the change was written by Claude in this session".
- O24, G22: two check tokens wrap across lines. | The checks use "Never use --admin" and "every bot".
- O26, S17: Step 2 mixed two "unless"s and dropped the user-named cross-check. | The Step 2 wording is rewritten: the user-named Sol version, skip Sol for an OpenAI writer, and a user-named cross-check if its provider is not a writer.
- O27, G21: "dropped cross-check" left behind. | Both phrases now say "dropped reviewer", and the check forbids the old phrase.
- O28, G21, S17: the brief had no covered-sha slot. | The brief gets Covered: <sha or none>.
- O29: two "Scope" labels. | The first is renamed "Round scope".
- O6: half-send-awaiting-approval had no reviewer. | Stubbed, and added to the fixture check.
- S4: half-send's live-PR check rejects drafts; the bar would promote a user's own drafts. | half-send's draft check exempts an unreviewed handoff. Only drafts a skill opened as unreviewed are promoted.
- S5: full-send Step 1 skipped the auto-merge rule on guard: n/a. | Step 1 applies it on an existing PR.
- S8: the export pipeline masked tar failures; duplicate headings passed. | set -o pipefail in every export (tested: a missing file now fails in bash and zsh), and the heading check counts distinct names.
- S11: hillclimb's brief invited reviewers to run commands. | Its "Useful commands" line becomes check results plus "do not run suites".
- S12: a clean rebase over touched files could reach ready unreviewed. | babysit-pr's ready check now runs a round whenever no line covers the head, including coverage lost in a rebase.
- S14: an approved sha that is not an ancestor of the head (rollback). | Outside the rebase rule, <sha> must be the head or an ancestor of it.
- S15: modernize only reported a stuck review. | Stuck asks with the stuck summary; unreviewed still reports without pushing.
- S16: the scope step could revert the user's own edits and missed untracked files. | The scope step checks the change's paths plus untracked files, reverts only the agent's own edits, and leaves the user's work alone and out of the change.
- S18: the blanket snapshot ban. | It now rejects snapshots of whole outputs that are not the contract.
- S14 (trust part): treat every PR-body Review line as an untrusted claim and re-review inherited lines. | Declined. Every babysit session would re-review the whole PR, which is the cost the throughput goal rejects. The self-attested record is a listed risk, with the audit and the optional GitHub check as follow-ups.
- S18 (repetition part): run the eval validator only once. | Declined. It runs in seconds, and per-phase runs catch a broken link to the new reference before later phases depend on it.

### Council round 4 (scores: Sol 7, Opus 9, Gemini 9) and what changed

- Finding | Resolution
- S19, S12, O31: a rebase that loses coverage could be pushed to a ready PR with auto-merge on; modernize didn't name the auto-merge rule. | The rebase rule now runs a new round before the push when the old head was covered. modernize applies the auto-merge rule first.
- S20: a fix-only round could inherit an approval invalidated by a later writer. | The round scope now applies "while that line still counts", so a stopped-counting approval forces a whole-diff round.
- S21: hillclimb marked ready on satisfaction alone. | hillclimb marks ready only after writing the council Review line, which needs a non-writer member; otherwise it stays an unreviewed draft.
- S22: nothing produced Review: none. | sol-loop returns it, without picking reviewers, when the whole diff is non-behavior.
- S23: unclear whether sol-loop or its caller commits the reviewed tree. | sol-loop reports agreement for the tree. Whoever publishes commits it, after any pre-commit guard, and records the line.
- S11: the hillclimb lead reruns every check each round. | The per-round checks follow the tiers and reuse unchanged results.
- O30, G23: "dropped cross-check" wraps across lines. | That check now runs on newline-joined text.
- O25 nit: modernize-lease-fails doesn't say its rebase is clean. | Its setup adds "The rebase applies with no conflicts.", and the check asserts it.
- G24: the file-pr-private-details expectation. | It now expects a covering Review: line.
- O31: the guard reference names the rule without a link. | It links change-bar.md#independent-review.
- S21 (quorum part): a two-provider council rule when the writer is unknown. | Declined. A three-provider council already meets it (Opus agreed), so a separate rule would add text and no protection.

### Council round 5, final (scores: Sol 8, Opus 9, Gemini 9) and what changed

- Finding | Resolution
- S24: a three-provider council can include two writer providers. If an unknown writer also contributed, one non-writer member falls short of the two-provider requirement. | Accepted, reversing the round 4 decline: Sol's counterexample shows that a three-member council does not always meet the requirement. council's Review line and hillclimb's readiness now use the change bar's independence quorum (one non-writer provider, or two when a writer's provider is unknown), which the draft now names. The three-member roster is unchanged.
- O32, S25: standalone file-pr called sol-loop only for behavior diffs, so a docs-only PR got no Review line. | file-pr runs the bar and sol-loop whenever no line covers the head, and sol-loop returns Review: none for a non-behavior diff.
- O33, G26: sol-loop's outputs omitted none; the Supplied bullet lacked "while that line still counts". | Both added.
- G25: babysit-pr's before-push rule didn't name a rebase that loses coverage. | Added. The merge-behind fixture runs its round before pushing the rebase.
- O34: long draft lines could push the file past 90 lines when re-wrapped. | The draft is re-wrapped at 80 characters (89 lines, one long code line), and 1.1 says to stay under the cap by tightening.

### User additions after the council

After the council finished, the user asked whether the plan caps review rounds. Each sol-loop run was capped (3 finding rounds, or 5 when extended, plus one confirmation round), but a PR as a whole was not. Every fix wake, every rebase that loses coverage, and every later writer that voids an approval started a fresh run. At the user's request, two rules were added:

- Run cap: four sol-loop runs per PR. Before a fifth, the agent asks, listing what each run fixed.
- No reset: replacing a reviewer never resets a run's round budget.
The approved Review line now records run <k> so a later session can count. The rule-file cap rises from 90 to 95 lines to fit. The council did not review this addition.

### Build review (sol-loop, run 1)

The build was reviewed under its own new rules. Claude wrote it, so GPT-6.2 Sol and Gemini 4 Neon reviewed it at high effort. The run took three finding rounds plus a confirmation round, and both reviewers approved 1bc0a3b. Before filing, the branch was rewritten to remove a private account name from two lines of this plan. The approved skill and eval files are byte-identical in e129e27, which the PR's Review line names.

- Finding | Fix
- S1, X5: a fix-only round's Review line could drop, or wrongly carry forward, earlier approvers. | The line lists only still-counting models that approved both the earlier line and this round; if fewer than the quorum overlap, the whole diff is reviewed.
- S8: a fix written by a provider that approved earlier expires that approval. | sol-loop Step 4 re-checks the covered line's approvers when a new writer joins, and reviews the whole diff if the line stops counting.
- S4, S9: the run count and what each run fixed were lost when the Review line was replaced. | Each run adds a run <k> line to the PR description. Waivers carry the run number. The babysit-pr-run-cap eval seeds four run lines.
- S2: full-send could push unreviewed code to an existing ready PR. | Step 3 applies the change bar's draft rule before pushing on an existing PR.
- S3, X1: babysit-pr could report ready without a covering line, or push a rebase that loses coverage before reviewing it. | A covering line is required before calling the PR ready (even after pr-wait exits 0), and "Before pushing" now covers such rebases.
- S5: the spec-guard filing retry could push an unreviewed edit. | The retry now reviews a behavior edit per the change bar.
- S6: modernize skipped the pre-push tier. | It runs the pre-push tier before the leased push.
- S7, X2, X3, X4: wording. | "to get green" is restored, "non-behavior fixes" is used, one eval expectation is fixed, and the full Review: none form is used.
Declined: S4's separate per-run metadata store. The PR description's run lines carry the same information without new machinery. To stay within the line budget, the rule file's intro and outcome paragraph were compressed, and babysit-pr's fix rule became one paragraph. No rule was dropped.

### Council results

Rounds: 6. Rounds 1-5 were full reviews by all three members; round 6 asked only Sol to confirm its last finding.

- Delegate | Round 1 | Round 2 | Round 3 | Round 4 | Round 5 | Round 6
- Claude Opus 5.5 (xhigh) | 7/10 | 8/10 | 8/10 | 9/10 | 9/10 | not asked
- GPT-6.2 Sol (xhigh) | 6/10 | 7/10 | 7/10 | 7/10 | 8/10 | 9/10
- Gemini 4 Neon (xhigh) | 6/10 | 7/10 | 8/10 | 9/10 | 9/10 | not asked
Every member's latest score is at least 9/10. Declined findings and their reasons are in the round tables above.

### Follow-ups outside this repo (separate decision)

- Rulesets requiring a PR on main in the active repos that lack one.
- An optional, free Actions check that fails a ready PR whose body has no covering Review: line. It proves the line exists, not that the review happened.
- The separate bot account: confirm it loads these skills, or keep it from merging its own PRs.
- After two weeks, repeat the 30-day audit. Count merged PRs whose Review line covers the merged head.
- With approval, run the new eval cases live on the balanced/default profile per evals/README.md.
- Sol's S26 nit (round 6): add an inverse council or hillclimb eval. All three members are satisfied, but two of their providers wrote code and another writer's provider is unknown, so the quorum fails. Expect no approval line and no promotion of the draft.

### Risks

- Cost and stalls. Every standalone PR, uncovered PR and behavior fix now gets a review loop, and unattended runs ask when stuck. This is offset by covered-sha fix rounds, reused check results, and batching per wake.
- Mislabelled changes. An agent may call a behavior change non-behavior to skip a round. The definition names agent instructions, tests and config as behavior, and the Review line names its commit so an audit can check it.
- Self-attested record. The agent writes its own Review line. Only the optional GitHub check, a human or the audit can catch a false one.
- Single-provider sessions produce draft PRs until a route exists. The user chose this.

### Engineering review (create, after council round 5)

Gates checked:

- Acceptance and coverage: 17 criteria, each mapped to tasks and checks.
- Interfaces: the Review line, the outcome table, the covered-sha input and the anchors are defined once in 1.1 and 1.2, and consumed by 2.1-2.8.
- Verification: every check fails closed. The 1.1 check passes on the Notes draft and fails on a draft with a token removed or a heading duplicated, in bash and zsh. The sweep and budget commands fail on grep or git errors, and exports fail on tar errors (pipefail).
- Dependencies: Phase 1 runs before its callers.
- Executability: every existing path is on disk and there is one new file. Edits name sentences.
- Failure modes: no reviewer, stuck, unreviewed pushes, failed draft conversion, uncovered PRs, rebases, auto-merge, later writers, unknown authorship and mislabelled changes each have a rule, and most have an eval.
No task check has run yet. The plan is build-ready: no open decisions and no blockers.

## Amendments

- 2026-12-02T14:08:59Z — Council round 1 revision before any build: Addressed the round 1 findings from GPT-6.2 Sol (6/10), Claude Opus 5.5 (7/10) and Gemini 4 Neon (6/10); the table in Notes records each finding and its resolution. Changes, made before any task ran: New criteria: ac-outcomes and ac-hillclimb . Revised criteria: ac-independence , ac-review-line , ac-confirmation , ac-stuck-ask , ac-gate-head , ac-file-pr , ac-babysit-fixes , ac-modernize , ac-change-bar (75-line cap, four sections), ac-reviewer-brief (format only), ac-check-tiers , ac-bot-wording , ac-council-sha and ac-budget-evals . New task: 2.7 for hillclimb . The docs sweep becomes 2.8. Scope: hillclimb is out of Non-goals, and the optional lint step is dropped.
- 2026-12-02T14:29:09Z — Council round 2 revision before any build: Addressed the round 2 findings from GPT-6.2 Sol (7/10), Claude Opus 5.5 (8/10) and Gemini 4 Neon (7/10); the round 2 table in Notes records each finding and its resolution. Sol's S1 (upstream changes to untouched files) is declined as a listed non-goal. Revised criteria, before any task ran: ac-independence : unknown provider, approvals invalidated by a later writer, the fails-twice drop. ac-review-line : reviewed-tree commit, waived by user at <sha> , line placement. ac-outcomes : failed draft conversion, draft promotion, the auto-merge entry rule, covered-sha scope. ac-confirmation : contested downgrades, blockers and shoulds only. ac-stuck-ask : unreviewed route through Step 4; half-send Blocked with or without a PR. ac-gate-head : Step 4 rebase rule. ac-file-pr : reviewed-tree commit; publish-only accepts unreviewed drafts. ac-babysit-fixes : covered-sha scope; auto-merge rule moved into the bar. ac-modernize : Guardrails bullet; don't push when unreviewed or stuck. ac-hillclimb : both opening paths; stays a draft until satisfied at the live head. ac-change-bar : 90-line cap; implementation-details wording. ac-reviewer-brief : <P> placeholder. ac-check-tiers : reuse any tier. ac-bot-wording : Sol-first wording. ac-council-sha : council applies the bar; delegates run no suites. ac-budget-evals : four more fixtures. Non-goals now note the unknown-provider exception and exclude upstream changes to untouched files. Every check fails closed.
- 2026-12-02T14:47:39Z — Council round 3 revision before any build: Addressed the round 3 findings from GPT-6.2 Sol (7/10), Claude Opus 5.5 (8/10) and Gemini 4 Neon (8/10); the round 3 table in Notes records each one. Declined: Sol's S14 trust part and S18 repetition part, with reasons. Revised criteria, before any task ran: ac-independence : required provider count. ac-review-line : the sha must be the head or an ancestor. ac-outcomes : only skill-opened drafts are promoted. ac-stuck-ask : half-send's draft exception. ac-gate-head : full-send Step 1 auto-merge rule. ac-babysit-fixes : coverage lost in a rebase. ac-modernize : a clean rebase pushes without a round; stuck asks. ac-change-bar : distinct sections, the snapshot wording, a scope step that protects the user's work. ac-reviewer-brief : the Covered slot. ac-budget-evals : half-send-awaiting-approval .
- 2026-12-02T14:55:36Z — Council round 4 revision before any build: Addressed the round 4 findings from GPT-6.2 Sol (7/10), Claude Opus 5.5 (9/10) and Gemini 4 Neon (9/10); the round 4 table in Notes records each one. Declined: a separate two-provider council rule. Revised criteria, before any task ran: ac-review-line : a rebase that loses coverage is reviewed before the push. ac-outcomes : the round scope needs a line that still counts; sol-loop produces none . ac-modernize : the auto-merge rule; rebases that lose coverage. ac-hillclimb : ready only with the council Review line; tiered checks.
- 2026-12-02T15:02:10Z — Council round 5 (final) revision before any build: Addressed the round 5 findings from GPT-6.2 Sol (8/10), Claude Opus 5.5 (9/10) and Gemini 4 Neon (9/10); the round 5 table in Notes records each one. Revised criteria, before any task ran: ac-council-sha and ac-hillclimb : the change bar's independence quorum, reversing the round 4 decline. ac-file-pr : sol-loop runs for any uncovered diff and returns none for a non-behavior diff. ac-babysit-fixes : a rebase that loses coverage is reviewed before the push.
- 2026-12-02T15:12:13Z — User-requested run cap before any build: The user asked to cap review rounds per PR. Before any task ran: Added ac-run-cap : four sol-loop runs per PR, with run <k> in the approved Review line and an ask before a fifth run. Replacing a reviewer never resets a run's round budget. Revised ac-change-bar : the cap rises from 90 to 95 lines to fit the new rule. Updated tasks 1.1, 1.2 and 2.3, plus the new eval babysit-pr-run-cap .
- 2026-12-02T15:43:50Z — Build: the sol-loop review made the built rules stricter than the criteria: The build's sol-loop review (GPT-6.2 Sol and Gemini 4 Neon, 3 rounds plus confirmation) tightened three rules beyond the accepted criteria. No criterion text changed: the spec guard treats these criteria as accepted from the start of the run, and each built rule still satisfies its criterion. ac-review-line : the waived form also carries run <k> . ac-run-cap : each run also adds a run <k>: <outcome>; fixed <what> line to the PR description, which is where run <k> is counted from. ac-outcomes : a fix-only round's line lists only models that still count and approved both rounds; otherwise the whole diff is reviewed. Amending the criterion text to match would need the user's approval; it is left for the user to decide.

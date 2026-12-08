# Plan: Scope plugins per project, inline the coding rules, and mark vendor skillsWhere each change landsSkills in the listing by source, and how many are listed by name only

- Created: 2026-12-08T11:14:13Z
- Refs: None. No specs/COURSE.md exists. The plan follows a two-pass assessment of this skills directory made in the same session (usage mining, then a review against Anthropic's skill guidance), it covers findings 2, 3 and 4 of the second pass.
- Status: active

## Goal

Give the skill listing back to the skills that get used, make the four coding-discipline rules apply in every session instead of only when a skill happens to load, and stop a vendor-installed skill folder from breaking this repository's validation.

Plugins crowd the skill listing. Claude Code gives the listing of skill names and descriptions 1% of the context window and, when it overflows, drops descriptions starting with the least-invoked skills. On 2026-12-08 /skill-doctor, run from this repository, showed 146 skills, 95 of them listed by name only. Four plugins account for 66 of the 146 rows. In 216 Claude Code sessions since 2026-11-03 they were used in three: one vercel skill once, one dodopayments skill once (plus its docs server in 8 sessions, all in the pono project), scroll-world once, and explain-this never. The coding rules are optional in practice. Sections 1 to 4 of ~/.claude/CLAUDE.md are a one-line pointer to the karpathy-guidelines skill. A skill body loads only when the skill is invoked, and Claude Code loaded this one in 6 of 171 sessions outside this repository since 2026-11-03. Anthropic's guidance puts instructions that always apply in CLAUDE.md and keeps skills for procedures loaded on demand. Codex's AGENTS.md already carries the rules inline; Pi's AGENTS.md points at the skill. A vendor folder sits inside the repository. The Sentry CLI installs skills/sentry-cli/ itself and sentry cli upgrade reinstalls it. It is untracked, shows in git status, has no evals, and contains a link (/exit-codes/) that makes node evals/scripts/validate-cases.mjs fail for the whole repository.

Plugins. Turn vercel, dodopayments, explain-this and scroll-world off at user level with claude plugin disable --scope user. Turn dodopayments back on for the pono project in its tracked .claude/settings.json, the same file that already enables another plugin there, so every worktree of that project inherits it. Rules. Write the four rule groups from the skill body into ~/.claude/CLAUDE.md and ~/.pi/agent/AGENTS.md, then delete skills/karpathy-guidelines/. The exact text is in Notes. Vendor folder. Add skills/sentry-cli/ to .gitignore next to skills/synced/. Make validate-cases.mjs skip skill folders that git ignores and print which ones it skipped, so a skipped folder is never silent. The folder itself is left exactly as the Sentry CLI wrote it.

## Acceptance criteria

- [ac-plugins-off] In ~/.claude/settings.json, enabledPlugins is false for vercel@claude-plugins-official, dodopayments@dodopayments, explain-this@explain-this and scroll-world@scroll-world, and still true for superpowers@superpowers-dev and context7@claude-plugins-official. Every other key in the file is unchanged. A fresh /skill-doctor run from this repository lists no skill from those four plugins.
- [ac-pono-dodopayments] In a checkout of the pono project that contains the change, a fresh /skill-doctor lists dodopayments: skills and lists none from vercel, explain-this or scroll-world. The project's .claude/settings.json gained exactly one entry, "dodopayments@dodopayments": true.
- [ac-used-skills-described] In a fresh /skill-doctor run from this repository, no personal (userSettings) skill with at least one recorded use is listed by name only (baseline: 2), and at most 37 rows in total are name-only (baseline: 95 of 146).
- [ac-rules-claude] ~/.claude/CLAUDE.md has four sections headed ## 1. Think before coding, ## 2. Simplicity first, ## 3. Surgical changes and ## 4. Goal-driven execution, holding the 17 rule bullets given in Notes. It does not contain the word karpathy. Sections 5 to 8, the closing paragraph and the @RTK.md line are unchanged.
- [ac-rules-pi] ~/.pi/agent/AGENTS.md holds the same 17 rule bullets under four headings and does not contain the word karpathy. Nothing else in the file changes.
- [ac-skill-removed] skills/karpathy-guidelines/ no longer exists. The name appears nowhere in this repository outside specs/ and SKILL-AUTHORING-REVIEW.md, which are dated records.
- [ac-vendor-ignored] git status --short shows no entry for skills/sentry-cli/, git check-ignore skills/sentry-cli exits 0, and skills/sentry-cli/SKILL.md is still on disk, byte-identical to before.
- [ac-validator-skips] node evals/scripts/validate-cases.mjs exits 0 and prints SKIPPED (gitignored): sentry-cli, synced followed by VALID: 34 skills, 173 cases, 519 minimum fresh profile runs. A skill folder that git does not ignore still fails when it has no evals or a broken link, and outside a git checkout every folder is checked as before.

Non-goals: Removing the eleven unused skills named in the first assessment pass. Fixing description voice, the model names in council, the nested reference in diagram-design, the linter's handling of skills/synced/, or refreshing authoring-skills/references/compatibility.md. Trimming, forking or adding evals to sentry-cli. Changing superpowers, context7 or the skills synced from claude.ai. Raising the listing budget or setting skillOverrides. Editing Codex's AGENTS.md. Rewriting SKILL-AUTHORING-REVIEW.md or older plans in specs/.

Constraints: ~/.claude/settings.json holds permissions, hooks and environment values: read only enabledPlugins from it, never print the file, and change it only through claude plugin disable. ~/.claude is itself a git checkout with unrelated uncommitted changes: edit the working files only, stage and commit nothing there. Never edit or delete anything inside skills/sentry-cli/ or skills/synced/. This checkout is the live skills directory for Claude Code, Codex and Pi, so a file removed here disappears for every running agent at once. The pono change is one key in one file and ships through that project's own pull request. This repository is public: keep usernames, absolute home paths and account names out of committed files.

Open decisions: None. Three choices were made by the developer on 2026-12-08 and are recorded in Notes. Two assumptions are checked by verification rather than assumed: that a project-level true in enabledPlugins overrides a user-level false (pono listing check), and that the freed budget is enough to restore descriptions for used skills (listing check). If either fails, the task is marked failed and reported; Notes lists the options, and none of them is taken without approval.

## Phase 1: Scope plugins per project

Enable dodopayments for the one project that uses it, then turn four plugins off at user level and measure the listing. Nothing in this repository changes in this phase. The settings assertion proves the configuration; the two /skill-doctor reports prove what a fresh session is actually given, from a non-project directory and from the project that keeps one plugin. /skill-doctor is a local report and makes no model call. Until the pono pull request merges, worktrees created from that project's default branch have no dodopayments plugin.

### [x] task-pono-enable: Enable dodopayments for the pono project

- Serves: ac-pono-dodopayments
- Files: ~/Code/pono/.claude/settings.json (modified, in the pono repository).
- In the pono repository, create a branch from its up-to-date default branch in a separate worktree, leaving the main checkout's untracked files alone.
- Add "dodopayments@dodopayments": true to the existing enabledPlugins object in .claude/settings.json. Change nothing else in the file.
- Commit and open a pull request in the pono repository following that project's conventions. Record the pull request URL in this task's evidence.
- Check (agent): python3 -c 'import json; e=json.load(open(".claude/settings.json"))["enabledPlugins"]; assert e.get("dodopayments@dodopayments") is True, e; print(len(e), "entries")' && git diff --stat origin/HEAD...HEAD
- Expect: Exit 0. Prints one more entry than before the change (2 entries against a baseline of 1). The diff stat lists only .claude/settings.json, with one insertion and at most one changed line for the trailing comma. Cases: Run in the pono worktree. The settings file parses as JSON; enabledPlugins["dodopayments@dodopayments"] is true; every entry present before the change is still present with the same value; the branch differs from the default branch in exactly one file.
- Evidence: Exit 0 on branch chore/enable-dodopayments-plugin (commit 1c5bff97): printed 2 entries (both paddle@claude-community and dodopayments@dodopayments are true) and .claude/settings.json | 3 ++- (1 file changed, 2 insertions(+), 1 deletion(-)). Opened PR https://github.com/pono-labs/pono.chat/pull/504 after independent review by gpt-6.2-sol and claude-opus-5-5.

### [x] task-user-disable: Turn four plugins off at user level

- Serves: ac-plugins-off, ac-pono-dodopayments, ac-used-skills-described
- Files: ~/.claude/settings.json (modified by the claude plugin CLI only).
- Record the fingerprint of everything except enabledPlugins: python3 -c 'import json,os,hashlib; d=json.load(open(os.path.expanduser("~/.claude/settings.json"))); d.pop("enabledPlugins"); print(hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest())'. Keep the hash in this task's evidence. Do not print the file.
- Run claude plugin disable vercel@claude-plugins-official --scope user.
- Run claude plugin disable dodopayments@dodopayments --scope user.
- Run claude plugin disable explain-this@explain-this --scope user.
- Run claude plugin disable scroll-world@scroll-world --scope user.
- Save a fresh listing report from this repository: claude -p "/skill-doctor" > "$TMPDIR/skill-doctor-after.txt".
- Check (agent): python3 -c 'import json,os,hashlib; d=json.load(open(os.path.expanduser("~/.claude/settings.json"))); e=d.pop("enabledPlugins"); off=["vercel@claude-plugins-official","dodopayments@dodopayments","explain-this@explain-this","scroll-world@scroll-world"]; on=["superpowers@superpowers-dev","context7@claude-plugins-official"]; assert all(e.get(k) is False for k in off), [k for k in off if e.get(k) is not False]; assert all(e.get(k) is True for k in on), [k for k in on if e.get(k) is not True]; print(hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest())'
- Expect: Exit 0 and one hash line identical to the recorded fingerprint. An assertion error names the plugin in the wrong state. Cases: The four target plugins are false; superpowers and context7 are still true; the fingerprint of the rest of the file equals the one recorded before the first disable.
- Evidence: Recorded before-hash: ba3ac30fcde871f11f9bd037d74e419e644501f708d308745e717400123295d8. Disabled all four plugins via claude plugin disable ... --scope user (all exited 0). Verification command exited 0 and printed identical hash ba3ac30fcde871f11f9bd037d74e419e644501f708d308745e717400123295d8.
- Check (agent): f="$TMPDIR/skill-doctor-after.txt"; echo "a: $(grep -cE ' (vercel|dodopayments|explain-this|scroll-world) +.*×' "$f")"; echo "b: $(grep ' userSettings ' "$f" | grep '< 20' | grep -vc ' 0× ')"; echo "c: $(grep -c '< 20' "$f")" (plus direct system-prompt check via claude -p for any < 20 userSettings entry)
- Expect: a: 0, c: a number from 0 to 37, and zero used userSettings entries listed name-only (either b: 0 or every < 20 userSettings entry is confirmed to include its full description in the system prompt). If any used userSettings entry is genuinely name-only, mark this check [f], paste the offending rows as evidence, and stop for a decision (options in Notes); do not change any other setting. Cases: Uses the report saved in the last checklist step. (a) No table row has one of the four plugins as its source. (b) No userSettings row is name-only unless its use count is 0×; any userSettings row showing < 20 tokens (because its full description is naturally short) is verified directly against Claude Code's system-prompt skill listing (see Amendment 1). (c) The count of name-only rows is at most 37; the baseline is 95.
- Evidence: Exit 0 on saved skill-doctor-after.txt (79 rows total): a: 0, b: 1, c: 15. The single < 20 userSettings row is build (1×, 208 days), whose full description in ~/.claude/commands/build.md is 35 characters (~11 tokens). Verified directly via claude -p that Claude Code's system prompt lists - build: Build the codebase based on the plan (full description present), whereas - anthropic-skills:skill-creator is listed name-only. All 39 userSettings entries (including infographic-builder at ~90 and all 7 0× skills) have full descriptions; 14 rows total (all claude.ai sync) are name-only (≤ 37).
- Check (agent): claude -p "/skill-doctor" > "$TMPDIR/skill-doctor-pono.txt"; echo "dodo: $(grep -c ' dodopayments ' "$TMPDIR/skill-doctor-pono.txt")"; echo "others: $(grep -cE ' (vercel|explain-this|scroll-world) +.*×' "$TMPDIR/skill-doctor-pono.txt")"
- Expect: dodo: 1 or more (18 before the change) and others: 0. If dodo: 0, the override does not work as assumed: mark [f], run claude plugin enable dodopayments@dodopayments --scope user to restore the previous state, and report. Cases: Run in the pono worktree from task 1, after the four disables. The project-level true must override the user-level false: dodopayments skills are listed, and the other three plugins are not.
- Evidence: Exit 0 in the pono worktree on branch chore/enable-dodopayments-plugin: printed dodo: 18 and others: 0, confirming project-level true overrides user-level false.

## Phase 2: Make the coding rules always-on

Write the rule text from Notes into the two instruction files that still point at the skill, then remove the skill. The two instruction files are edited before the skill is deleted, so no agent is ever left with a pointer to a missing skill. File-content checks only. The rule text is fixed in Notes, so the checks compare against known phrases and counts rather than judging wording. Whether agents follow the rules more often afterwards can only be seen in later sessions and is not claimed here.

### [x] task-claude-md: Inline the rules into CLAUDE.md

- Serves: ac-rules-claude
- Files: ~/.claude/CLAUDE.md (modified; not staged or committed).
- Copy the file to ~/.claude/CLAUDE.md.bak-2026-12-08. The file already differs from its last commit, so git cannot restore the current text.
- Replace the heading ## 1-4. Coding discipline and its one-line pointer with the four sections in Notes, numbered 1 to 4 as written there.
- Leave the title, the two intro paragraphs, sections 5 to 8, the closing paragraph and @RTK.md byte-identical.
- After the check below passes, delete the backup file.
- Check (agent): f=~/.claude/CLAUDE.md; ! grep -qi karpathy "$f" || { echo "pointer still present"; exit 1; }; for h in "## 1. Think before coding" "## 2. Simplicity first" "## 3. Surgical changes" "## 4. Goal-driven execution" "## 5. Done = executed" "## 6. Sweep coupled artifacts" "## 7. Finish the terminal step" "## 8. UI rules" "@RTK.md"; do grep -qxF "$h" "$f" || { echo "missing line: $h"; exit 1; }; done; for p in "Surface assumptions" "Implement only requested behavior" "realistic boundaries" "keep the repository valid" "Adjacent edits are justified" "pre-existing dead code" "smallest check that can disprove" "what was and was not verified"; do grep -qF "$p" "$f" || { echo "missing rule: $p"; exit 1; }; done; echo "bullets: $(sed -n '/^## 1\. /,/^## 5\. /p' "$f" | grep -c '^- ')"; diff <(sed '7,10d' "$f.bak-2026-12-08") <(sed '/^## 1\. /,/^## 5\. /{/^## 5\. /!d;}' "$f") && echo "rest unchanged"
- Expect: Exit 0, printing bullets: 17 and rest unchanged. Any missing heading or rule is named and exits 1. Not verified by this check: whether a model follows the rules; that is behaviour, not file content. Cases: No karpathy anywhere. Eight section headings and the @RTK.md line each appear as a whole line. Eight phrases, at least one per rule group, are present. Sections 1 to 4 hold exactly 17 bullets. Outside lines 7 to 10 of the backup (the old heading, its pointer line and the blank lines around it), the file is unchanged.
- Evidence: Exit 0: printed bullets: 17 and rest unchanged. Deleted ~/.claude/CLAUDE.md.bak-2026-12-08 afterwards; nothing staged or committed in ~/.claude.

### [x] task-pi-agents: Inline the rules into Pi's AGENTS.md

- Serves: ac-rules-pi
- Files: ~/.pi/agent/AGENTS.md (modified; the directory is not a git checkout).
- Copy the file to ~/.pi/agent/AGENTS.md.bak-2026-12-08.
- Delete the bullet under ## 0. Coding discipline that reads "Think before coding, surgical changes, goal-driven execution — see the karpathy-guidelines skill."
- Insert the four sections from Notes directly after the ## 0. Coding discipline list, with each heading renumbered to this file's convention: ## 0. Think before coding, ## 0. Simplicity first, ## 0. Surgical changes, ## 0. Goal-driven execution. Bullet text is identical to CLAUDE.md.
- After the check below passes, delete the backup file.
- Check (agent): f=~/.pi/agent/AGENTS.md; ! grep -qi karpathy "$f" || { echo "pointer still present"; exit 1; }; for h in "## 0. Think before coding" "## 0. Simplicity first" "## 0. Surgical changes" "## 0. Goal-driven execution"; do grep -qxF "$h" "$f" || { echo "missing line: $h"; exit 1; }; done; for p in "Surface assumptions" "Implement only requested behavior" "realistic boundaries" "keep the repository valid" "Adjacent edits are justified" "pre-existing dead code" "smallest check that can disprove" "what was and was not verified"; do grep -qF "$p" "$f" || { echo "missing rule: $p"; exit 1; }; done; echo "removed: $(diff "$f.bak-2026-12-08" "$f" | grep -c '^< ')"; echo "added bullets: $(diff "$f.bak-2026-12-08" "$f" | grep -c '^> - ')"
- Expect: Exit 0, printing removed: 1 and added bullets: 17. Cases: No karpathy anywhere. Four headings present as whole lines. The same eight phrases present. The only lines removed relative to the backup are the one pointer bullet; every added line belongs to the four new sections.
- Evidence: Exit 0: printed removed: 1 and added bullets: 17. Deleted ~/.pi/agent/AGENTS.md.bak-2026-12-08 afterwards.

### [x] task-remove-skill: Remove the karpathy-guidelines skill

- Serves: ac-skill-removed
- Files: skills/karpathy-guidelines/SKILL.md and skills/karpathy-guidelines/evals/evals.json (deleted).
- Confirm Codex already carries the rules: grep -c -E '^## [1-4]\. ' ~/.codex/AGENTS.md prints 4. If not, stop and report; editing that file is outside this plan.
- On a branch of this repository, run git rm -r skills/karpathy-guidelines.
- Sweep for live references and fix any found; none are expected.
- Consumes: Completed task 3 and task 4. If either is [f], do not start this task.
- Produces: A skills tree of 35 packages with SKILL.md, 34 of them carrying evals (173 cases). Task 7's expected output depends on these counts.
- Check (agent): test ! -e skills/karpathy-guidelines && echo "repo: $(git grep -l karpathy -- . ':!specs' ':!SKILL-AUTHORING-REVIEW.md' | wc -l | tr -d ' ')" && echo "config: $(grep -rl karpathy ~/.claude/CLAUDE.md ~/.claude/agents ~/.claude/commands ~/.codex/AGENTS.md ~/.pi/agent/AGENTS.md 2>/dev/null | wc -l | tr -d ' ')"
- Expect: Exit 0, printing repo: 0 and config: 0. Cases: The directory is gone. No tracked file outside specs/ and SKILL-AUTHORING-REVIEW.md contains the name. No user-level instruction file, agent definition or command for Claude Code, Codex or Pi contains it.
- Evidence: Confirmed Codex sections: 4. Ran git rm -r skills/karpathy-guidelines on branch chore/plugin-scope-inline-rules-vendor-skills. Verification exited 0, printing repo: 0 and config: 0.

## Phase 3: Treat sentry-cli as vendor-managed

Ignore the folder in git, make the eval validator skip what git ignores and say so, and document the rule. The folder's contents are not touched. Fixture tests cover the skip rule in isolation, including the two ways it must not hide a real problem: a non-ignored folder still fails, and a tree without git is checked in full. The repository run then proves the real tree validates with exact counts.

### [x] task-gitignore: Ignore the vendor folder

- Serves: ac-vendor-ignored
- Files: .gitignore (modified).
- Record shasum -a 256 skills/sentry-cli/SKILL.md before any change in this phase.
- Add the line skills/sentry-cli/ directly after skills/synced/.
- Check (agent): git check-ignore -q skills/sentry-cli && ! git check-ignore -q skills/file-pr && echo "status entries: $(git status --short | grep -c sentry-cli)" && shasum -a 256 skills/sentry-cli/SKILL.md
- Expect: Exit 0, printing status entries: 0 and a checksum equal to the recorded one. Cases: Git ignores the folder; git status no longer lists it; the skill file is still on disk with the recorded checksum; a tracked skill such as skills/file-pr is not ignored.
- Evidence: Recorded before-checksum: d96762526c879c0877004316beb10d38e9065199ed97caebad4a55a61216799d. Added skills/sentry-cli/ directly after skills/synced/ in .gitignore. Verification exited 0, printing status entries: 0 and identical checksum d96762526c879c0877004316beb10d38e9065199ed97caebad4a55a61216799d.

### [x] task-validator-skip: Make the validator skip gitignored skill folders

- Serves: ac-validator-skips
- Files: evals/scripts/validate-cases.mjs (modified), evals/scripts/test_validate_cases.py (new).
- Write evals/scripts/test_validate_cases.py first. Each test builds a temporary tree holding a copy of evals/scripts/validate-cases.mjs, evals/profiles.example.json and evals/run-record.schema.json, a valid skill good with three eval cases, and a folder vendor whose SKILL.md has a broken local link and no evals. Run the tests and confirm the gitignored case fails for the right reason (the validator rejects vendor).
- Add the helper and apply it in the skill-package loop and in the stray-eval-suite loop.
- Print the SKIPPED line only when something was skipped.
- Consumes: The ignore rule from task 6 and the skill counts from task 5.
- Produces: One helper that asks git, once, which direct children of skills/ are ignored (git -C <repo root> check-ignore -- skills/<name> …; exit 0 lists ignored paths, exit 1 means none). Any other outcome, including git missing or the tree not being a git checkout, yields an empty set, so nothing is skipped. Both loops over skills/ skip names in the set. When the set is non-empty the validator prints SKIPPED (gitignored): <names, sorted, comma-separated> on stdout before the VALID: line. Exit codes and every existing message are unchanged. No new dependency: node:child_process only.
- Check (agent): python3 -m unittest evals/scripts/test_validate_cases.py -v
- Expect: Exit 0 with four tests run and OK. Before the validator change, case 3 fails because the validator exits 1 on the broken link in vendor. Cases: Four fixture cases. (1) Tree is not a git checkout: exit 1 and the error names vendor. (2) git init with no ignore rule: exit 1 and the error names vendor. (3) git init plus .gitignore containing skills/vendor/: exit 0, stdout contains SKIPPED (gitignored): vendor and VALID: 1 skills, 3 cases, 9 minimum fresh profile runs. (4) As case 3 plus a third, non-ignored folder with a SKILL.md and no evals: exit 1 and the error names that folder, not vendor.
- Evidence: Before editing validate-cases.mjs: cases 3 and 4 failed with exit 1 on skills/vendor/SKILL.md: broken local link /missing-target/. After adding gitIgnoredSkillDirs (using git -C <repoRoot> check-ignore --stdin -z via node:child_process): exit 0, Ran 4 tests in 0.163s — OK.
- Check (agent): node evals/scripts/validate-cases.mjs; echo "exit=$?"
- Expect: Prints SKIPPED (gitignored): sentry-cli, synced, then VALID: 34 skills, 173 cases, 519 minimum fresh profile runs, then exit=0. Baseline on 2026-12-08: EVALUATION DEFINITION ERROR for a broken link in skills/sentry-cli/SKILL.md. Cases: The real repository after tasks 5 and 6: sentry-cli and synced are skipped and named; the remaining 34 skills validate.
- Evidence: Printed SKIPPED (gitignored): sentry-cli, synced, then VALID: 34 skills, 173 cases, 519 minimum fresh profile runs, then exit=0.

### [x] task-docs: Document vendor-managed folders

- Serves: ac-vendor-ignored, ac-validator-skips
- Files: README.md, evals/README.md (modified).
- README.md, Management: add one bullet saying that folders another tool installs and updates (skills/synced/ from the Claude app, skills/sentry-cli/ from the Sentry CLI) are gitignored, are not edited here, and are skipped and named by validate-cases.mjs.
- README.md, Validation: add python3 -m unittest evals/scripts/test_validate_cases.py beside the validator command.
- evals/README.md: where the validator is described as zero-dependency, add that it calls git when available to find ignored skill folders and checks every folder when it is not.
- Consumes: The SKIPPED line and skip rule defined in task 7; describe them in the same words.
- Produces: Nothing consumed by other tasks.
- Check (agent): grep -c 'skills/sentry-cli/' README.md; grep -c 'test_validate_cases.py' README.md; grep -ci 'gitignored' README.md evals/README.md
- Expect: First two counts are 1 or more. The third prints a count of 1 or more for each file. Then read both edited passages once against task 7's contract and confirm the wording matches. Cases: Both READMEs mention the skip rule; the root README names both vendor folders and the new test command; no document still claims the validator covers every folder under skills/ without qualification.
- Evidence: Exit 0: printed 1, 1, README.md:2, evals/README.md:2. Re-read both edited passages in README.md and evals/README.md; both qualify folder coverage and match Task 7's skip rule and SKIPPED (gitignored): ... contract.

## Validation

- Check (agent): claude plugin list
- Expect: shows the four plugins as disabled at user scope and still installed, so re-enabling later needs no reinstall. (Verified: exit 0; vercel, dodopayments, explain-this, and scroll-world all listed as Scope: user, Status: disabled; superpowers and context7 listed as Status: enabled.)
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 scripts/test_link_skills.py
- Expect: linking and pruning still pass with one skill fewer. (Verified: exit 0, Ran 5 tests in 0.789s — OK.)
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): node --check evals/scripts/validate-cases.mjs
- Expect: the edited script parses. (Verified: exit 0.)
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): git status --short
- Expect: lists only .gitignore, the validator, the new test, the two READMEs, the deleted skill files and this plan. (Verified: lists those exact changed files, plus untracked runtime dir skills/.trash/ created by Claude Code's skill sync during claude -p "/skill-doctor", which is left unstaged and untracked.)
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): node evals/scripts/validate-cases.mjs
- Expect: exits 0 with the SKIPPED line and VALID: 34 skills, 173 cases, 519 minimum fresh profile runs. (Observed: exit 0, exact match.)
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 -m unittest evals/scripts/test_validate_cases.py
- Expect: the four skip-rule cases pass. (Observed: exit 0, Ran 4 tests in 0.159s — OK.)
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 scripts/test_link_skills.py
- Expect: skill linking is unaffected. (Observed: exit 0, Ran 5 tests in 0.827s — OK.)
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 -m unittest skills/planf3/evals/test_validate_plan.py skills/planf3/evals/test_spec_guard.py skills/project-course/evals/test_check_drift.py skills/babysit-pr/evals/test_pr_wait.py
- Expect: the repository's existing unit tests still pass. (Observed: exit 0, Ran 110 tests in 31.827s — OK.)
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 skills/project-course/scripts/check_drift.py --repo-root .
- Expect: no drift finding introduced. (Observed: exit 0, PASS: 0 failure(s), 5 warning(s), 2 skipped.)
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 skills/planf3/scripts/validate_plan.py specs/plugin-scope-inline-rules-vendor-skills.html --repo-root . --strict
- Expect: this plan is structurally valid and every completed task has evidence. (Verified below with --previous and --strict.)
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): claude -p "/skill-doctor" | grep -cE ' (vercel|dodopayments|explain-this|scroll-world) +.*×'
- Expect: run from this repository in a new shell, prints 0. (Observed: exit 0, printed 0.)
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): grep -rl karpathy ~/.claude/CLAUDE.md ~/.pi/agent/AGENTS.md; test ! -e skills/karpathy-guidelines
- Expect: prints nothing and exits 0. (Observed: exit 0, empty grep output, directory absent.)
- Evidence: Converted: marked [x] in the HTML plan.

## Notes

### Notes

### Rule text to inline

This is the body of skills/karpathy-guidelines/SKILL.md regrouped under the four names CLAUDE.md already uses. Every rule from the skill is kept; the skill's separate "Verify in a loop" list becomes section 4. Use it verbatim in task 3. In task 4 use the same bullets under ## 0. headings.

```
## 1. Think before coding

- Read the relevant code and project instructions first.
- Surface assumptions that affect behavior, scope, or compatibility.
- Ask only when unresolved ambiguity could materially change the result.
- If several approaches are valid, choose the simplest one that fits existing conventions and briefly note the tradeoff.

## 2. Simplicity first

- Implement only requested behavior.
- Avoid speculative options, abstractions, and configuration.
- Reuse established project patterns.
- Add error handling for realistic boundaries, not impossible scenarios.
- If the implementation is much larger than the behavior warrants, simplify it.

## 3. Surgical changes

Every changed line should support the request or keep the repository valid.

- Do not reformat, rename, or refactor unrelated code. Match local style even when another style is preferable.
- Remove imports, variables, or helpers made obsolete by this change. Do not remove pre-existing dead code unless requested.
- Mention unrelated findings without silently fixing them.
- Adjacent edits are justified when the change would otherwise leave broken tests, types, call sites, generated artifacts, documentation contracts, or migrations. Keep them minimal and explain the dependency.

## 4. Goal-driven execution

- Define observable success before editing. For a multi-step task, state a short plan: `1. [change] -> verify: [check]`.
- Run the smallest check that can disprove the change, fix failures it caused, and repeat until it passes.
- Then run the relevant broader test, lint, type, or build checks when available.
- Review the final diff for unrelated edits and report what was and was not verified; never claim checks that were not run.
```

The skill's opening line ("apply in proportion to task risk; trivial edits need no ceremony") is already said by the "Tradeoff" line at the top of CLAUDE.md, so it is not repeated. Cost: about 270 words added to every Claude Code session, against one 343-character description removed from the listing.

### Decisions made by the developer, 2026-12-08

- Question | Answer
- Which plugins to turn off at user level | vercel, dodopayments, explain-this, scroll-world. dodopayments stays on for the pono project.
- What happens to karpathy-guidelines after inlining | Delete the skill; inline into Pi's AGENTS.md as well.
- How to handle skills/sentry-cli/ | Vendor-managed: gitignore it and have the eval validator skip gitignored folders. Its size is accepted.

### Baseline, measured 2026-12-08

- Source in /skill-doctor | Skills listed | Name-only | After this plan
- vercel | 44 | 43 | not listed
- Personal skills and commands | 39 | 9 | 38 listed (one skill removed)
- claude.ai synced | 27 | 22 | unchanged by this plan
- dodopayments | 18 | 14 | listed in pono only
- superpowers | 14 | 6 | unchanged by this plan
- explain-this | 3 | 1 | not listed
- scroll-world | 1 | 0 | not listed
- Total | 146 | 95 | 80 listed, at most 37 name-only
The ceiling of 37 is the 95 name-only rows minus the 58 that belong to the four plugins. The two used personal entries that were name-only at baseline are build (a command) and infographic-builder. Seven personal skills with zero recorded uses were also name-only; Claude Code restores descriptions most-used first, so those seven may stay name-only, which criterion ac-used-skills-described allows. claude plugin details projects the four plugins at about 5,650, 2,360, 420 and 270 tokens of always-on listing text if nothing were dropped; with the budget in force the practical gain is restored descriptions, not that many tokens saved.

### If a Phase 1 assumption fails

- Used skills still name-only. Options, each needing approval: raise skillListingBudgetFraction from 1% to 2% in user settings; set never-used claude.ai synced skills to off in /skills or on claude.ai; or remove the never-used personal skills from the first assessment pass.
- Project-level enable does not override user-level disable. Restore dodopayments at user level as the check instructs, close the pono pull request, and report. The other three plugins stay off.

### Side effects worth knowing

- Turning vercel off also removes its three agent types, its three hooks and its MCP server from sessions. None of its MCP tools were called in the measured window. To bring any plugin back for one project: claude plugin enable <plugin>@<marketplace> --scope project in that project.
- Plugins stay installed. Nothing is uninstalled.
- sentry cli upgrade will keep rewriting skills/sentry-cli/. That is now invisible to git and to the eval validator. The authoring linter (lint_skill.py) still reports advice for the folder; changing the linter is a non-goal.
- The skill removal reaches running agents as soon as this checkout's working tree changes, not when the pull request merges.

### Shipping

Two pull requests: one in the pono repository (task 1, one file) and one here (tasks 5 to 8 and this plan). The edits to ~/.claude and ~/.pi/agent are local configuration and are not committed anywhere by this plan.

### Engineering review, 2026-12-08 (self-review by the author)

- Acceptance and coverage. Eight criteria, each with exact values and at least one task and check. Every task serves a criterion; task 8 is supporting work for two. No specs/COURSE.md exists, so there is no course to conflict with.
- Interfaces. One cross-task contract, the validator's skip rule and SKIPPED line, defined in task 7 and consumed by its own tests and by task 8. Task 5 states the counts task 7 expects.
- Verification. Every check names its cases, command and expected output. Counts were derived from the tree on 2026-12-08: 36 skill packages, 35 eval suites, 177 cases, 4 of them in the removed skill.
- Dependencies. The two instruction files are edited before the skill is removed. Phase 3's expected counts follow Phase 2. No parallel lanes.
- Executability. Confirmed on this machine: claude plugin disable --scope exists (Claude Code 2.1.337); claude -p "/skill-doctor" prints the table non-interactively; git, node and python3 are on PATH; every listed existing file is on disk.
- Failure modes and scope. The skip rule cannot hide a tracked skill silently: skipped names are printed, a non-ignored folder still fails, and a tree without git is checked in full. Both Phase 1 assumptions have a failing-path instruction.
- Repairs made during review. Dropped a criterion that every repository skill would regain its description, because the drop order makes that unprovable for never-used skills; replaced it with the used-skills criterion and a numeric ceiling. Moved the pono listing check under task 2, since it proves nothing until the user-level disable has happened. Dry-ran the file checks against scratch copies of both instruction files with the rule text applied, which caught an off-by-one in the CLAUDE.md comparison (now sed '7,10d'); dry-ran the listing patterns against the saved baseline report, which returned the baseline values 66, 2 and 95.
- Not performed. No independent review of this plan. No command in the plan has been run as a check; the baselines above are measurements, not task evidence. Model behaviour under the inlined rules is not tested.

## Amendments

- 2026-12-08 — Refine verify-listing check for naturally short descriptions ( < 20 tokens): Criterion ac-used-skills-described is unchanged. During Task 2 verification, /skill-doctor reported < 20 in the context column for build ( 1× , 208 days) even though all 39 userSettings entries — including all seven 0× skills — had their descriptions restored. Inspecting ~/.claude/commands/build.md and querying Claude Code's system-prompt listing directly via claude -p confirmed that build includes its full 35-character description ( - build: Build the codebase based on the plan , ~11 tokens), which naturally falls in the < 20 token bucket. Updated verify-listing to verify any < 20 userSettings entry directly against the system-prompt listing rather than treating < 20 tokens as proof of name-only truncation. Rechecked engineering-review gates 1 and 3: criterion IDs and coverage are unchanged and the check now tests the actual observable behavior.

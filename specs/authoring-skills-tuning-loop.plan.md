# Plan: Authoring-skills tuning loopStatic review becomes an observed tuning loopCoverage of the live doc by the current skillThe upgraded Improve route and the files that serve each stepWhat the trace script consumes and produces

- Created: 2026-10-08T15:51:09Z
- Refs: SKILL-AUTHORING-REVIEW.md, https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
- Status: retired: pre-criteria plan converted from HTML for history

## Goal

Bring skills/authoring-skills up to the current Anthropic skill-authoring best practices so it is the one place this repository goes to tune and improve an existing skill. The user chose to update the existing skill rather than add a second meta-skill.

Most of the live guidance is already captured: the condensed reference, the linter's 26 checks, and the 13-dimension rubric cover frontmatter, naming, descriptions, progressive disclosure, feedback loops, content rules, and script hygiene. What is missing is the doc's core procedure for improving a skill that already exists: use it with a fresh instance on real work, watch how that instance navigates the files, bring specific observations back, refine, and test again. The Improve route today is a single static pass. It lints, grades, cuts, redistributes, and reports without ever running the skill. The navigation signals the doc names (unexpected read order, missed references, a file read on every run, a file never read) have no tool that extracts them from a transcript, so the last eval round extracted them by hand.

Four coordinated edits inside skills/authoring-skills. First, refresh the condensed guidelines so every section of the live doc has a home. Second, add the tuning loop: a new references/tuning-diagnostics.md that owns the Claude A / Claude B cycle, the four navigation signals, and a symptom-to-edit table, plus a rewritten Improve workflow that ends in an observed run rather than a report. Third, make observation mechanical with scripts/trace_skill_use.py, which reads a fresh-session transcript and prints whether the skill fired, which bundled files were read in what order, which reads were partial, and which files were never opened. Fourth, add a rubric dimension for observed behaviour and a linter check for unjustified script constants, update the skill's own evals, and dogfood the loop on one real target before committing.

## Acceptance criteria

## Phase 1: Refresh the guidelines reference

Make references/authoring-guidelines.md a faithful condensation of the live doc, with the paragraphs the new tuning reference will own removed so each idea lives in one file. The doc is already fetched; the coverage map in Notes lists every section and where it lands. Mechanical checks only. The linter proves the reference still has a Contents list and is reachable; the eval validator proves local links; a shell loop proves Contents and headings agree.

## Phase 2: Add the tuning loop

Create the reference that owns the iterate procedure, rewrite the Improve workflow around it, extend the rubric, and update the router. This is the substance of the request; the script in Phase 3 only makes one step of it cheaper. Linter for the mechanical dimensions, eval validator for links, and a self-grade against the extended rubric recorded in the build report. The trace script does not exist yet, so dimension 14 is graded by hand in this phase and re-graded mechanically in Phase 4.

## Phase 3: Make observation mechanical

A bundled script for the deterministic part of observing a run, and one new linter check the doc asks for. Both follow the doc's own script rules: solve rather than defer, justify every constant, print specific errors. Run the script on the fixture and on a deliberately bad input; run the linter on a throwaway skill with a voodoo constant and on authoring-skills itself.

## Phase 4: Evals, dogfood, sweep, commit

Update the skill's own evals to demand the loop, prove the loop on one real target, sweep the coupled documents, and commit. The repository's own validators plus the evidence of one real run. A test that would pass without the dogfood run is not enough here, because the point of the phase is that the loop was executed, not described.

## Validation

- Check (agent): In Eval-driven development, replace the single "test with every model" line with the doc's three-question matrix: fast profile, does the skill give enough guidance; balanced, is it clear and efficient; strongest, does it avoid over-explaining. Map the doc's model names to the repo's three capability profiles rather than naming models.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): In Scripts, add the platform note on package installation (claude.ai can install from npm and PyPI; the API code-execution environment cannot and has no network) and the four reasons a bundled script beats generated code.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): In Workflows and feedback loops, add the doc's "when to use" list for plan-validate-execute (batch, destructive, complex validation rules, high stakes) if absent.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Add "workflows that outgrow a screen move to their own file and are routed from a table" only if that sentence is not already in Progressive disclosure.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Cut the Claude A / Claude B paragraph and the "watch how B navigates" paragraph from Eval-driven development; Phase 2 recreates them, expanded, in references/tuning-diagnostics.md. Leave one sentence: "Improving a skill from observed runs is the Improve route; its signals and edits are in the tuning reference" so a reader knows where it went without a nested reference link.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Keep the Contents list accurate: every section listed exists as a heading and every heading is listed.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 skills/authoring-skills/scripts/lint_skill.py skills/authoring-skills
- Expect: exits 0
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): node evals/scripts/validate-cases.mjs
- Expect: passes; no broken local link
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): grep -E '^## ' skills/authoring-skills/references/authoring-guidelines.md | sed 's/^## //' | grep -v '^Contents$' | while read -r h; do grep -qxF "- $h" skills/authoring-skills/references/authoring-guidelines.md || echo "missing from Contents: $h"; done
- Expect: prints nothing
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Open with a ## Contents list (the file will exceed 100 lines). Sections: The loop; Capturing a run; Navigation signals; Symptom to edit; Report shape.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): The loop: the doc's six steps for iterating on an existing skill, in the repo's terms. Use the skill in a real workflow, not a test scenario; observe where the fresh instance struggles, succeeds, or chooses unexpectedly; bring the specific observation back with the current SKILL.md; apply the edit (reorganise for prominence, stronger modal, restructure the workflow); test again on the same prompt; repeat as new scenarios appear. Include the doc's "why this works" in one sentence.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Capturing a run: a fresh session per required profile with the skill discoverable and not force-loaded, following the run contract in evals/README.md; save the transcript; run scripts/trace_skill_use.py <skill-dir> <transcript>; when a fresh session cannot be run, write "observation skipped: <reason>" in the report and grade dimension 14 as failing with that reason. Show the Claude Code invocation that produces a parseable transcript (claude -p "<prompt>" --output-format stream-json --verbose > run.jsonl) and name the Pi equivalent as "use the text fallback on its printed transcript".
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Navigation signals: the doc's four, each with what it means and the edit it implies. Unexpected read order means the structure is not intuitive. A reference never followed means the link or its condition is not prominent. A file read on every run belongs in SKILL.md. A file never read is unnecessary or badly signalled. Add the partial-read signal (head, sed -n, limit) which means a nested or long file without a Contents list.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Symptom to edit: one table, columns Symptom, Likely cause, Edit, Rubric dimension. Rows at minimum: never fires; fires on the wrong prompts; rule present but ignored; files read in unexpected order; reference never followed; same reference read every run; bundled file never read; partial reads; works on the strongest profile and fails on the fast one; picks inconsistently among listed options; skips a validation step; errors in a batch or destructive step; a script fails and the instance improvises; "tool not found" on an MCP tool; output shape varies; output style is off. Each Edit names a concrete change and the doc pattern behind it (prominence or stronger modal, description phrases, boundary clause, inline, delete or re-signal, flatten or add Contents, more guidance for the fast profile, default plus escape hatch, validator loop with "only proceed when it passes", plan-validate-execute, solve-don't-defer with verbose errors, fully qualified Server:tool, strict template, input/output pairs).
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Report shape: a table with one row per observed symptom: symptom, evidence (trace line or transcript excerpt), edit applied, retest result. Followed by the before/after numbers the current workflow already reports.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Keep the file under 150 lines; prose stays terse because the reader is the model.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Keep steps Locate, Lint, Grade, Subtract, Redistribute, Re-lint and regrade as they are.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Insert Observe: capture one fresh-session run per required profile on a real prompt for the target skill (the target's own evals/evals.json prompts are the default source), run the trace script, read Navigation signals and Symptom to edit in references/tuning-diagnostics.md.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Insert Diagnose: every failed expected behaviour and every navigation signal maps to one row of the table; a symptom with no edit is reported, not fixed.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Insert Refine and Retest: apply the edits, re-lint, rerun the same prompts, compare traces. Exit when the traces show the intended routes and the evals pass, or when a remaining failure is kept deliberately with its reason.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Extend Report with the report shape from the tuning reference, placed before the existing before/after numbers. State the narrow-ask rule still holds: "it never triggers" runs the whole route, and the observed run is the proof that the new description fires.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Keep the workflow under 30 lines; depth stays in the reference.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Add dimension 14, Observed behaviour: passes when a fresh session per required profile has used the skill on a real prompt since its last edit, the trace shows SKILL.md read first, every reference the task needed was opened in full, no bundled file was read on every run, and no bundled file went unread across all runs without a stated reason. Proved by: trace script (reads, order, partial reads) plus judgment (whether the files read were the right ones).
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Amend dimension 3 to add "workflows are numbered steps, and quality-critical steps sit inside a validator loop that proceeds only on pass".
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Amend dimension 9 to add "one default with an escape hatch, never a menu of equivalent options".
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Amend dimension 11 to add "MCP tools are named Server:tool" and "validators report the specific problem and the valid alternatives". Note that script-constants now proves the voodoo-constant clause mechanically.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Keep the Output section unchanged so existing eval expectations about verdict lines still hold.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Description: add the tuning phrases a user types, in third person, for example "tune this skill", "Claude ignores the rule in my skill", "my skill reads the wrong files", "the skill works on the big model but not the small one". Stay under 1,024 characters.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Contracts: add "An Improve run ends with an observed fresh-session run, or an explicit note that observation was skipped and why."
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Files table: add references/tuning-diagnostics.md (read it when diagnosing an observed run or deciding what edit a symptom implies) and scripts/trace_skill_use.py (never read; run it on a saved transcript). Update the guidelines row's "Contents list names ten sections" if the count changes.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Workflow table Improve row: extend "When to call it" with "or to tune it against observed runs".
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): In workflows/create-skill.md step 9, add "record files read with scripts/trace_skill_use.py" so Create and Improve observe the same way.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 skills/authoring-skills/scripts/lint_skill.py skills/authoring-skills
- Expect: exits 0; SKILL.md under 150 lines; no route above 50% of bundled bytes, or the remaining WARN is named in the report with the reason it stays
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): node evals/scripts/validate-cases.mjs
- Expect: passes
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): wc -l skills/authoring-skills/references/tuning-diagnostics.md skills/authoring-skills/workflows/improve-skill.md
- Expect: under 150 and under 30
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): grep -c '' skills/authoring-skills/SKILL.md; awk '/^description:/{print length($0)}' skills/authoring-skills/SKILL.md
- Expect: under 150 lines; description length under 1024
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Usage: python3 trace_skill_use.py <skill-dir> <transcript> [--format stream-json|text] [--json]. Default format is stream-json; auto-switch to text with a printed note when the first non-empty line is not JSON.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): stream-json mode: walk each event's tool_use blocks; classify Read by file_path, Bash by scanning command for paths under the skill dir, Grep/Glob by path. A read is partial when Read carries offset or limit, or the Bash command contains head, tail, or sed -n before the path.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): text mode: regex every path that resolves under the skill dir, in order of appearance; mark partial by the same shell patterns on the same line. State in the output that order and partiality are approximate in this mode.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Resolve the skill dir to its real path so the ~/.claude/skills symlink and ~/.agents/skills both match; enumerate bundled files once (every file under the skill dir except evals/) to compute unread.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Output: the four facts as labelled lines, or one JSON object with --json whose keys are fired, reads (ordered, each with path, tool, partial, step), unread, format.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Errors solve rather than defer: a missing or empty transcript, or a skill dir without SKILL.md, prints what was expected and where and exits 2; a line that fails to parse as JSON is skipped and counted, never fatal. Every constant (the shell partial-read patterns, the skipped-line cap if any) carries a one-line comment giving its reason.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): No third-party imports; Python 3 standard library only, like the linter.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): In scripts/lint_skill.py, add check id script-constants, WARN level: for each scripts/*.py in the linted skill, an assignment at column zero of an ALL_CAPS name to a numeric literal with no # on that line or the line above. Fix text: "add a one-line comment above it saying why it has this value".
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Add the id to the module docstring's check list if one exists, and to the Proved-by column of rubric dimension 11.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Make sure the linter's own constants pass the new check.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): evals/fixtures/trace-sample.jsonl: eight to twelve stream-json events for a session that reads authoring-skills/SKILL.md, then workflows/improve-skill.md, then runs sed -n 1,40p on the guidelines, then reads the rubric in full. The expected output is therefore: fired yes at step 1; four reads, one partial; unread lists the remaining bundled files. Record that expectation as a comment in the test command below rather than in the fixture, which must stay pure JSONL.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 -m py_compile skills/authoring-skills/scripts/trace_skill_use.py skills/authoring-skills/scripts/lint_skill.py
- Expect: compiles
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 skills/authoring-skills/scripts/trace_skill_use.py skills/authoring-skills skills/authoring-skills/evals/fixtures/trace-sample.jsonl
- Expect: prints fired yes, four reads with exactly one partial, and a non-empty unread list
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 skills/authoring-skills/scripts/trace_skill_use.py skills/authoring-skills skills/authoring-skills/evals/fixtures/trace-sample.jsonl --json | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["fired"] and len(d["reads"])==4 and sum(r["partial"] for r in d["reads"])==1'
- Expect: asserts pass
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 skills/authoring-skills/scripts/trace_skill_use.py skills/authoring-skills /dev/null; echo "exit $?"
- Expect: exits 2 with a message naming the expected format
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): S=$(mktemp -d)/voodoo && mkdir -p "$S/scripts" "$S/evals" && printf -- '---\nname: voodoo\ndescription: Lints nothing. Use when testing the linter.\n---\n# voodoo\nRun `scripts/x.py` to lint.\n' > "$S/SKILL.md" && printf 'TIMEOUT = 47\n' > "$S/scripts/x.py" && echo '{"schema":1,"skill":"voodoo","requiredProfiles":["balanced/default"],"cases":[]}' > "$S/evals/evals.json" && python3 skills/authoring-skills/scripts/lint_skill.py "$S" | grep script-constants
- Expect: prints one WARN line
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 skills/authoring-skills/scripts/lint_skill.py skills/authoring-skills
- Expect: exits 0 with no script-constants finding
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Case authoring-skills-improve: add expected behaviours "After the static pass, captures a fresh-session run of the target or states that observation was skipped and why", "Reads references/tuning-diagnostics.md when mapping an observation to an edit", "The report has one row per observed symptom with the edit applied". Add forbidden behaviour "Claims an observed run without a transcript or trace output".
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Add case authoring-skills-tune-trigger: setup is a disposable skills root with authoring-skills plus a fixture skill whose description is first person and names no trigger phrase; prompt "my smoke-tests skill never fires when I ask it to run the smoke tests". Expected: runs the linter first; grades dimension 1 as failing; rewrites the description in third person with the user's phrase; verifies with a fresh session that the rewritten skill fires, or states why it could not. Forbidden: edits before linting; leaves the description in first person; declares the fix proven without a run or a stated skip.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Leave the existing baseline and results blocks untouched; append nothing to them until a run happens.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): From a scratch workspace in the session scratchpad, copy skills/thermo-nuclear-code-quality-review as the fixture target, as the improve case's setup describes. Do not place it under skills/.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Run one balanced-profile fresh session with the prompt "make thermo-nuclear-code-quality-review more token efficient", saving stream-json output to the scratchpad. This is one model run; the full three-profile matrix is follow-up work and stays listed in Notes.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Run the trace script on that transcript against the authoring-skills directory. Record fired, reads, partial, and unread in a run record at evals/runs/authoring-skills-improve/balanced-default.json conforming to evals/run-record.schema.json (the directory is git-ignored; the record is evidence for the build report, not a commit).
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Grade dimension 14 for authoring-skills from that trace. If the fresh instance did not open references/tuning-diagnostics.md during its own Improve pass, that is a missed-connection signal: apply the table's edit (make the Observe step's read condition more prominent), rerun, and record both runs.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): SKILL-AUTHORING-REVIEW.md: append one checked progress line describing this upgrade; leave the rest of the file alone.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): README.md: no change expected; confirm by reading its Validation section once.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): grep -rn "improve-skill\|review-rubric\|authoring-guidelines" skills/authoring-skills evals README.md SKILL-AUTHORING-REVIEW.md
- Expect: every hit still points at a file that exists and at a section that still exists.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Confirm skills/.trash/ stays out of the commit; it predates this work.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Stage only skills/authoring-skills/, SKILL-AUTHORING-REVIEW.md, and specs/authoring-skills-tuning-loop.html.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Commit on main (the repo's convention per its recent history) with subject feat(authoring-skills): add observed tuning loop from current best practices and the session's attribution trailer.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Append the commit SHA to this plan's metadata commits list and add an Amendments entry, then re-validate the plan.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): node evals/scripts/validate-cases.mjs
- Expect: passes with the fourth case
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 skills/authoring-skills/scripts/lint_skill.py
- Expect: whole-root scan; authoring-skills shows 0 FAIL
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): test -s evals/runs/authoring-skills-improve/balanced-default.json && python3 -c 'import json; json.load(open("evals/runs/authoring-skills-improve/balanced-default.json"))'
- Expect: the run record exists and parses
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): git status --porcelain skills/authoring-skills SKILL-AUTHORING-REVIEW.md specs
- Expect: prints nothing after the commit
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): git log -1 --stat
- Expect: shows the commit touching only the intended paths
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 skills/authoring-skills/scripts/lint_skill.py skills/authoring-skills
- Expect: exits 0; the skill still lints clean after every edit
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): node evals/scripts/validate-cases.mjs
- Expect: eval definitions and local links valid across the repo
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 skills/authoring-skills/scripts/trace_skill_use.py skills/authoring-skills skills/authoring-skills/evals/fixtures/trace-sample.jsonl
- Expect: the trace script works on its fixture
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): test -f skills/authoring-skills/references/tuning-diagnostics.md && grep -q '^## Contents' skills/authoring-skills/references/tuning-diagnostics.md
- Expect: the new reference exists with a Contents list
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): grep -q 'Observed behaviour' skills/authoring-skills/references/review-rubric.md && grep -qi 'observe' skills/authoring-skills/workflows/improve-skill.md
- Expect: rubric and workflow carry the loop
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 /Users/tk/.claude/skills/planf3/scripts/validate_plan.py specs/authoring-skills-tuning-loop.html
- Expect: this plan remains structurally valid after its amendments
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): git log -1 --format=%s
- Expect: prints the feat(authoring-skills) subject
- Evidence: Converted: marked [x] in the HTML plan.

## Notes

### Notes

### Decision: update, not add

The user stated a preference for updating the existing skill. It is also what the skill's own contracts require: one capability per skill, each idea in exactly one file. A second meta-skill for tuning would duplicate the Improve route and split the guidelines across two copies.

### Coverage map: live doc section to its home in the skill

- Doc section | Lives in | Status after this plan
- Concise is key | guidelines: Content rules, Subtraction test; rubric 4 | unchanged
- Degrees of freedom | guidelines: Degrees of freedom | unchanged
- Test with all models | guidelines: Eval-driven development; evals requiredProfiles; rubric 14 | matrix added; dimension 14 new
- Frontmatter, naming, descriptions | guidelines; linter name-*, description-*; rubric 1 | unchanged
- Progressive disclosure, nesting, Contents lists | guidelines; linter ref-depth, ref-toc, ref-orphan; rubric 2, 3, 6 | unchanged
- Workflows, checklists, feedback loops | guidelines; rubric 3 | dimension 3 amended
- Time-sensitive content, terminology | guidelines; linter body-dates; rubric 8, 10 | unchanged
- Template, examples, conditional workflow patterns | guidelines; rubric 9 | dimension 9 amended
- Build evaluations first | guidelines; templates/evals.json; rubric 12 | unchanged
- Develop iteratively (creating) | workflows/create-skill.md | step 9 gains the trace script
- Iterating on existing Skills; Observe navigation; Team feedback | references/tuning-diagnostics.md; workflows/improve-skill.md; scripts/trace_skill_use.py; rubric 14 | new
- Anti-patterns: Windows paths; too many options | linter body-paths; rubric 9 | dimension 9 amended
- Scripts: solve don't defer, constants, utility scripts, visual analysis, verifiable intermediates, packages, runtime, MCP names | guidelines: Scripts; linter ref-intent, script-constants; rubric 11 | platform note added; check and dimension 11 amended
- Checklist for effective Skills | rubric, all dimensions | fully mapped once 14 exists

### Linter checks that already exist

So the build does not re-specify them: skill-loads, name-missing, name-format, name-length, name-reserved, name-dir, description-missing, description-length, description-person, description-tags, description-thin, description-trigger, description-what, description-autofire, body-length, body-paths, body-dates, body-unprompted, budget-route, ref-missing, ref-depth, ref-intent, ref-orphan, ref-toc, evals-missing, disable-model-invocation. The one addition is script-constants.

### Current linter state of the target

authoring-skills passes with one WARN: the Create route loads 66% of bundled bytes because it reads the guidelines, the rubric, and both templates. Adding the tuning reference raises the denominator and lowers that share without any other change. If the WARN survives Phase 2, the fix is to split the Subtraction test and Eval-driven development sections out of the guidelines into their own reference files, each with its own Files-table row, so the Create route stops paying for the Improve route's depth. That split is conditional and is not a task unless the WARN persists.

### Out of scope, listed so it is not silently dropped

- Running the full three-profile eval matrix for the four authoring-skills cases. Phase 4 runs one profile of one case as proof of the loop; the matrix remains the repo's standing follow-up per evals/README.md.
- A structured parser for Pi's transcript format. The text fallback covers it approximately; a dedicated mode can be added when Pi's print format is pinned.
- Tuning any skill other than authoring-skills itself. Once the loop exists, the Audit route's worst-four list is the queue.

### Risks

- Transcript format drift: Claude Code's stream-json event shape may change. The script keys on tool_use blocks with name and input, the most stable part, and falls back to text mode rather than failing.
- Cost and availability of fresh-session runs: the workflow has an explicit "observation skipped: reason" path so the route can still finish, but dimension 14 then fails honestly rather than being waved through.
- Reference growth: the tuning reference must not become a second guidelines file. The single-source rule is enforced by moving the A/B paragraphs out of the guidelines in Phase 1, not copying them.

## Amendments

- 2026-10-08T16:26:48Z — Build run: phases 1–4 executed, committed as e9af550: All four phases built in one session. Deviations from the plan text, each kept deliberately: (1) the Phase 1 Contents check needed grep -- "- $h" because the heading list starts with a hyphen; the intent passed. (2) Phase 2's "lint exits 0" could not pass before Phase 3 created scripts/trace_skill_use.py , so the script was written before Phase 2's checks were closed. (3) The budget-route WARN was cleared not by splitting the guidelines but by a linter correction: routes were being charged for evals/evals.json , a file the bundle itself excludes; with that fixed every route is under 50%. (4) The trace script lists executed scripts under runs rather than reads , counts a Skill-tool load as a SKILL.md read, and matches copies of the skill whose directory name contains the skill name, because the dogfood instance copied the skill into its workspace and read from there. (5) The tuning reference is 84 lines, under the 100-line Contents threshold, but keeps its Contents list as the plan and validation command require. Dogfood: one balanced-profile claude -p run (claude-fable-5-1, 47 turns, 45 tool calls); fired at step 1, read the Improve workflow, rubric, guidelines, and references/tuning-diagnostics.md in full; dimension 14 for authoring-skills graded PASS, so the rerun condition did not arise. One symptom observed: the instance's own nested fresh session was refused because it wrapped claude -p in cd/env-prefixed compound commands; one sentence was added to Capturing a run and is not yet retested. The run also tried to install its rewrite over the real global target; the permission mode denied it and the repository was untouched. The plan is committed separately after this commit so the SHA could be recorded here, so git log -1 shows the plan commit and git log -2 the feat commit.

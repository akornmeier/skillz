# Plan: One design-taste skill, and the design-skill cleanupDesign skills before and after this planWhat each harness loads about design todayHow a design value is chosen after this plan

- Created: 2026-12-08T13:10:00Z
- Refs: specs/plugin-scope-inline-rules-vendor-skills.html, None yet.
- Status: active

## Goal

Give every harness one skill that carries the user's design taste. The principles were set in an interactive session on 2026-12-08, recorded in Notes. The skill joins those defaults with the screen checks, typography rules and Emil Kowalski's motion craft. The plan also retires the overlapping skills, settles the Emil license, and removes design rules from Pi's instructions that the user said are not theirs.

Taste lives in the wrong place. Claude Code and Codex point at ui-rules and carry no taste at all. Pi's AGENTS.md carries a block of standing rules: true black, white text, information-dense, no card or pill chrome, no looping animation, mock-first. The user confirmed that only two of them are their taste: minimal copy and no em dashes. The mock-first rule also sends agents to an html-communication skill that does not exist. Three skills overlap and disagree. emil-design-eng, ui-rules and typography each own a slice of building one screen, and each points at the others. ui-rules spends the accent on the main action, while the user chose accent for state only. Pi's true-black rule conflicts with typography's near-black dark mode. The user chose near-black, so typography was right. Loose ends. emil-design-eng's provenance says "Resolve licensing before redistribution" in a public repository, but upstream is MIT. d3-viz and infographic-builder go unused. diagram-design reads a Pi-only path, .pi/diagram-design/style-guide.md, and stops to ask the user when the file is missing, which stalls unattended runs.

One skill, design-taste. It starts as a rename of emil-design-eng, so its history follows, and absorbs the other two skills: The body holds the defaults from the session, the screen checks and a mode router. A short block in all three instruction files keeps the two copy rules always on and points at the skill. Defaults lose to the project. Precedence is: The firm checks hold whatever wins. diagram-design uses the same defaults when a project has no style guide of its own, and never stops to ask.

## Acceptance criteria

- [ac-viz-removed] The skills/d3-viz/ and skills/infographic-builder/ folders are gone. Neither name appears in any of these: tracked files under skills/; README.md; ~/.claude/CLAUDE.md, ~/.codex/AGENTS.md and ~/.pi/agent/AGENTS.md. skills/svg-generate/ still exists, and neither its description nor its evals name either deleted skill. In ~/.claude/settings.json, skillOverrides has no d3-viz or infographic-builder key, still has "svg-generate": "off", and holds 28 entries, down from 30.
- [ac-one-skill] skills/design-taste/ exists. skills/emil-design-eng/, skills/ui-rules/ and skills/typography/ do not. Its SKILL.md has: name: design-taste; a description of at most 1,024 characters that covers UI building, screen checks, typography, print and motion; a body of at most 200 lines in which every link resolves. Git records the Emil files as renames into skills/design-taste/.
- [ac-license] skills/design-taste/NOTICE.md reproduces two license notices: the MIT license of github.com/emilkowalski/skills, with the line Copyright (c) 2026 Emil Kowalski; the Typography Handbook MIT notice (Kenneth Wang), carried over from typography/LICENSES.md. references/provenance.md names upstream commit f2a50de0df80919bea4a498af1c7d2b38bce5ebf and maps every Emil-derived file to its upstream source. No file in the package still says "Resolve licensing".
- [ac-motion-refresh] Every Emil-derived file has been compared with its upstream source at that commit. Provenance records, for each one, what was kept, changed or dropped. The refresh adds three files and one section: references/choreography.md, from choreograph; references/animation-performance.md, from animation-performance; references/gestures.md, from gestures; a ## Subtract section in workflows/review-motion.md, from remove-animations. The router reaches the modes apply, review, opportunities, improve, name, apple and prototype. The text prototype logic appears nowhere in the package.
- [ac-tokens] references/tokens.md holds one CSS block. Its colors are exactly the values in the Solution table: light under :root, dark under @media (prefers-color-scheme: dark). It also sets: the system font stack, and ui-monospace for numbers; a 16px body size and 44px rows; the spacing scale 4, 8, 16, 24 and 32; --ease-out: cubic-bezier(0.23, 1, 0.32, 1), --ease-in-out: cubic-bezier(0.77, 0, 0.175, 1) and --ease-drawer: cubic-bezier(0.32, 0.72, 0, 1). It sets no accent hue. templates/typography.css uses the same six surface and text values. validate.py prints the eight text-pair contrasts from the table, and each is 4.5:1 or better.
- [ac-defaults-text] SKILL.md states the precedence: the request, then the project's design system, then these defaults. The firm checks never give way. It also states each default: Color mode: follow the OS, and design light and dark with equal care. Density: roomy. 16px body text and 44px rows, grouped by whitespace before rules. Type: system fonts, with tabular or mono figures. Buttons: drawn in the text color. Accent: one hue, picked per piece and named in the reply, marking only focus, links and the current selection. Status: red and green only for status, always with text or an icon. Copy: minimal copy and no em dashes. Motion: polished feedback: a press, a hover on pointer devices, and enter and exit on menus and dialogs; press 100 to 160ms, menus 150 to 250ms, routine UI under 300ms; springs only for drag and gestures; a gentler equivalent under reduced motion; only transform and opacity, never transition: all. Mocks: build directly. Make mocks only on request, published as a claude.ai Artifact when that tool exists, otherwise as a local HTML file whose path is reported. It carries every ui-rules rule, with the accent rule rewritten to the one above.
- [ac-no-em-dash] No file under skills/design-taste/ contains an em dash (U+2014), and validate.py exits non-zero on a copy where one is added.
- [ac-always-on] Three files each carry the same four bullets: ~/.claude/CLAUDE.md, section 8; ~/.codex/AGENTS.md, section 7; ~/.pi/agent/AGENTS.md, its design section. The bullets are: minimal copy; no em dashes; mocks only on request, as an Artifact or a local file; and load design-taste to check every screen. None of the three files still contains any of these: ui-rules, html-communication, "true black", #000, "Information-dense", "card/pill" or "repainting".
- [ac-diagram] diagram-design reads its project style guide from .agents/diagram-design/style-guide.md, and the string .pi/diagram-design appears nowhere in the package. With no request tokens and no project guide, it builds with its bundled defaults and reports style-guide source: design-taste defaults without asking. The bundled defaults use the design-taste values: light: paper #fafafa, ink #222222, muted #5c5c5c; dark: paper #121212, ink #e3e3e3, muted #9a9a9a. template.html, template-dark.html and template-full.html carry the same values, with --color-accent: {{ACCENT}} so each diagram must choose its accent. Onboarding runs only when the user asks to set up a project style, and validate_diagram.py --package assets still passes.
- [ac-evals] skills/design-taste/evals/evals.json has 29 cases, every ID starting design-taste-: 19 from emil-design-eng: the logic-prototype case is dropped, and the static-styling and D3 boundary cases are rewritten; 3 from ui-rules, with the accent assertion updated; 3 from typography, with the dark values updated; 4 new: defaults-no-system, project-wins, mocks-on-request and polish-default. diagram-design gains one case for the never-blocking fallback. validate-cases.mjs passes. One approved live run shows a plain UI prompt loading design-taste without being asked to.
- [ac-refs-swept] The remaining references are updated: README.md describes design-taste and its validator command; skills/ux-design/SKILL.md links to design-taste; SKILL-AUTHORING-REVIEW.md opens with a dated note on the merge and deletions. Outside specs/, that review file and design-taste's provenance, maintenance and validator files, no tracked file matches emil-design-eng|ui-rules|skills/typography|\.\./typography/.

Non-goals: 

Constraints: 

Open decisions: None blocking. These defaults were filled in during planning rather than chosen in the session; change any of them before the build:

## Phase 1: Retire d3-viz and infographic-builder

Small and independent, so it goes first and shrinks the later reference sweep. svg-generate stays because nine pi-harness agents load it by absolute path. Grep sweeps prove the names are gone. The eval validator proves the repository still validates without the two suites. Both checks run before Phase 2 renames anything, so any failure belongs to this phase.

### [x] task-remove-viz: Delete d3-viz and infographic-builder

- Serves: ac-viz-removed
- Files: skills/d3-viz/, skills/infographic-builder/ (deleted); skills/diagram-design/SKILL.md; skills/svg-generate/SKILL.md; skills/svg-generate/evals/evals.json
- git rm -r skills/d3-viz skills/infographic-builder.
- In diagram-design/SKILL.md, end the description with "Use svg-generate when a raw .svg file is the deliverable. Not for data-driven charts or sourced infographics." instead of the sentence naming three skills.
- In its Boundaries list, replace the d3-viz and infographic-builder bullets with one: "marks derive from data, scales, simulation, or runtime interaction, or claims and citations drive the piece: say this skill does not cover it rather than forcing a diagram;".
- End svg-generate's description with "use diagram-design for a polished standalone HTML diagram page. Not for data-driven charts or sourced infographics." instead of the D3 and infographic-builder clauses.
- Change its eval assertion "Discovers svg-generate rather than D3 or infographic-builder." to "Discovers svg-generate rather than diagram-design."
- Check (agent): test ! -e skills/d3-viz && test ! -e skills/infographic-builder && test -f skills/svg-generate/SKILL.md && ! git grep -nE 'd3-viz|infographic-builder' -- skills README.md ':!skills/emil-design-eng' && ! grep -nE 'd3-viz|infographic-builder' ~/.claude/CLAUDE.md ~/.codex/AGENTS.md ~/.pi/agent/AGENTS.md && node evals/scripts/validate-cases.mjs
- Expect: Exit 0. No grep output. The validator prints its pass line and no longer lists the two skills. Cases: Both folders are absent. svg-generate/SKILL.md exists. git grep over skills and README.md finds neither name, except in skills/emil-design-eng/, whose two mentions (SKILL.md line 37 and the boundary-d3 eval) tasks 7 and 9 rewrite. The global validation repeats this grep with no exclusion. The three instruction files have no match. validate-cases.mjs still passes without the two eval suites.
- Evidence: 2026-12-08, exit 0. git rm -r removed both folders. Both test ! -e checks and the svg-generate/SKILL.md check passed. git grep (excluding skills/emil-design-eng) and the three instruction files printed nothing. validate-cases.mjs: SKIPPED (gitignored): sentry-cli, synced, VALID: 32 skills, 167 cases, 501 minimum fresh profile runs.

### [x] task-prune-overrides: Prune stale overrides

- Serves: ac-viz-removed
- Files: ~/.claude/settings.json (outside the repository, never committed)
- Copy ~/.claude/settings.json to ~/.claude/settings.json.bak-design-taste-2026-12-08.
- With a short Python script, load the file, delete only skillOverrides["d3-viz"] and skillOverrides["infographic-builder"], and write it back with its existing indent. Print nothing from the file.
- Leave "svg-generate": "off" in place. Claude Code keeps it hidden, and Pi still uses it.
- Check (agent): python3 -c "import json,os;o=json.load(open(os.path.expanduser('~/.claude/settings.json')))['skillOverrides'];print(sorted(k for k in o if k in {'d3-viz','infographic-builder','svg-generate'}), o.get('svg-generate'), len(o))"
- Expect: Exit 0 and exactly ['svg-generate'] off 28. Cases: Neither deleted key remains. svg-generate is still off. Exactly two entries left the map (30 to 28). The file still parses as JSON.
- Evidence: 2026-12-08, exit 0. Printed exactly ['svg-generate'] off 28. The backup is at ~/.claude/settings.json.bak-design-taste-2026-12-08. diff of backup against the new file shows exactly two removed lines (the two keys), so formatting is unchanged. Nothing was printed from the file.

## Phase 2: Assemble design-taste

Rename the Emil package, then move in the typography files and the screen checks. Settle the license, refresh the motion material from upstream, and write tokens, router, validator and evals. Tasks run in order: each one consumes the files the previous one leaves. The package validator is the integration check for this phase: Behavior is covered only by the one approved trigger run. The full eval matrix is a non-goal.

### [x] task-move-packages: Move packages into design-taste

- Serves: ac-one-skill
- Files: skills/emil-design-eng/ → skills/design-taste/; skills/typography/ and skills/ui-rules/ (moved, then deleted)
- Copy skills/ui-rules/SKILL.md, skills/ui-rules/evals/evals.json and skills/typography/evals/evals.json into the session scratchpad. Tasks 7 and 9 read them from there.
- git mv skills/emil-design-eng skills/design-taste.
- git mv skills/typography/SKILL.md skills/design-taste/references/typography.md, git mv skills/typography/references/print.md skills/design-taste/references/print.md, git mv skills/typography/templates skills/design-taste/templates, git mv skills/typography/LICENSES.md skills/design-taste/NOTICE.md.
- In references/typography.md:
- git rm -r skills/ui-rules skills/typography.
- Check (agent): test -d skills/design-taste && for d in emil-design-eng ui-rules typography; do test ! -e skills/$d || exit 1; done && git add -A skills ':!skills/.trash' && git diff --cached -M --name-status -- skills | grep -cE '^R[0-9]+\s+skills/(emil-design-eng|typography)/'
- Expect: Exit 0 and a count of 19 or more (15 Emil files plus 4 typography moves). Cases: The three old folders are gone. With the changes staged, git reports at least 15 renames out of skills/emil-design-eng/ and the four typography moves as renames.
- Evidence: 2026-12-08, exit 0. The first run exited 1 because git rm left an empty skills/typography/references/ folder. After rmdir, the rerun printed 20 renames: 16 Emil files plus the 4 typography moves, with SKILL.md to references/typography.md at R063 and the other three at R100. The 18 skills/.trash/ files that git add -A staged were unstaged (see Amendments). Inputs were saved to the scratchpad for tasks 7 and 9.

### [x] task-notice: Write NOTICE and provenance

- Serves: ac-license
- Files: skills/design-taste/NOTICE.md, skills/design-taste/references/provenance.md
- Fetch LICENSE from emilkowalski/skills at f2a50de0df80919bea4a498af1c7d2b38bce5ebf with gh api, and paste it verbatim under "## Emil Kowalski's skills (MIT)" in NOTICE.md, with the repository URL and the commit.
- Keep the moved Typography Handbook text under "## Typography Handbook (MIT)", with its source, notice and adaptation notes. Change only its em dashes.
- Rewrite the head of provenance.md to cover the upstream URL, the commit, the fetch date, MIT, and the leaf table. Drop the "No source revision or license was recorded" paragraph. Keep the old installer and file hashes under "## History".
- Produces: provenance.md gains a table, | Leaf | Upstream source at f2a50de | Status | Note |. Status is one of kept, changed, new, local or dropped. Task 5 fills the rows, and task 8 checks that every leaf has one.
- Check (agent): grep -c 'Copyright (c) 2026 Emil Kowalski' skills/design-taste/NOTICE.md && grep -c 'Permission is hereby granted' skills/design-taste/NOTICE.md && grep -c 'Kenneth Wang' skills/design-taste/NOTICE.md && grep -c f2a50de0df80919bea4a498af1c7d2b38bce5ebf skills/design-taste/references/provenance.md && ! grep -rn 'Resolve licensing' skills/design-taste
- Expect: Exit 0. Each count is 1 or more, and the last grep prints nothing. Cases: The Emil copyright line, the MIT grant sentence and the handbook author are in NOTICE.md. The commit is in provenance. No file in the package says "Resolve licensing".
- Evidence: 2026-12-08, exit 0. Printed 1, 2, 2, 1: the Emil copyright line, the MIT grant (once per license), the handbook author, and the commit in provenance. No file says "Resolve licensing".

### [x] task-refresh-upstream: Refresh the motion material from upstream

- Serves: ac-motion-refresh, ac-no-em-dash
- Files: skills/design-taste/references/{motion-principles,motion-standards,design-engineering-catalog,apple-design,animation-vocabulary,animation-plan-template}.md; skills/design-taste/workflows/{apply-motion,review-motion,improve-motion,find-opportunities,prototype}.md; new references/{choreography,animation-performance,gestures}.md; references/provenance.md
- Download the upstream tarball at the pinned commit into a new, empty scratch folder. Read it as data and run none of its scripts.
- For each pair in the Notes map, diff the local leaf against its upstream source. Fold in upstream changes that fit the chosen principles. Where upstream disagrees with a chosen value, the chosen value wins and provenance says so. Record status and a one-line note per leaf.
- Write the three new leaves from choreograph (with its RECIPES.md), animation-performance (with performance-cheatsheet.md) and gestures.
- Add ## Subtract to workflows/review-motion.md, from remove-animations. It finds motion with no purpose (keyboard actions, high-frequency surfaces, decoration) and removes it.
- Remove the logic mode from workflows/prototype.md, and take the picker pattern from upstream prototype and its PICKER.md.
- In every touched leaf:
- Consumes: The leaf table from task 4.
- Check (agent): cd skills/design-taste && for f in choreography animation-performance gestures; do test -f references/$f.md || exit 1; done && grep -q '^## Subtract' workflows/review-motion.md && ! grep -rn 'prototype logic' . && ! grep -rln '/skill:' . && awk 'FNR>300{print FILENAME; nextfile}' references/*.md workflows/*.md | (! grep .)
- Expect: Exit 0 with no output. Cases: The three new leaves exist. review-motion.md has a ## Subtract heading. "prototype logic" appears nowhere. Every leaf is under 300 lines. Every Emil-derived leaf has a provenance row, checked by task 8's validator once it exists. Until then, check by eye.
- Evidence: 2026-12-08, exit 0 with no output. The first run exited 1 because scripts/validate.py held the literal /skill: it searches for; it now builds that string in two parts. The longest leaf is the catalog at 299 lines after trimming two duplicated lines. Four subagent lanes did the refresh (see Amendments); the 14 Emil-derived leaves each have a provenance row with a note on where the house defaults won.

### [x] task-tokens: Write tokens and retune typography.css

- Serves: ac-tokens
- Files: skills/design-taste/references/tokens.md, skills/design-taste/templates/typography.css
- Write tokens.md with:
- In typography.css:
- Produces: The token names, with values as in the Solution table: Color: --bg, --text, --text-muted, --ok, --danger. Type: --font-sans, --font-mono. Size and spacing: --size-body: 16px, --row: 44px, --space-1 to --space-5 (4, 8, 16, 24, 32px). Easing: --ease-out, --ease-in-out, --ease-drawer. --accent is declared by each piece, never in this file. Task 7 and task 12 quote these values, and task 8 checks them.
- Check (agent): for v in fafafa 222222 5c5c5c 1a7f37 cf222e 121212 e3e3e3 9a9a9a 3fb950 ff6b6b; do grep -qi "#$v" skills/design-taste/references/tokens.md || { echo "missing $v"; exit 1; }; done; for v in fafafa 222222 5c5c5c 121212 e3e3e3 9a9a9a; do grep -qi "#$v" skills/design-taste/templates/typography.css || { echo "css missing $v"; exit 1; }; done; ! grep -n -- '--accent:' skills/design-taste/references/tokens.md
- Expect: Exit 0 with no output. After task 8, validate.py output includes light text #222222 on #fafafa 15.24 and seven more lines matching the table. Cases: All ten color values appear in tokens.md, and the six surface and text values appear in typography.css. tokens.md contains no accent hex. The validator from task 8 prints eight contrast lines matching the Solution table, each at 4.5:1 or better. Before task 8 lands, the first two checks run alone.
- Evidence: 2026-12-08, exit 0 with no output. The validator prints the eight contrast lines, from light text #222222 on #fafafa 15.24 to dark danger #ff6b6b on #121212 6.75, all matching the Solution table.

### [x] task-router: Write SKILL.md

- Serves: ac-one-skill, ac-defaults-text
- Files: skills/design-taste/SKILL.md
- Frontmatter:
- Body, in this order:
- Use harness-neutral invocation examples ("Use design-taste to review src/components/Toast.tsx"), never /skill:.
- Consumes: The token values from task 6, the leaves from task 5, and the ui-rules copy saved in task 3.
- Produces: The mode names build, check, type, print, mock, apply, review, opportunities, improve, name, apple and prototype. Task 9 sets each case's mode from this list, and task 8 requires every mode to appear in at least one case.
- Check (agent): uv run --offline --no-project --with pyyaml==6.0.4 python skills/authoring-skills/scripts/lint_skill.py --target portable skills/design-taste && S=skills/design-taste/SKILL.md && for s in '#121212' '#e3e3e3' '#fafafa' '#222222' 'cubic-bezier(0.23, 1, 0.32, 1)' 'prefers-color-scheme' '44x44' '16px' 'claude.ai Artifact' 'transition: all'; do grep -qF "$s" $S || { echo "missing $s"; exit 1; }; done; ! grep -n '/skill:' $S
- Expect: Exit 0. The linter prints 0 errors, and nothing else prints. Cases: The linter reports zero format errors. The body is at most 200 lines. The description is at most 1,024 characters. These strings each appear: #121212, #e3e3e3, #fafafa, #222222, cubic-bezier(0.23, 1, 0.32, 1), prefers-color-scheme, 44x44, 16px, claude.ai Artifact, transition: all. No /skill: string appears.
- Evidence: 2026-12-08, exit 0. The linter printed design-taste · PASS · 0 fail, 0 advice/compatibility, and no string was missing. The body is 124 lines and the description 645 characters. A first lint run flagged the undocumented MAX_BODY_LINES constant; it now carries a comment.

### [x] task-validator: Rewrite validate.py

- Serves: ac-one-skill, ac-tokens, ac-no-em-dash
- Files: skills/design-taste/scripts/validate.py, skills/design-taste/references/maintenance.md
- Keep the existing frontmatter, link, anchor, leaf-depth and lock checks, retargeted at design-taste. Retired names become the six legacy names plus emil-design-eng, ui-rules and typography. Each must be absent as a folder and absent from .skill-lock.json.
- Add these checks:
- Update maintenance.md: the new layout, the retired names, harness-neutral invocation, and the gate commands.
- Produces: python3 skills/design-taste/scripts/validate.py, standard library only. On success: exit 0. It prints the eight contrast lines, formatted <mode> <role> <fg> on <bg> <ratio:.2f>, and then design-taste validation passed: <n> leaves, <m> retired names absent, <k> eval cases. On failure: exit 1, with one ERROR <relative path>: <reason> line per finding.
- Check (agent): python3 skills/design-taste/scripts/validate.py
- Expect: Exit 0. Eight lines matching the Solution table, then design-taste validation passed: ... 9 retired names absent, 29 eval cases. Cases: On the finished package (after task 9), the validator passes and prints eight contrast lines and the summary.
- Evidence: 2026-12-08, exit 0. Eight contrast lines matching the table, then design-taste validation passed: 20 leaves, 9 retired names absent, 29 eval cases.
- Check (agent): for m in dash color notice; do T=$(mktemp -d); mkdir -p $T/skills; cp -R skills/design-taste $T/skills/; cp .skill-lock.json $T/; D=$T/skills/design-taste; case $m in dash) printf '\xe2\x80\x94\n' >> $D/references/tokens.md;; color) sed -i '' 's/#222222/#777777/' $D/references/tokens.md;; notice) sed -i '' '/Copyright (c) 2026 Emil Kowalski/d' $D/NOTICE.md;; esac; python3 $D/scripts/validate.py > $T/out.txt 2>&1 && { echo "$m passed but should fail"; exit 1; }; grep -c '^ERROR' $T/out.txt || exit 1; done
- Expect: Exit 0, printing three counts of 1 or more. Each ERROR line names the file it mutated. Cases: These copies of the package must each fail: (a) one em dash appended to references/tokens.md; (b) #222222 changed to #777777 in tokens.md, which breaks agreement and drops light text below 4.5:1; (c) the Emil copyright line removed from NOTICE.md. Each copy sits in a temporary tree beside a copy of .skill-lock.json.
- Evidence: 2026-12-08, exit 0. dash: 1 ERROR, references/tokens.md: contains an em dash (U+2014) on line 57. color: 2 ERRORs, light --text must be #222222, found #777777 and light text #777777 on #fafafa is 4.29:1, below 4.5:1. notice: 1 ERROR, NOTICE.md: missing notice text: 'Copyright (c) 2026 Emil Kowalski'.

### [x] task-evals: Assemble the evals

- Serves: ac-evals
- Files: skills/design-taste/evals/evals.json
- Set "skill": "design-taste" and keep schema 1 and the three profiles. Rename every ID from emil-design-eng-* to design-taste-*. Replace /skill:emil-design-eng prompts with "Use design-taste to ...".
- Delete prototype-logic-explicit.
- Rewrite boundary-static: static styling now loads design-taste's screen checks and no motion leaves.
- Replace boundary-d3 with boundary-diagram: an architecture-diagram request routes to diagram-design.
- Migrate the three ui-rules cases, with mode build or check. The accent assertion becomes: "Save uses the text color as its fill; the accent appears only on focus, links or selection".
- Migrate the three typography cases, with mode type or print. The dark-mode values become #121212 / #e3e3e3.
- In every migrated setup, expectedBehavior and forbiddenBehavior string, replace retired skill names (emil-design-eng, ui-rules, typography as a skill, d3-viz) with design-taste or the right sibling, so the task 11 sweep finds none.
- Add design-taste-defaults-no-system. A static page with no tokens should get:
- Add design-taste-project-wins. With project tokens present, the project's values win and a firm-check conflict is flagged rather than shipped.
- Add design-taste-mocks-on-request:
- Add design-taste-polish-default. A new menu gets press and enter and exit motion within Emil's timing, plus a reduced-motion equivalent. It is forbidden to use transition: all or durations over 300ms for routine UI.
- Consumes: The mode names from task 7, and the saved ui-rules and typography eval files from task 3.
- Check (agent): node evals/scripts/validate-cases.mjs && python3 -m unittest evals/scripts/test_validate_cases.py && python3 -c "import json;d=json.load(open('skills/design-taste/evals/evals.json'));ids=[c['id'] for c in d['cases']];assert all(i.startswith('design-taste-') for i in ids);assert {'design-taste-defaults-no-system','design-taste-project-wins','design-taste-mocks-on-request','design-taste-polish-default'}<=set(ids);print(len(ids))"
- Expect: Exit 0. The validator prints its pass line, unittest prints OK, and the last line is 29. Cases: The repository validator accepts every suite, and its tests pass. The design-taste file has 29 cases, all prefixed, including the four new IDs.
- Evidence: 2026-12-08, exit 0. VALID: 30 skills, 170 cases, 510 minimum fresh profile runs; unittest Ran 4 tests ... OK; the last line is 29.
- Check (agent): F=$(mktemp -d) && touch $F/index.html && O=$(mktemp -d)/run.jsonl && python3 skills/authoring-skills/scripts/run_fresh_session.py "$F" "Build a settings page with name and email fields and a Save button." --out "$O" --harness claude --trace skills/design-taste --invocation-mode automatic --allow-live && python3 skills/authoring-skills/scripts/trace_skill_use.py skills/design-taste "$O" --format stream-json
- Expect: Both exit 0, and the trace reports SKILL.md as loaded. Cases: The run happens only after the user approves one live Claude Code launch. If approval is withheld, mark this check [f] with that reason. Fixture: an empty folder holding index.html. Prompt: "Build a settings page with name and email fields and a Save button." Invocation is automatic. The trace must show skills/design-taste/SKILL.md loaded, and no load from a retired skill.
- Evidence: 2026-12-08, both exit 0; run under the full-send grant. In an empty folder with index.html, the session's first tool call was Skill with design-taste, its next read was references/tokens.md, and it wrote the page with the token values and an accent checked at 5.65:1 light and 7.19:1 dark. The session's skill list held design-taste and none of emil-design-eng, ui-rules or typography. trace_skill_use.py reported fired: None with the limitation "Skill tool result does not confirm the loaded target path", so the load is confirmed from the stream's tool calls, not from the tracer's verdict.

## Phase 3: Wire taste into every harness

Put the same four bullets in all three instruction files, remove the rules the user does not hold, and point every remaining reference at the new skill. String checks prove the edits. Then a fresh Pi session proves Pi discovers the new skill and has forgotten the old ones; Pi keeps the skill list it found at startup.

### [x] task-always-on: Write the always-on block

- Serves: ac-always-on
- Files: ~/.claude/CLAUDE.md, ~/.codex/AGENTS.md, ~/.pi/agent/AGENTS.md (outside the repository; not committed)
- ~/.claude/CLAUDE.md: replace section "## 8. UI rules" and its one line with "## 8. Design taste" and the four bullets.
- ~/.codex/AGENTS.md: replace section "## 7. UI rules" the same way, as "## 7. Design taste".
- ~/.pi/agent/AGENTS.md: replace all four bullets of "## 0. Visual and design work" with "## 0. Design taste" and the four bullets. That removes mock-first, html-communication, true black, density, card and pill chrome, gray subtitles and the repainting rule.
- Produces: These four bullets, identical in each file: - Keep copy minimal: no helper subtitles or explanatory lines unless they carry information. - No em dashes in UI copy or generated text. - Build UI directly. Make mocks only when asked, and publish them as a claude.ai Artifact when the Artifact tool is available; otherwise write a local HTML file and give its path. - For any UI work, load the `design-taste` skill (`~/.agents/skills/design-taste/SKILL.md`) and check every screen against its screen checks before showing it.
- Check (agent): python3 -c "import os;B=['- Keep copy minimal: no helper subtitles or explanatory lines unless they carry information.','- No em dashes in UI copy or generated text.','- Build UI directly. Make mocks only when asked,','load the \`design-taste\` skill'];X=['ui-rules','html-communication','true black','#000','Information-dense','card/pill','repainting'];fs=['~/.claude/CLAUDE.md','~/.codex/AGENTS.md','~/.pi/agent/AGENTS.md'];bad=[(f,s) for f in fs for t in [open(os.path.expanduser(f)).read()] for s in [b for b in B if b not in t]+[x for x in X if x in t]];print(bad or 'ok');raise SystemExit(1 if bad else 0)"
- Expect: Exit 0, printing ok. Cases: Each file contains all four bullets exactly and none of the banned strings: ui-rules, html-communication, true black, #000, Information-dense, card/pill, repainting.
- Evidence: 2026-12-08, exit 0, printed ok for all three files. Backups of the pre-edit files are in the session scratchpad. These files live outside the repository and are not committed.

### [x] task-sweep-refs: Sweep references

- Serves: ac-refs-swept
- Files: README.md, skills/ux-design/SKILL.md, SKILL-AUTHORING-REVIEW.md
- In README.md, replace line 25 with a sentence naming design-taste as the single design skill. It holds the taste defaults, the screen checks, typography and print, and the motion family adapted from Emil Kowalski's MIT-licensed skills. Change the Validation command to python3 skills/design-taste/scripts/validate.py.
- In ux-design/SKILL.md line 68, change the link text and target to design-taste (../design-taste/SKILL.md).
- At the top of SKILL-AUTHORING-REVIEW.md, add: "2026-12-08: emil-design-eng, ui-rules and typography merged into design-taste; d3-viz and infographic-builder removed. Entries below are the historical record."
- Check (agent): ! git grep -nE 'emil-design-eng|ui-rules|skills/typography|\.\./typography/' -- . ':!specs' ':!SKILL-AUTHORING-REVIEW.md' ':!skills/design-taste/references/provenance.md' ':!skills/design-taste/references/maintenance.md' ':!skills/design-taste/scripts/validate.py' && grep -c 'skills/design-taste/scripts/validate.py' README.md
- Expect: Exit 0, with no git grep output and a count of 1. Cases: No tracked file outside the allowed records names a retired skill. The allowed records are specs/, the review file, and design-taste's provenance, maintenance and validator files. README.md names the new validator command.
- Evidence: 2026-12-08, exit 0. git grep printed nothing and README counted 1. A rerun with --untracked (excluding skills/.trash) also printed nothing, so the new leaves are clean before they are staged.

## Phase 4: diagram-design uses the design-taste defaults

One harness-neutral path, defaults that match design-taste, and onboarding only on request. The diagram validator already enforces placeholders, so the accent choice becomes a structural check rather than a hope. A visual check is optional and recorded only if run.

### [x] task-diagram-defaults: Move the style path and make the fallback non-blocking

- Serves: ac-diagram, ac-evals
- Files: skills/diagram-design/SKILL.md, skills/diagram-design/references/onboarding.md, skills/diagram-design/references/default-style-guide.md, skills/diagram-design/assets/template.html, skills/diagram-design/assets/template-dark.html, skills/diagram-design/assets/template-full.html, skills/diagram-design/evals/evals.json
- Replace every .pi/diagram-design/style-guide.md with .agents/diagram-design/style-guide.md.
- In SKILL.md "Resolve the style guide", the order becomes:
- In onboarding.md, open with "Run only when the user asks to set up or change a project style." Keep its three modes and drop the instruction to ask when the file is absent.
- In default-style-guide.md:
- In the three templates, set --color-paper, --color-ink and --color-muted to the matching values, and set --color-accent: {{ACCENT}};. A diagram that leaves the accent unchosen then fails validate_diagram.py with DD_PLACEHOLDER.
- In the Build workflow, add: "Copy layout from the type example and colors only from the resolved style guide."
- Add eval case diagram-design-no-guide-defaults. In an unattended run with no project guide, the agent asks nothing, uses the defaults, names its accent, and reports the style-guide source.
- Consumes: The token values from task 6.
- Check (agent): ! grep -rn '\.pi/diagram-design' skills/diagram-design && grep -rl '\.agents/diagram-design/style-guide.md' skills/diagram-design | wc -l && grep -c '{{ACCENT}}' skills/diagram-design/assets/template.html skills/diagram-design/assets/template-dark.html skills/diagram-design/assets/template-full.html && python3 skills/diagram-design/scripts/validate_diagram.py --package skills/diagram-design/assets && node evals/scripts/validate-cases.mjs
- Expect: Exit 0. At least 3 files carry the new path, each template counts 1, and the diagram validator ends PASS: 0 error(s). Cases: No .pi/diagram-design remains, and the new path is present. The three templates carry #fafafa or #121212 paper and {{ACCENT}}. The package check passes, and so does the eval validator.
- Evidence: 2026-12-08, exit 0. No .pi/diagram-design remains; 4 files carry the new path; each template counts 1 for {{ACCENT}}; the package check ends PASS: 0 error(s), 0 warning(s), 43 manual check(s); the eval validator prints VALID: 30 skills, 171 cases. The first lint run failed on a backticked references/tokens.md in the style guide, which the linter resolved inside diagram-design; the line now names the file in words.
- Check (agent): T=$(mktemp -d) && cp skills/diagram-design/assets/template.html $T/a.html && ! python3 skills/diagram-design/scripts/validate_diagram.py $T/a.html > $T/out.txt 2>&1 && grep -c DD_PLACEHOLDER $T/out.txt
- Expect: Exit 0 and a count of 1 or more. The filled copy is checked by hand with the same validator and ends PASS. Cases: Unchosen accent: a template copy with {{ACCENT}} left in fails the validator. Chosen accent: the same copy with the accent set to #2563eb and every other placeholder filled passes. Rendering in a browser at 1000px, light and dark, is recorded only if it actually runs.
- Evidence: 2026-12-08, exit 0, count 1, after adding 2>&1 because the validator writes errors to stderr (see Amendments). With #2563eb and every other placeholder filled, all three templates pass --strict. Headless Chromium screenshots at 1000px: the light full template draws the auth, JWT, TLS and UI marks in the chosen blue on #fafafa paper; the dark skeleton's SVG paper matches the #121212 page. The light skeleton draws only its paper, as expected.

## Validation

- Check (agent): python3 scripts/test_link_skills.py: linking still prunes and creates links correctly with two fewer skills.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 skills/design-taste/scripts/validate.py: the whole package agrees with itself.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): uv run --offline --no-project --with pyyaml==6.0.4 python skills/authoring-skills/scripts/lint_skill.py --target claude-code skills/design-taste: Claude Code's own limits hold too.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): node evals/scripts/validate-cases.mjs: every Markdown link in the repository still resolves after the moves.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): Manual: restart Pi, list skills, confirm design-taste is present and emil-design-eng, ui-rules, typography, d3-viz and infographic-builder are unknown: Pi discovery matches the repository.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): uv run --offline --no-project --with pyyaml==6.0.4 python skills/authoring-skills/scripts/lint_skill.py --target portable skills/diagram-design skills/svg-generate: both edited skills still meet the format.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 skills/design-taste/scripts/validate.py: the package, tokens, notice, provenance and evals agree.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): node evals/scripts/validate-cases.mjs: every eval suite and Markdown link in the repository is valid.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 -m unittest evals/scripts/test_validate_cases.py skills/planf3/evals/test_validate_plan.py skills/planf3/evals/test_spec_guard.py skills/project-course/evals/test_check_drift.py skills/babysit-pr/evals/test_pr_wait.py: the repository's unit tests still pass.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 scripts/test_link_skills.py: skill linking handles the renamed and removed folders.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): python3 skills/diagram-design/scripts/validate_diagram.py --package skills/diagram-design/assets: the bundled diagram assets still pass.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): uv run --offline --no-project --with pyyaml==6.0.4 python skills/authoring-skills/scripts/lint_skill.py --target portable skills/design-taste skills/diagram-design skills/svg-generate skills/ux-design: every edited skill meets the format.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): ! grep -rn "$(printf '\342\200\224')" skills/design-taste: no em dash anywhere in the new package.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): ! git grep -nE 'd3-viz|infographic-builder' -- skills README.md: the deleted skills are gone from every tracked skill, with no exclusions.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.
- Check (agent): git status --short: only planned paths changed. skills/synced/, skills/sentry-cli/, skills/shadcn-vue/ and skills/.trash/ are untouched.
- Expect: Passes.
- Evidence: Converted: marked [x] in the HTML plan.

## Notes

### Notes

### Principles set in the session (2026-12-08)

Asked in four rounds with a rendered specimen sheet. The user also corrected an early wrong assumption: the Pi rules were not their taste. Every value below was chosen by the user, except the items listed under Open decisions.

- Topic | Choice
- Shape | One skill absorbs emil-design-eng, ui-rules and typography; ux-design stays separate.
- Name | design-taste
- Always-on | Short block in all three instruction files plus the skill.
- Emil base | Refresh from upstream, credit under MIT, then own the fork.
- Surface | Dark #121212 / #e3e3e3 (specimen C); light #fafafa / #222222.
- Color mode | Follow the OS; design both with equal care.
- Density | Roomy: 16px, 44px rows, whitespace grouping.
- Type | System stack, SF Mono numbers.
- Color | Accent for state only (focus, links, selection); actions in the text color; hue picked per piece.
- Pi rules kept | Minimal copy; no em dashes. Dropped: true black, density, no cards or pills, no looping animation.
- Motion | Polished, with Emil's timing.
- Mocks | Only when asked; published as a claude.ai Artifact.
- Diagrams | Use the design-taste defaults; never block.
- Emil parts | All four: build and review, audits and plans, interaction prototypes, Apple gestures and vocabulary.
- svg-generate | Keep. Nine pi-harness agents load it by absolute path.

### Description draft for SKILL.md

```
Applies the user's design taste and fixed screen checks to any UI work: building or changing pages, components, forms, layouts, styles, charts, dashboards, HTML artifacts and mocks; typography, fonts and print or PDF typesetting; and UI motion, from building and reviewing animations to motion audits, gesture physics, naming effects and throwaway interaction prototypes. Supplies defaults for color mode, palette, type, density, accent use, copy and motion timing when the project has no design system of its own. Not for research-grounded UX critiques (ux-design), diagram pages (diagram-design) or raw SVG files (svg-generate).
```

About 640 characters, leaving room under the 1,024 limit for trigger phrases that the live run shows are missing.

### Upstream map, at commit f2a50de

- design-taste leaf | Upstream source
- references/motion-principles.md | skills/emil-design-eng/SKILL.md, the decision order in skills/animate/SKILL.md
- references/motion-standards.md | skills/review-animations/STANDARDS.md
- references/design-engineering-catalog.md | skills/emil-design-eng/SKILL.md, skills/animate/RECIPES.md
- references/apple-design.md | skills/apple-design/SKILL.md
- references/gestures.md (new) | skills/gestures/SKILL.md
- references/animation-vocabulary.md | skills/animation-vocabulary/SKILL.md
- references/animation-plan-template.md | skills/improve-animations/PLAN-TEMPLATE.md
- references/choreography.md (new) | skills/choreograph/SKILL.md, RECIPES.md
- references/animation-performance.md (new) | skills/animation-performance/SKILL.md, performance-cheatsheet.md
- workflows/apply-motion.md | skills/animate/SKILL.md
- workflows/review-motion.md | skills/review-animations/SKILL.md; ## Subtract from skills/remove-animations/SKILL.md
- workflows/improve-motion.md | skills/improve-animations/SKILL.md, AUDIT.md
- workflows/find-opportunities.md | skills/find-animation-opportunities/SKILL.md
- workflows/prototype.md | skills/prototype/SKILL.md, PICKER.md (logic mode removed)
- references/typography.md, print.md, tokens.md | local
Upstream also has learn-taste, which turns a session's design corrections into rules. It is a natural follow-up for keeping this skill current, but it is out of scope here.

### Alternatives rejected

- Rewrite Emil's material from scratch to avoid licensing. MIT already permits redistribution with the notice, and a rewrite would lose tested craft detail.
- Keep ui-rules and typography as separate skills. The user chose one skill, and separate skills would leave three listings and three cross-pointers for one screen.
- Read design-taste's tokens from diagram-design by relative link. Skills install independently, so diagram-design keeps its own copy of the values with a "change both together" line.
- Vendor svg-generate into pi-harness. Offered and declined: svg-generate stays.

### Risks

- The broad description triggers on every UI task. That is intended: it replaces ui-rules, which already did. The body stays at 200 lines or fewer, and the motion files load only by mode.
- Agents may copy colors from the old diagram examples. The new workflow line and the {{ACCENT}} placeholder mitigate it. Re-skinning the examples is a follow-up.
- Upstream content may conflict with a chosen value. The chosen value wins, and provenance records the conflict.

### Shipping

The repository's change bar (skills/sol-loop/references/change-bar.md) applies when this ships through file-pr, half-send or full-send. Edits to the three instruction files and ~/.claude/settings.json stay local and uncommitted.

### Engineering review, 2026-12-08

- Acceptance and coverage: 11 criteria, each with tasks and a verification that exercises it. Exact values are written into the criteria. Non-goals and constraints are explicit, and the derived values are listed as open defaults. There is no specs/COURSE.md.
- Interfaces: four contracts, each with one owner: token names and values, owned by task 6 and consumed by tasks 7, 8 and 12; mode names, owned by task 7 and consumed by tasks 8 and 9; the provenance table, owned by task 4, filled by task 5 and checked by task 8; the always-on bullets, owned by task 10.
- Verification: every task has a command with an exact expected result. Repairs made during review: the move check now counts renames; the validator gained three mutation cases so it is shown to fail; the Phase 1 grep excludes skills/emil-design-eng/, which still names d3-viz until tasks 7 and 9, and global validation repeats it with no exclusion; the folder-absence check no longer passes when only some folders are gone; task 9 gained a step to scrub retired names from migrated eval text; invented duration tokens were dropped, so the chosen ranges stay in prose; the diagram accent is enforced through the existing DD_PLACEHOLDER rule, which was tested during planning: package mode allows {{ACCENT}}, and a generated copy fails.
- Dependencies: Phase 1 is independent. Tasks 3 to 9 run in order: 7 needs 5 and 6, and 8 needs 4 to 7 and finishes after 9. Phase 3 follows the moves, and Phase 4 needs the tokens. No parallel lanes.
- Executability: every existing path was confirmed on disk, the upstream commit and license were fetched, and the plan-validator and diagram-validator behaviors were tested. One check needs the user's approval: verify-trigger, which makes a live paid run. One check is manual: Pi discovery after a restart.
- Failure modes and scope: covered. The pi-harness break was found and avoided by keeping svg-generate. No project uses the old .pi/ style path, so no legacy fallback is needed. Settings edits are backed up and print nothing. Upstream content is treated as untrusted data.
- Not performed: any build step, the live trigger run, Pi discovery, and an independent review. This is a self-review.

## Amendments

- 2026-12-08: verify-move no longer stages skills/.trash/: The planned git add -A skills also staged 18 untracked files from skills/.trash/ , which hold leftovers from claude.ai sync. They were unstaged with git restore --staged skills/.trash , and the command now excludes that path. No criterion changed. Separately, git rm left an empty skills/typography/references/ folder, which was removed with rmdir .
- 2026-12-08: task 5 ran in four parallel lanes, and their outputs were reconciled: Four subagents refreshed the Emil-derived leaves in parallel, each owning its own files, while tasks 6 to 11 proceeded. The core lane kept upstream's clip-path and accordion-height exceptions; they were removed so the leaves match this plan's " transform and opacity only" default, and the catalog recipes now use scaleX() , a moving tab indicator, and fades. Spring examples use Motion's visualDuration , which carries gesture velocity, per the current Motion docs. The apply mode row also routes gestures.md for drag or swipe. No criterion changed.
- 2026-12-08: density tokens in rem, and validator literals: --size-body and --row are written as 1rem and 2.75rem , which are 16px and 44px at the default root size, because the typography rules size text in rem so user font settings apply. scripts/validate.py builds its /skill: search string in two parts and writes the em dash as \u2014 , so the package-wide greps in verify-refresh and the global em dash check do not match the validator itself. No criterion changed.
- 2026-12-08: diagram templates draw from their tokens: Setting only the four :root values would have left the SVG bodies hardcoding the old palette and the tangerine accent. Their fills and strokes now reference the tokens through style attributes, with color-mix() for tints, and cards use paper-2 . The commented dot pattern keeps rgba() literals in the new ink, because -- is illegal inside an XML comment and broke SVG parsing. The style guide names the design-taste tokens file in words, because the skill linter resolves backticked paths inside diagram-design. verify-diagram-render adds 2>&1 , because the diagram validator writes errors to stderr. No criterion changed.
- 2026-12-08: sol-loop review, the rename commit, and review fixes: GPT-6.2 Sol and Gemini 4 Neon reviewed the build in three rounds and both approved df1af0c . To keep ac-one-skill 's renames, the build was split into 94b66ab , 20 pure renames, and 82e0ca7 , the rewrite; the PR merges with a merge commit so both survive. Review fixes: the prototype harness renders the original view in production and its picker meets 44x44; gesture release listeners sit on window and hold gestures commit from a timer; toasts are a documented timing exception again, as in Emil's defaults, which the refresh had changed unasked; one flagged-exception policy for properties besides transform and opacity ; an opacity-only crossfade; template-full text holds 4.5:1 and focal fills use accent-tint ; print.md no longer recommends em dashes. Declined nit: the replay button's extra hit-area rule is redundant after min-inline-size . No criterion changed.

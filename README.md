# Global Agent Skills

This repository stores user-global skills discovered by Pi from `~/.agents/skills/`.

## Layout

Skills and their evaluation contracts are self-contained; shared evaluation infrastructure stays at repository root:

```text
skills/<skill-name>/
├── SKILL.md
├── references/   # optional, one-level task knowledge
├── workflows/    # optional, one-level task procedures
├── evals/        # provider-neutral cases owned by this skill
├── scripts/      # optional deterministic checks
└── assets/       # optional

evals/
├── README.md
├── profiles.example.json
├── run-record.schema.json
└── scripts/      # repository-wide definition validation
```

`design-taste` is the single design skill: the user's visual and motion defaults, the screen checks every UI must pass, typography and print rules, and the motion and interaction family adapted from Emil Kowalski's MIT-licensed skills (credited in its `NOTICE.md`).

`SKILL-AUTHORING-REVIEW.md` documents the authoring review and provider-neutral evaluation plan for the locally maintained skills.

## Management

- Pi discovers these skills automatically; no `settings.json` mapping is required.
- When this repository is cloned elsewhere, `scripts/link-skills.sh` symlinks each skill into `~/.agents/skills` (Pi) and `~/.claude/skills` (Claude Code), and prunes links to skills removed from the repository. Pass `-n` for a dry run or other directories as arguments. Run it once with `--install-hooks` to relink automatically after every `git pull`, merge or rebase, preserving the selected target directories (relative paths are anchored to the installation directory). Existing hooks not managed by this script are left untouched with a warning; integrate the linking command manually if needed.
- Keep project-specific configuration in the project that consumes a skill rather than modifying the installed skill package.
- `.skill-lock.json` retains installer metadata for third-party skills. Locally maintained skills in this repository are intentionally not lock-managed.
- Generated dependencies and caches are ignored. A skill with a package manifest should install its dependencies within its own directory.
- Vendor-managed skill folders installed and updated by other tools (`skills/synced/` from the Claude app, `skills/sentry-cli/` from the Sentry CLI) are gitignored, are not edited here, and are skipped and named (`SKIPPED (gitignored): ...`) by `validate-cases.mjs`.

## PR workflow

`file-pr` files the PR, `babysit-pr` watches it through CI and review (its `scripts/pr-wait` watcher, or `watch_pull_request` in T3 Code), and `leaving-pr-comments` formats any comment posted on the user's behalf. Every path that ships code meets one shared [change bar](skills/sol-loop/references/change-bar.md): an independent `sol-loop` review by a provider that did not write the code (with a test-code severity rule and a 2-round cap on test-only/docs-only PRs), recorded as a `Review:` line, plus check tiers (skipping local benchmarks/matrices when unchanged and required CI covers them), a simplicity ladder, concrete-replacement structural review, inline course purpose checks, and a deterministic `Footprint:` and drift report (`skills/sol-loop/scripts/footprint.py` + `footprint_render.py` — collapsible PR `<details>` summary, zero-token T3 Code HTML Drift Card, `--history` zero-prod streak tracking, and tightened Layer-1 tripwires: pause on unrequested runtime/dev dependencies, `>25`-package lockfile deltas, unplanned install-policy files, new `<=1,000 -> >1,000` crossings or `>150` net growth on oversized files, unplanned new code modules, or `DRIFT: warn`; warn-only on `<=150` net growth in already-oversized files). `file-pr` runs that review before a standalone filing, and `babysit-pr` before each fix push. `full-send` chains these into an unattended run with wall-clock/turn caps (45 min / 35 turns), a `<20%` external quota floor, and an event-driven 1-shot read-only Layer-2 Course Check (advising without silently waiving Layer-1 pauses); `half-send` stops with the PR ready for the user. `council` adds a three-provider review, and `hillclimb` frames a goal and runs council rounds until every score clears a bar, keeping its PR a draft until then; `modernize` and `takeover` pick up existing PRs, and `finish-line` checks a planf3 spec, GitHub issue, or in-conversation task against the code and closes it once nothing is left. For a structural audit on flagged hotspots, run `/thermo-nuclear-code-quality-review` (Pi: `/skill:thermo-nuclear-code-quality-review`) yourself; no skill invokes it.

## Project course

`project-course` keeps a repository on course across sessions with one opt-in file, `specs/COURSE.md`: a North Star, milestones linked to `planf3` specs, non-goals, protected boundaries, an area and verification map, and an append-only decision log. Only accepted entries carry authority; agents propose changes instead of editing them. `planf3` reads the course when planning (declaring a Shape & Complexity Budget, running a proportional 1-round Independent Plan Challenge on structural plans, and enforcing a mid-build sprawl circuit breaker even on legacy plans lacking a `Complexity budget` header by falling back to tasks' `Files:`), links each plan to its milestone, and marks the milestone done after a build. `full-send`, `half-send`, and `babysit-pr` run `planf3`'s `scripts/spec_guard.py` (see `skills/planf3/references/linked-spec-guard.md`) so a PR cannot silently change accepted criteria, course text, or protected paths. `finish-line` closes one ticket; a `project-course` drift audit checks the whole project read-only (including `--complexity` for >1,000-line files and `simplicity:`/`ponytail:` shortcut markers, a ranked cuttable-bloat hunt, and per-area LOC/dependency growth) and reports certain, evidence, and inference findings separately.

## Plan build gate

`planf3` plans are Markdown files at `specs/<name>.plan.md`, kept by `skills/planf3/scripts/plan.py`. In Claude Code, a Stop hook keeps a build working until its plan is done. Register it once in `~/.claude/settings.json`:

```json
"hooks": {
  "Stop": [{ "hooks": [{ "type": "command", "command": "python3 ~/.agents/skills/planf3/scripts/plan.py gate", "timeout": 10 }] }]
}
```

The gate acts only in a session that ran `plan.py start <plan>`: while that plan has open tasks it blocks the stop and lists them, until `plan.py finish <plan>`. Every other session, and any error, lets the stop through. Pi and Codex have no Stop hook, so their builds run `plan.py status <plan> --built` before reporting.

## Validation

Check skill linking and generated hooks in temporary directories:

```bash
python3 scripts/test_link_skills.py
bash -n scripts/link-skills.sh
shellcheck scripts/link-skills.sh
```

Validate non-gitignored skills' evaluation definitions and local Markdown links without running models, and run the validator's fixture tests:

```bash
node evals/scripts/validate-cases.mjs
python3 -m unittest evals/scripts/test_validate_cases.py
```

Run the plan, guard, drift, footprint, and PR-watcher unit tests, then the drift check on this repository:

```bash
python3 -m unittest skills/planf3/evals/test_plan.py skills/planf3/evals/test_legacy_html.py skills/planf3/evals/test_spec_guard.py skills/project-course/evals/test_check_drift.py skills/babysit-pr/evals/test_pr_wait.py skills/sol-loop/evals/test_footprint.py
python3 skills/project-course/scripts/check_drift.py --repo-root .
```

Validate the design-taste package (inventory, links, notice, provenance, tokens and contrast, evals):

```bash
python3 skills/design-taste/scripts/validate.py
```

See [evals/README.md](evals/README.md) for capability profiles, isolation requirements, run records, and evaluation provenance.

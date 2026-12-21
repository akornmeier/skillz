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

`file-pr` files the PR, `babysit-pr` watches it through CI and review (single-call `scripts/pr-wait` GraphQL rollup, or `watch_pull_request` in T3 Code), and `leaving-pr-comments` formats comments posted on the user's behalf. Every shipping path meets one shared [change bar](skills/sol-loop/references/change-bar.md) (`D-001`, `D-006`, `D-008`): risk-tiered independent `sol-loop` review by non-writer providers (1 flagship routine reviewer up to 2 rounds with 5-of-20 blind sampling, plus bounded fast/mid-tier routine Round 2 confirmation only when `--delta-from` addresses Round 1 findings with `<= 150` changed lines, `0` new files, and zero contested findings; 2 flagship reviewers with distinct correctness/security vs spec-fit/rollback assignments up to 3 rounds for high-risk changes), powered by single-shot pre-packed bundles (`skills/sol-loop/scripts/footprint.py --review-bundle`, inlining only declared non-symlink untracked `Files:` and forbidding `APPROVE` with unread omitted or intended names-only paths), early draft-PR CI+review overlap (`Review: unreviewed (in review)` after local `footprint.py`, `spec_guard.py check`, and secret checks; single writer per branch; never marking ready or merging until both covering review and required CI pass on the receipt's exact live `head`), mechanical `Review: approved patch-id=<id> head=<sha> ...` verification via single-shot `skills/planf3/scripts/spec_guard.py prepare`/`check` (`git patch-id --verbatim` with pre-diff plan `Evidence:`/`[x]` canonicalization), cheap pre-review checks + negative controls before costly post-review runs once, and deterministic `Footprint:` reporting (`footprint.py` + `footprint_render.py` — omitting `<details>` on clean PRs, on-demand T3 HTML Drift Cards via `--render-t3`, honoring plan `Pre-authorized:` waivers, and keeping `over-1000` advisory while forcing handoff on protected paths, governed course/criteria edits, high-risk changes, or `>800` behavior LOC). `full-send` runs unattended end-to-end with throwaway **Spike mode**, a 45-min / 35-turn cap, and a `<20%` external quota floor; `half-send` is its `merge: never` alias. `council` runs a three-provider review, `hillclimb` iterates until council scores clear a bar (skipping already-satisfied members only when zero target items changed), `modernize`, `takeover`, and `catch-up` pick up or triage existing PRs and stale threads, and `finish-line` verifies and closes one ticket using `plan.py`'s unified completion evaluator. For structural audits on flagged hotspots, run `/thermo-nuclear-code-quality-review` yourself; no skill invokes it.

## Project course

`project-course` keeps a repository on course across sessions with one opt-in file, `specs/COURSE.md`: North Star, milestones linked to `planf3` specs, non-goals, protected boundaries, an area & verification map, and an append-only decision log (including guardrail ratchet `D-007` and Workflow v3 `D-008`). Only accepted entries carry authority; agents propose changes instead of editing them. `planf3` tiers planning by risk (small single-area fixes use a PR description; structural plans stay `<= 200` lines with `Pre-authorized:`, rollback, negative-control checks, earlier-only `Depends:` + `plan.py ready` file-disjoint task fan-out verified via `compute_plan_drift`, proportional 1-round Independent Plan Challenge, PR batch proposals + default phase-boundary Next-Step Buttons with opt-in full-plan phase stacking/fan-out, one-line evidence in the same PR, and `plan.py archive` to move completed plans to `specs/completed/`). `file-pr`, `full-send`, `half-send`, `babysit-pr`, and `catch-up` run stateless `skills/planf3/scripts/spec_guard.py prepare`/`check` before pushing and merging so a PR cannot silently change accepted criteria, course text, protected paths, or ship stale post-review edits. `finish-line` closes one ticket; a `project-course` drift audit (`check_drift.py`, cached and strictly zero-git) validates active and `specs/completed/` plans and reports certain, evidence, and inference findings separately.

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

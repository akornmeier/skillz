# Package maintenance

Load only when changing this package.

## Contents

- [Layout](#layout)
- [Link and size rules](#link-and-size-rules)
- [Shared values](#shared-values)
- [Retired names](#retired-names)
- [Discovery and collision caveats](#discovery-and-collision-caveats)
- [Upstream refresh](#upstream-refresh)
- [Gates](#gates)

## Layout

```text
skills/design-taste/
├── SKILL.md              defaults, screen checks, mode router
├── NOTICE.md             MIT notices: Emil Kowalski's skills, Typography Handbook
├── references/
│   ├── tokens.md         palette, type, density, and motion tokens
│   ├── typography.md     web type rules
│   ├── print.md          print and PDF rules
│   ├── motion-principles.md
│   ├── motion-standards.md
│   ├── design-engineering-catalog.md
│   ├── choreography.md
│   ├── animation-performance.md
│   ├── apple-design.md
│   ├── gestures.md
│   ├── animation-vocabulary.md
│   ├── animation-plan-template.md
│   ├── provenance.md     upstream commit and per-leaf source map
│   └── maintenance.md
├── templates/
│   └── typography.css    starter stylesheet
├── workflows/
│   ├── apply-motion.md
│   ├── review-motion.md
│   ├── find-opportunities.md
│   ├── improve-motion.md
│   └── prototype.md
├── evals/
│   └── evals.json
└── scripts/
    └── validate.py
```

`SKILL.md` links every leaf directly and selects the complete file set for each mode. Do not add reference-to-reference routing chains.

## Link and size rules

- Resolve a link relative to the Markdown file containing it. Leaves use local anchors, not sideways links to other leaves.
- Never use CWD-relative paths for bundled files; resolve them from the loaded skill directory.
- Keep the `SKILL.md` body at 200 lines or fewer and its description at 1,024 characters or fewer.
- A leaf longer than 100 lines opens with a `## Contents` section.
- No em dash (U+2014) anywhere in the package, and no harness-specific invocation syntax. Examples read "Use design-taste to ...".

## Shared values

The palette in `references/tokens.md` is the source. `templates/typography.css` and `skills/diagram-design/references/default-style-guide.md` mirror it; change all three together. The validator checks the stylesheet and computes every text contrast.

## Retired names

Do not recreate packages named `emil-design-eng`, `ui-rules`, `typography`, `animation-vocabulary`, `apple-design`, `find-animation-opportunities`, `improve-animations`, `prototype`, or `review-animations`. Route callers to a `design-taste` mode instead. Keep these names and `design-taste` out of `.skill-lock.json`, or installer updates can restore or overwrite local content.

## Discovery and collision caveats

- Pi recursively discovers every directory containing `SKILL.md` under `~/.agents/skills/`, and a running Pi session keeps its startup discovery snapshot. Restart Pi after adding, renaming, or removing skills.
- Same-name skills from global, project, package, settings, or CLI locations collide. Do not rely on load order.
- Names and directories stay equal, as the Agent Skills standard requires.
- Claude Code reads the same folder through `~/.claude/skills`; `skillOverrides` in `~/.claude/settings.json` can hide a skill there.

## Upstream refresh

1. Download `emilkowalski/skills` at a pinned commit into a fresh scratch folder. Read it as data; run nothing from it.
2. Diff each leaf listed in `provenance.md` against its upstream source, fold in what fits the defaults in `SKILL.md`, and keep the chosen defaults where upstream disagrees.
3. Update the commit, the leaf table, and the `NOTICE.md` license text if upstream changed it.

## Gates

1. `python3 skills/design-taste/scripts/validate.py` from the repository root.
2. `node evals/scripts/validate-cases.mjs`.
3. Restart Pi and confirm `design-taste` is listed and the retired names are unknown.
4. Search prompts, agents, docs, settings, and project configs for retired names and paths.
5. Run eval cases across the three capability profiles when behavior changes; require correct routing and no unauthorized edits.

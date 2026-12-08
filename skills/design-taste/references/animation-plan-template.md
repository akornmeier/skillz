# Animation implementation plan template

Load only when `improve plan` writes or validates a plan. The executor may be a less capable model with zero context from the audit and no taste of its own, so a plan must contain everything, exactly. Never write "the audit above" or "the easing we discussed".

## Contents

- [Required structure](#required-structure)
- [Plan template](#plan-template)
- [Author notes](#author-notes)
- [Plan-set index](#plan-set-index)

## Required structure

Every plan needs:

1. Imperative title and metadata: status, source commit, severity, category, and estimated scope.
2. Problem statement with exact `file:line` locations, current code quoted verbatim, and why it matters to how the product feels.
3. Target state with exact code, values, and required media queries.
4. Existing repository conventions and one exemplar.
5. Ordered edit steps, one concrete edit each.
6. Boundaries, prohibited changes, and a stop-on-drift rule.
7. Mechanical checks, observable feel checks, reduced-motion checks, and an exact done condition.

## Plan template

````markdown
# NNN: <Imperative title>

- **Status**: TODO
- **Commit**: <output of `git rev-parse --short HEAD` when written>
- **Severity**: HIGH | MEDIUM | LOW
- **Category**: <motion category>
- **Estimated scope**: <files and rough size>

## Problem

Explain the observed problem and why it matters to how the product feels. Cite each location and quote current code:

```css
/* src/components/dropdown.css:14 (current) */
.dropdown { transition: all 400ms ease-in; }
```

## Target

State the exact result. Spell out every curve, duration, spring config, and media query; never "use a nicer easing". Use project tokens or label house values as starting points:

```css
.dropdown {
  transition: transform 200ms var(--ease-out), opacity 200ms var(--ease-out);
  transform-origin: var(--radix-dropdown-menu-content-transform-origin);
}

@media (prefers-reduced-motion: reduce) {
  .dropdown {
    transform: none;
    transition: opacity 200ms var(--ease-out);
  }
}
```

## Repository conventions

- Name the token, primitive, and file-placement conventions, for example: easing tokens live in `src/styles/tokens.css`; add `--ease-out: cubic-bezier(0.23, 1, 0.32, 1);` there if missing.
- Cite one existing `file:line` exemplar to imitate.

## Steps

1. <One concrete edit: file, what changes, resulting code.>
2. <Next edit.>

## Boundaries

- Do not touch <out-of-scope files or behavior>.
- Change motion properties only; do not change markup or structure unless a step says so.
- Do not add dependencies unless separately approved.
- If current code differs from the quoted commit, stop and report drift instead of improvising.

## Verification

- **Mechanical**: <commands and expected results>.
- **Browser**: trigger <interaction> and confirm <observable behavior, for example "the dropdown scales from its trigger, not its center" or "spamming the toggle never restarts the motion from zero">. Slow playback to 10% in the DevTools Animations panel and confirm <detail>. Record `not run` if no browser was available.
- **Reduced motion**: emulate `prefers-reduced-motion` (DevTools Rendering panel) and confirm movement is dropped while opacity feedback remains, or record `not run`.
- **Performance/device**: <trace or real-hardware gesture check when material, otherwise `not run`>.
- **Done when**: <objective completion condition>.
````

## Author notes

- One plan per finding. Merge two findings only when they share every file and the same fix pattern (for example, one easing token swap across components).
- Copy every value from project tokens or the loaded motion standards; never approximate from memory.
- The feel check is not optional. Motion can be mechanically correct and still feel wrong, so give the executor, or the human reviewing the diff, concrete things to watch for in slow motion.

## Plan-set index

Maintain `plans/README.md` with plan number, title, severity, status, execution order, dependencies, and source commit. Numbers must be unique and monotonic. A completed plan is not proof of implementation; verify the target code and checks before marking it done.

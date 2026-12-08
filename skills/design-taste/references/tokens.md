# Tokens

Default values for a piece with no design system of its own. A project's tokens win; the screen checks still apply. Ratios are WCAG 2 contrast against `--bg`.

```css
:root {
  color-scheme: light dark;

  /* Surface and text */
  --bg: #fafafa;
  --text: #222222;        /* 15.24:1 */
  --text-muted: #5c5c5c;  /* 6.41:1 */
  --ok: #1a7f37;          /* 4.87:1 */
  --danger: #cf222e;      /* 5.13:1 */
  /* No accent here: each piece declares its own (see Accent). */

  /* Type */
  --font-sans: system-ui, -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", sans-serif;
  --font-mono: ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, monospace;

  /* Density */
  --size-body: 1rem;      /* 16px at the default root size */
  --row: 2.75rem;         /* 44px rows and control heights */
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 16px;
  --space-4: 24px;
  --space-5: 32px;

  /* Motion */
  --ease-out: cubic-bezier(0.23, 1, 0.32, 1);
  --ease-in-out: cubic-bezier(0.77, 0, 0.175, 1);
  --ease-drawer: cubic-bezier(0.32, 0.72, 0, 1);
}

@media (prefers-color-scheme: dark) {
  :root {
    --bg: #121212;
    --text: #e3e3e3;        /* 14.60:1 */
    --text-muted: #9a9a9a;  /* 6.66:1 */
    --ok: #3fb950;          /* 7.37:1 */
    --danger: #ff6b6b;      /* 6.75:1 */
  }
}
```

## Using them

- **Color mode.** Ship both blocks and design both with equal care. `color-scheme` makes form controls and scrollbars follow.
- **Buttons.** Primary: `background: var(--text); color: var(--bg)`. Secondary: transparent with a 1px border at least 3:1 against `--bg`. Danger actions use `--danger` with a label that says what happens.
- **Accent.** Pick one hue per piece, declare `--accent` for both modes, and name it in the reply. It must reach 4.5:1 against `--bg` as link text and 3:1 as a focus ring. Use it only for focus rings, links, and the current selection (a soft fill such as `color-mix(in srgb, var(--accent) 16%, transparent)`). Never on buttons or decoration.
- **Status.** `--ok` and `--danger` always travel with text or an icon.
- **Numbers.** `--font-mono`, or `font-variant-numeric: tabular-nums` in the body face, wherever numbers align.
- **Density.** Body text at `--size-body`; rows and controls at least `--row` tall. Space between groups (`--space-4`, `--space-5`) exceeds space within them (`--space-2`, `--space-3`). Group with whitespace first; add a hairline rule only when whitespace cannot separate the groups.
- **Radius.** A nested corner's radius is the outer radius minus the padding, never below 0.
- **Motion.** `--ease-out` for entering and pressing, `--ease-in-out` for things moving on screen, `--ease-drawer` for sheets and drawers. Durations are in SKILL.md.

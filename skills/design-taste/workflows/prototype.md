# Prototype workflow

A prototype is throwaway code that answers one explicit question about UI or interaction: what a piece should look like, how it should behave, how it should move. Build one only when the user asks. The method: build several genuinely different variants, render them one at a time behind a visual picker, let the user flip between them live, then promote the one they choose and delete the rest.

This mode covers UI and interaction prototypes only.

## Contents

- [Shared contracts](#shared-contracts)
- [Hard rules](#hard-rules)
- [1. Scope the question](#1-scope-the-question)
- [2. Recon](#2-recon)
- [3. Choose directions](#3-choose-directions)
- [4. Build the variants](#4-build-the-variants)
- [5. Host the variants](#5-host-the-variants)
- [6. The picker](#6-the-picker)
- [7. Verify and hand off](#7-verify-and-hand-off)
- [8. Promote and clean up](#8-promote-and-clean-up)
- [Invocations](#invocations)
- [Anti-patterns](#anti-patterns)

## Shared contracts

1. Mark prototype code clearly (`prototype` in the path or filename) and place it near the relevant page without inventing a new project structure.
2. Provide one command or URL that runs the prototype through the project's existing tooling.
3. Keep state in memory with realistic data. Point any mutation at a stub; the question is how it looks and behaves, not whether the backend works.
4. Add only the tests and error handling needed to run the experiment. Production standards apply when the winner is promoted.
5. Make variant identity visible: the picker always shows which variant is live.
6. Verify the run command, every variant's primary interactions, and the cleanup path before handoff.
7. After a winner is chosen, fold it into production through the normal review process. Ask before creating branches, commits, issue comments, or other externally visible records. Leave no prototype-only routes, pickers, or unsafe shortcuts in production.

## Hard rules

1. **Isolate exploration.** Variants, harness and picker live in the prototype surface. The only production touchpoint allowed is one dev-only mount in a host page, removed at cleanup.
2. **Variants diverge on a named axis**: layout, density, hierarchy, personality, motion, or interaction model. Sharing the project's tokens is not convergence; variants should feel native to the product.
3. **Every variant fully works.** Real interactions, real motion, product-shaped copy, plausible names and numbers. No lorem ipsum, no dead buttons, no "imagine this part".
4. **The picker is chrome, not a contestant.** Build it exactly as specified in [The picker](#6-the-picker); it never adapts to the project.
5. **The picker never ships.** Gate it on `process.env.NODE_ENV !== "production"` or the framework's equivalent.
6. **Clean up after the choice.** Delete the prototype surface when a winner is promoted, unless the user asks to keep it.

## 1. Scope the question

One piece per run. If the request spans several components ("the dashboard"), pick the single highest-leverage piece, say which and why, and offer the rest as follow-up runs. Write the plan in one line at the top of the harness file:

> Three variants of the settings panel, switchable via `?variant=`, on the existing `/settings` route.

## 2. Recon

Before designing, map what the variants must stand on:

- **Stack**: framework, styling system, motion library if any.
- **Tokens**: colors, radii, spacing, fonts, easing and duration variables. Every variant uses them, so it could ship tomorrow.
- **Personality**: playful consumer app or crisp tool? This bounds how far the boldest variant may go.
- **Context**: what background, neighbors and sizes the piece renders against.

When the project has no design system (or there is no project), use these defaults:

| Setting | Value |
| --- | --- |
| Color mode | Follow the OS via `prefers-color-scheme` |
| Light | background `#fafafa`, text `#222222` |
| Dark | background `#121212`, text `#e3e3e3` |
| Font | `system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif` |
| Density | Roomy: 16px body text, 44px rows and hit targets |
| Buttons | Filled or outlined in the text color |
| Accent | One hue picked per piece, used only for focus rings, links and selection |

## 3. Choose directions

Default **3 variants**; up to 5 when the user asks or the design space is genuinely wide. More than 5 dilutes the comparison.

Before writing code, list each variant with a name and an axis. Names describe the direction ("Quiet", "Dense", "Split view", "Inline edit"), never "Option A/B/C". If two directions would differ only in color or copy, they are one direction: replace one with a different layout, interaction model or motion story.

**Done when** every variant has a name and a stated axis, and no two share a position on the same axis.

## 4. Build the variants

Divergence never lowers the craft bar. Every variant individually meets these motion defaults:

- **Polished stance**: subtle feedback on every interactive element. Press 100 to 160ms (`scale(0.97)`); hover only inside `@media (hover: hover) and (pointer: fine)`; menus and dialogs enter and exit in 150 to 250ms. High-frequency and keyboard actions stay instant or near-instant.
- **Timing**: ease-out `cubic-bezier(0.23, 1, 0.32, 1)`, never `ease-in` on entrances; routine UI under 300ms. Springs only for drag and gestures.
- **Properties**: `transform` and `opacity` only; never `transition: all`. Correct `transform-origin` (from the trigger for popovers, centered for modals).
- **Reduced motion**: a gentler equivalent (a short opacity fade instead of travel), never zero feedback.

Each variant is its own file and component named for its direction (`QuietSettings`, `DenseSettings`). A shared small piece (a header) is fine; a shared layout defeats the point.

## 5. Host the variants

Render **one variant at a time, full size, in realistic surrounding context**. A toast needs a page behind it, a card needs siblings, a button needs a form. Never judge side-by-side thumbnails.

Pick the host in this order:

- **A. Existing page (preferred).** The piece lives on, or would naturally live inside, an existing route. Mount the variants there, gated by `?variant=` and dev-only. Existing data fetching, params and auth stay; only the rendered subtree swaps. A real header, sidebar and density expose problems a blank page hides.
- **B. New throwaway route (last resort).** Only when nothing existing could host it. Follow the project's routing convention with `prototype` in the path (`/prototype/<slug>`). Check first that no existing page fits.
- **C. Standalone HTML.** No project, or no dev server: one self-contained HTML file with inline CSS and JS that opens directly in a browser, using the defaults from [Recon](#2-recon).

Framework harness shape (adapt to the router; keep data fetching above it):

```tsx
// PROTOTYPE: dev-only harness, delete at cleanup
if (process.env.NODE_ENV === "production") return <CurrentSettings {...data} />; // a stray merge ships the original
const variants = [QuietSettings, DenseSettings, SplitSettings];
const names = ["Quiet", "Dense", "Split view"];
const n = Number(searchParams.get("variant"));
const index = n >= 1 && n <= variants.length ? n - 1 : 0;
const Variant = variants[index];
return (
  <>
    <Variant key={`${index}-${replays}`} {...data} />
    <PrototypePicker names={names} current={index} onSelect={select} onReplay={replay} />
  </>
);
```

Switching updates the URL through the framework router (`router.replace`, `navigate`), so the choice is shareable and reload-stable. A keyed re-mount re-runs entrance animations.

## 6. The picker

A floating dark pill, bottom-center. Its look is a spec, not a design decision: identical in every project and both color modes, so it always reads as harness chrome. Only the variant names and count change.

Markup: the highlight, one button per variant inside a track, then a divider and replay button **only when** some variant has an entrance or state animation worth re-triggering.

```html
<nav class="proto-picker" aria-label="Prototype variants">
  <div class="proto-picker-track">
    <span class="proto-picker-highlight" aria-hidden="true"></span>
    <button class="proto-picker-item" data-active aria-current="true">Quiet</button>
    <button class="proto-picker-item">Dense</button>
    <button class="proto-picker-item">Split view</button>
  </div>
  <span class="proto-picker-divider" aria-hidden="true"></span>
  <button class="proto-picker-item proto-picker-replay" aria-label="Replay animation (R)">↻</button>
</nav>
```

```css
.proto-picker {
  position: fixed; bottom: 24px; left: 50%; transform: translateX(-50%);
  z-index: 2147483647; display: flex; align-items: center; gap: 2px; padding: 4px;
  border-radius: 999px; background: rgba(10, 10, 10, 0.82);
  -webkit-backdrop-filter: blur(12px) saturate(1.4); backdrop-filter: blur(12px) saturate(1.4);
  box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.08) inset, 0 8px 24px rgba(0, 0, 0, 0.24);
  font: 13px/1 system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  -webkit-font-smoothing: antialiased; user-select: none; -webkit-user-select: none;
}
.proto-picker[data-position="top"] { bottom: auto; top: 24px; }
/* Equal-width columns keep the highlight one size, so only transform animates */
.proto-picker-track { position: relative; display: grid; grid-auto-flow: column; grid-auto-columns: 1fr; gap: 2px; }
.proto-picker-highlight {
  position: absolute; top: 0; left: 0; height: 28px;
  border-radius: 999px; background: rgba(255, 255, 255, 0.12);
}
/* Slide only after first paint (data-ready), so load does not animate */
.proto-picker[data-ready] .proto-picker-highlight { transition: transform 200ms cubic-bezier(0.23, 1, 0.32, 1); }
.proto-picker-item {
  position: relative; height: 28px; padding: 0 12px; border: 0; border-radius: 999px;
  background: transparent; color: #fff; opacity: 0.55; font: inherit; cursor: pointer;
  transition: opacity 150ms cubic-bezier(0.23, 1, 0.32, 1), transform 120ms cubic-bezier(0.23, 1, 0.32, 1);
}
@media (hover: hover) and (pointer: fine) { .proto-picker-item:hover { opacity: 0.85; } }
.proto-picker-item:active { transform: scale(0.97); }
/* Invisible hit area: 28px controls reach the 44x44 tap target */
.proto-picker-item { min-inline-size: 44px; }
.proto-picker-item::before { content: ""; position: absolute; inset: -8px 0; }
.proto-picker-replay::before { inset: -8px -7px; }
.proto-picker-item:focus-visible { opacity: 1; outline: 2px solid rgba(255, 255, 255, 0.4); outline-offset: 2px; }
.proto-picker-item[data-active] { opacity: 1; }
.proto-picker-divider { width: 1px; height: 16px; margin: 0 4px; background: rgba(255, 255, 255, 0.12); }
.proto-picker-replay { padding: 0 10px; font-size: 14px; }
/* Reduced motion: the highlight jumps; the label opacity fade remains as feedback */
@media (prefers-reduced-motion: reduce) {
  .proto-picker[data-ready] .proto-picker-highlight { transition: none; }
}
```

Rules:

- **The highlight slides; the variant swap is instant.** Flipping is a high-frequency action, so the previewed variant switches with no transition.
- **One allowed change**: when a variant occupies bottom-center (a toast stack, a bottom sheet, a dock), set `data-position="top"` so the picker never covers the work.
- **Behavior contract**: keys `1` to `N` and `←`/`→` switch, `R` replays; ignore keys while focus is in an input, textarea, select or contenteditable, or while a modifier is held. Exactly one item carries `data-active` and `aria-current="true"`. Selection persists in `?variant=<n>` (1-based), falling back to 1, and the highlight takes its initial position without animating. Switching re-mounts the variant; replay re-mounts without switching.

Standalone wiring (in a framework, express the same behavior idiomatically: state, a keyed re-mount, a layout effect for the measurement):

```js
// `variants` is an array of functions returning HTML strings, in picker order.
const stage = document.getElementById('stage');
const picker = document.querySelector('.proto-picker');
const highlight = picker.querySelector('.proto-picker-highlight');
const items = [...picker.querySelectorAll('.proto-picker-track .proto-picker-item')];
const replay = picker.querySelector('.proto-picker-replay');
let current = 0;

function moveHighlight() {
  highlight.style.width = items[0].offsetWidth + 'px'; // set, never animated
  highlight.style.transform = `translateX(${items[current].offsetLeft}px)`;
}
function mount(i) {
  stage.innerHTML = '';
  requestAnimationFrame(() => { stage.innerHTML = variants[i](); }); // entrances re-run
}
function setActive(i) {
  if (i < 0 || i >= variants.length) return;
  current = i;
  items.forEach((el, j) => {
    el.toggleAttribute('data-active', j === i);
    if (j === i) el.setAttribute('aria-current', 'true'); else el.removeAttribute('aria-current');
  });
  moveHighlight();
  const url = new URL(location);
  url.searchParams.set('variant', i + 1);
  history.replaceState(null, '', url);
  mount(i);
}

items.forEach((el, i) => el.addEventListener('click', () => setActive(i)));
replay?.addEventListener('click', () => mount(current));
addEventListener('resize', moveHighlight);
document.addEventListener('keydown', (e) => {
  if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || e.target.isContentEditable) return;
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  const n = parseInt(e.key, 10);
  if (n >= 1 && n <= variants.length) setActive(n - 1);
  else if (e.key === 'ArrowRight') setActive((current + 1) % variants.length);
  else if (e.key === 'ArrowLeft') setActive((current - 1 + variants.length) % variants.length);
  else if (e.key === 'r' || e.key === 'R') mount(current);
});

const requested = parseInt(new URLSearchParams(location.search).get('variant'), 10);
setActive(requested >= 1 && requested <= variants.length ? requested - 1 : 0);
requestAnimationFrame(() => requestAnimationFrame(() => picker.setAttribute('data-ready', '')));
```

## 7. Verify and hand off

Run the harness and flip through every variant yourself: each renders, each interaction responds, keys switch and replay, the console is clean. Screenshot each variant when browser tooling is available; never claim a visual check that did not run.

Then present the set and **stop: the choice belongs to the user**.

| # | Variant | Axis | When it is the right choice | Its cost |
| --- | --- | --- | --- | --- |
| 1 | Quiet | Minimal motion, borders over shadows | A daily-use tool | Least memorable |
| 2 | Dense | Compact rows, inline editing | Power users scanning many items | Harder to learn |

Close with the URL or file path and the keys to flip. Never pre-pick a favorite in the table. If asked which you would choose, answer from the product's personality and frequency of use, not aesthetics alone. If two variants converged while you built them, cut one and say so.

**Done when** every variant is reachable from the picker and behaves correctly, the console is clean, and the table names each tradeoff honestly.

## 8. Promote and clean up

The interesting feedback is often "the header from 1 with the list from 3": that combination is the real design.

- **Promote**: rebuild the chosen direction in its production location following the project's file layout, naming and tokens. Do not promote prototype code unchanged; add the tests, error handling, accessibility checks and maintainability the project expects.
- **Clean up**: delete the variants, harness, picker and the dev-only mount (host A), or the throwaway route (host B). Nothing may import from the prototype surface afterward.
- **Another round**: keep the harness and repeat [Choose directions](#3-choose-directions), diverging around the direction the user gravitated to.

**Done when** the winner renders and responds in production on the project's tokens, the project's checks pass, and the prototype surface is gone (or kept on request) with nothing importing from it.

## Invocations

| Request | Behavior |
| --- | --- |
| `prototype <description>` | Full workflow: scope, recon, 3 variants, picker, wait for the choice |
| `prototype <description> x5` | Same with that many variants, capped at 5 |
| `riff <variant>` | Keep the harness; build a fresh set diverging around that variant |
| `keep <variant>` | Promote it and delete the prototype surface |
| `keep <variant>, leave the picker` | Promote it, keep the prototype surface |

## Anti-patterns

- **Variants that differ only in color or copy.** That is a tweak; real variants disagree about structure, interaction or motion.
- **Animating the variant swap.** Flipping happens dozens of times a session; it stays instant.
- **Wiring variants to real mutations.** Use stubs.
- **Restyling the picker** with project tokens, fonts or colors.
- **Promoting prototype code unchanged**, or leaving the picker reachable in a production build.

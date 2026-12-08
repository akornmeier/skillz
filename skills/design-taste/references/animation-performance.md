# Animation performance

Use this when an animation is janky, stutters or drops frames, when choosing which property to animate, when deciding between CSS and JavaScript on performance grounds, or before reaching for `will-change`. The question here is never "does it look right?" (easing, duration and whether the motion should exist belong to `apply` and `review`) but "does each frame finish in time?".

## Contents

- [Hard rules](#hard-rules)
- [Symptom table](#symptom-table)
- [Frame budget](#frame-budget)
- [What you animate](#what-you-animate)
- [Where it runs](#where-it-runs)
- [Traps that look correct](#traps-that-look-correct)
- [will-change](#will-change)
- [CSS or JavaScript](#css-or-javascript)
- [Workflow](#workflow)

## Hard rules

1. **Animate `transform` and `opacity` only.** In new work, any other property needs a flagged exception with a stated reason. In existing code, any other animated property is a finding, even when it "seems fine".
2. **Never `transition: all`.** List exact properties; `all` animates whatever changes next, including layout properties nobody meant to animate.
3. **Name the cause before changing code.** Every fix states which cause below it addresses. "Added `will-change`, seems smoother" is not a diagnosis.
4. **Never claim a frame-rate check that did not run.** A fast laptop hides almost everything here. Label every finding `from code`, `measured on <device/browser>`, or `needs a device recording`.
5. **`will-change` is the last step, not the first.** Most jank is the wrong property or a busy main thread, and `will-change` fixes neither.
6. **Correctness beats best-effort acceleration.** The browser may or may not accelerate an animation; which property you animate is what you control.

## Symptom table

Match what the user sees, then read the linked section.

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Animation stutters | Layout property (`width`, `height`, `top`, `margin`) | `scale()` / `translate()`; see [What you animate](#what-you-animate) |
| Shadow animation is choppy | `box-shadow` repaints every frame | Fade a pseudo-element's `opacity` that holds the shadow |
| Jank only during navigation or loading | Main-thread animation competing with page work | Move it to CSS or WAAPI; see [Where it runs](#where-it-runs) |
| Motion `x`/`y` drops frames | Old Motion version runs shorthands on the main thread | Upgrade, or animate the full `transform` string |
| Hand-rolled animation drops frames in React | `setState` every frame | Write `ref.current.style.transform` or a motion value |
| Drag gets laggier as the list grows | Inherited CSS variable restyles every descendant | Set `transform` on the element directly |
| Long list scrolls or animates slowly | Too many nodes | Virtualize: render only what is visible |
| Blur transition lags (especially Safari) | Animated `filter: blur()` | Remove it; cross-fade with `opacity` |
| Unexpected properties animate | `transition: all` | List exact properties |
| Element shifts 1px as motion starts or ends | Layer promotion mid-animation | `will-change: transform`, only once you see it |

## Frame budget

60fps gives the browser **16.7ms** per frame; a 120Hz screen (most phones, many laptops) gives **8ms**. Design against the smaller number. A layout recalculation on a complex page can take over 100ms: not one missed frame, a dozen.

Two things decide whether a frame lands: **what you animate** (cost per frame) and **where it runs** (whether other work can block it).

## What you animate

The browser runs up to three steps per visual change: **layout** (size and position of every element), **paint** (draw into layers), **composite** (place layers on screen). Each property enters at one point, and costs differ by an order of magnitude:

| Tier | Properties | Cost |
| --- | --- | --- |
| Composite only | `transform`, `opacity` | Cheapest; the element can sit on its own layer |
| Paint + composite | `box-shadow`, `border-radius`, `color`, `background-color` | Redraw every frame |
| Layout + paint + composite | `width`, `height`, `padding`, `margin`, `top`, `left`, `border-width` | Most expensive; one growing element can move everything around it |

Swap down to the composite tier:

| Instead of | Animate |
| --- | --- |
| `width` / `height` / `padding` to grow or shrink | `scale()` (or a FLIP layout animation, which uses `transform`) |
| `top` / `left` / `margin` to move | `translate()` (percentages are relative to the element's own size) |
| `display` / `visibility` swap | `opacity`, then set `visibility: hidden` when it ends so it stops taking clicks |
| `box-shadow` | A pseudo-element carrying the final shadow, fading its `opacity` |
| `background-color` / `color` | Two stacked layers, cross-fading `opacity`; or change instantly |
| `filter: blur()` | `opacity` cross-fade; keep any blur static unless it is a flagged exception |

Layout properties also move the wrong things: animating a sidebar's `margin-left` re-lays out the content beside it every frame; `translateX` does not. Even when a layout animation looks fine on one element, `scale()` cannot regress on a slower device, so use it.

## Where it runs

**JavaScript always runs on the main thread.** An animation driven by `requestAnimationFrame` competes with everything else the page is doing; when that work runs long, the frame is late.

| Driver | Thread |
| --- | --- |
| JS + `requestAnimationFrame` (GSAP, Motion layout animations) | Main thread, always |
| Web Animations API (`element.animate()`, Motion's `animate()` and `motion/react` components) | Can be hardware-accelerated |
| CSS transitions and keyframes | Can be hardware-accelerated |

Hardware acceleration runs the animation off the main thread, so it stays smooth whatever JavaScript is doing. "JS" and "main thread" are not synonyms: a library that hands off to WAAPI can be accelerated; a rAF loop cannot. `transform` and `opacity` are reliably accelerated.

**Watch for motion that plays while the page does heavy work**: page transitions, tab indicators during navigation, anything alongside fetching or hydration. A dashboard tab indicator built as a shared layout animation dropped frames because the next page loaded at the same moment; moving it to a CSS animation fixed it.

In Motion, `opacity`, `transform`, `clip-path` and `filter` hand off to WAAPI. Current versions also accelerate the `x`, `y`, `scale` and `rotate` shorthands; older versions ran them on the main thread, so check the installed version and, if old, upgrade or animate the full `transform` string:

```jsx
<motion.div animate={{ x: 100 }} />                          // accelerated in current Motion only
<motion.div animate={{ transform: "translateX(100px)" }} />  // accelerated in every version
```

These stay on the main thread in every version: layout animations (`layout`, `layoutId`), `onUpdate`, `transformTemplate`, inertia, and values driven every frame by a motion value (drag, `useTransform`).

**Acceleration is progressive enhancement.** Browsers silently decline it under conditions that change between versions (Chrome historically skipped percentage transforms). That is not a reason to stop using `translateY(100%)`: percentages are correct for elements of unknown size, such as toasts and drawers.

### React: do not animate through state

Animation libraries animate outside React's render cycle, so they are fine. The trap is a hand-rolled animation that calls `setState` every frame: the re-render alone blows the budget.

```jsx
setY(nextY);                                            // drops frames: one re-render per frame
ref.current.style.transform = `translateY(${nextY}px)`; // smooth: no re-render
y.set(nextY);                                           // smooth: Motion value
```

Look for state updates inside `requestAnimationFrame`, `pointermove`, `scroll` and drag handlers.

## Traps that look correct

Both use `transform` and still drop frames.

**Inherited CSS variables.** A drawer's drag got laggy once it held more than about 20 items, with no re-renders: the drag distance went through a custom property that `translateY()` read.

```js
const slow = { "--swipe-amount": `${distance}px` };          // restyles every descendant, every frame
const fast = { transform: `translateY(${distance}px)` };     // touches only this element
```

Custom properties inherit, so changing one on a parent recalculates styles for every child. Suspect this whenever a `transform` animation degrades as content grows.

**Blur.** `filter: blur()` gets expensive fast, especially in Safari. The house default never animates it. When diagnosing existing code that keeps an animated blur, anything over 20px is a likely cause; 2 to 5px is the most a cross-fade ever needs.

## will-change

A browser may hand an animation from CPU to GPU mid-flight, and the hand-off can shift the element by a pixel at the start or end. `will-change: transform` promotes it up front.

Add it **only once you see the shift or have measured dropped frames.** Browsers already promote elements animating `transform` or `opacity`, so on the common path it does nothing, and every promoted layer costs GPU memory. Put it on the element that animates, never on `*` or large containers. It earns its place on an expensive paint, such as a large static blurred or filtered element; keep that layer small.

## CSS or JavaScript

Neither is forbidden. Main-thread animation only suffers when the page is busy during it.

- **CSS (or WAAPI)** for simple state changes and anything that plays during navigation, fetching or hydration.
- **Motion** when you need what CSS cannot do: exit animations for unmounted components, shared layout animations, interruptible gesture-driven motion. Springs are for drag and gestures only; everything else uses ease-out `cubic-bezier(0.23, 1, 0.32, 1)`.

## Workflow

### 1. Find what animates

List every animation in scope:

| Element | Driver | Properties | Plays during |
| --- | --- | --- | --- |
| Tab indicator | `motion/react` `layoutId` | layout | route change |
| Drawer | CSS transition | `transform` | user drag |
| Card hover | CSS transition | `all` (expands to `box-shadow`, `padding`) | hover |

Expand `transition: all` and Motion shorthands into what they actually animate.

### 2. Diagnose

Work down this list; it is ordered by how often each is the cause.

1. **Which properties animate?** Layout properties first, then `box-shadow`, `border-radius` and `filter`, which do not look like layout and are easy to miss.
2. **Does the jank coincide with the page being busy?** Navigation, fetching, hydration, a long task. Move the animation to CSS or WAAPI.
3. **Is React re-rendering per frame?** State updates in rAF, pointer or scroll handlers.
4. **Does it get worse as content grows?** An inherited custom property, or too many nodes animating at once (virtualize long lists).
5. **Old Motion version** running `x`/`y`/`scale` on the main thread?
6. **Any animated `blur()`?**
7. **Still shifting or stuttering?** Only now add `will-change: transform` to the animating element.

### 3. Verify

Confirm with a recording, not by feel: the DevTools Performance panel for dropped frames and long tasks, the Animations panel to slow motion down. Profile on a real mid-range phone over remote debugging when possible. Desktop CPU throttling models a slow CPU, not a weak GPU or a small memory budget, so say so when it is the only evidence. If no recording ran, report the finding as `from code` and name the recording that would confirm it.

### 4. Report

```
**[Element]**: `file.tsx:42`
Cause: [one cause from the diagnose list]
Before: `transition: all 200ms` (animates `padding`, triggers layout)
After: `transition: transform 160ms cubic-bezier(0.23, 1, 0.32, 1)` with `scale(0.97)`
Verified: from code | measured on <device/browser> | needs a device recording
```

Order findings by cost: layout before paint, busy main thread before idle. Then stop; apply fixes when asked.

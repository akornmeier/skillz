# Motion standards

Canonical values and rules for build, review, and planning modes. Cite them in findings instead of approximating. Copy exact values into plans and deviate only with a stated reason. Existing project tokens win when they exist.

## Contents

- [Frequency and stance](#frequency-and-stance)
- [Easing](#easing)
- [Duration](#duration)
- [Physicality and origin](#physicality-and-origin)
- [Interruptibility and exit](#interruptibility-and-exit)
- [Springs and gestures](#springs-and-gestures)
- [Performance](#performance)
- [Accessibility](#accessibility)
- [Review blockers](#review-blockers)
- [Verification](#verification)

## Frequency and stance

House stance is polished. Pressables get press feedback, pointer devices get hover feedback, and menus, popovers, dialogs, drawers, and toasts animate enter and exit. Missing baseline feedback is a finding.

| Frequency | Rule |
| --- | --- |
| 100+ times a day, or keyboard-initiated | Instant or near-instant; no entrance travel |
| Tens of times a day (hover, list navigation) | Subtle and fast only |
| Occasional (menus, modals, drawers, toasts) | Standard enter and exit |
| Rare or first-time (onboarding, celebration) | Delight allowed |

Valid purposes: feedback, spatial consistency, state indication, explanation, and preventing a jarring change, plus delight at the rare tier only. A flourish with no purpose on a frequently seen element is a finding; its baseline feedback stays.

## Easing

These are **house defaults**, not platform laws. Built-in CSS keywords are too weak for UI motion; use these curves:

```css
--ease-out: cubic-bezier(0.23, 1, 0.32, 1);     /* enter, exit, press */
--ease-in-out: cubic-bezier(0.77, 0, 0.175, 1); /* on-screen move or morph */
--ease-drawer: cubic-bezier(0.32, 0.72, 0, 1);  /* iOS-like drawer or sheet */
```

| Situation | Easing |
| --- | --- |
| Entering or exiting | `--ease-out` |
| Element already on screen moving or morphing | `--ease-in-out` |
| Hover or color change | `ease` |
| Constant motion (marquee, progress fill) | `linear` |
| Anything else | `--ease-out` |

Avoid `ease-in` for UI. It starts slow and delays the moment the user is watching, so a 300ms `ease-in` dropdown feels slower than a 300ms `ease-out` one. Never invent or approximate a curve. When these do not fit, take one from easing.dev or easings.co.

## Duration

| Element | Starting range |
| --- | --- |
| Press feedback | 100 to 160ms |
| Tooltip or small popover | 125 to 200ms |
| Menu, dropdown, or select | 150 to 250ms |
| Modal, drawer, or sheet | 200 to 500ms |
| Marketing or explanation | Context-dependent |

- Keep routine UI under 300ms. Modals, drawers, sheets, and toasts are the documented exceptions when distance and context justify it.
- Exit runs faster than enter, for example enter 250ms and exit 200ms.
- Hold to confirm: the press phase is slow and `linear` (about 2s, because it is a progress indicator); release snaps back in 200ms `--ease-out`.
- Toasts may exceed 300ms when the motion needs it; Sonner's tuned 400ms `ease` is the reference.
- Stagger group entrances 30 to 80ms apart, with non-uniform gaps and one entrance per container. Never block interaction while a stagger plays.

## Physicality and origin

- Entrances start near final size, `scale(0.9)` to `scale(0.97)` with `opacity: 0`, never `scale(0)`.
- Every pressable element gets `transform: scale(0.97)` on `:active` (range 0.95 to 0.98) with `transition: transform 160ms var(--ease-out)`. `:active` is a real press on touch, so it needs no hover gating.
- Hover feedback stays small (`scale(1.02)`, or a color or shadow shift), uses `ease`, and is gated to pointer devices.
- Trigger-anchored surfaces (popover, dropdown, menu, tooltip) scale from the component library's computed origin. Radix exposes a per-primitive variable such as `var(--radix-popover-content-transform-origin)`; Base UI exposes `var(--transform-origin)`. Confirm the exact primitive.
- Centered modals keep `transform-origin: center`.
- `translate()` percentages are relative to the element itself: `translateY(100%)` hides a sheet by its own height. Prefer them over hardcoded pixel offsets.

## Interruptibility and exit

- Rapidly triggered state (toasts, toggles, anything fired twice a second) uses CSS transitions, which retarget from the current value. Keyframes restart from zero; keep them for predetermined, run-once motion.
- Exit along the entry path: a toast that enters from the bottom leaves through the bottom.
- Never lock input until motion completes.
- `@starting-style` handles mount entry without JS where browser support allows. Otherwise use the framework's presence mechanism or a `data-mounted` flag set after first render.

## Springs and gestures

Springs are only for drag, gestures, and the momentum after a gesture. Everything else uses the curves above. The spring must start from the live value and carry release velocity; verify both in the chosen library.

Safe spring starting point:

```js
{ type: "spring", visualDuration: 0.5, bounce: 0.2 }
```

- Keep `bounce` between 0.1 and 0.3, visible only as gesture momentum such as drag-to-dismiss.
- Physics-form configs overshoot more than they look: `{ mass: 1, stiffness: 100, damping: 10 }` has a damping ratio of 0.5, about 16% overshoot from rest. Raise damping for subtle UI.
- Dismiss on distance or velocity, so a quick flick is enough. `Math.abs(distance) / elapsedMs > 0.11` is a starting threshold that needs device testing.
- Capture the pointer once drag begins, ignore additional pointers, preserve the grab offset, and apply progressive resistance beyond boundaries instead of a hard stop.

## Performance

`transform` and `opacity` are the preferred default because browsers can often composite them without layout or paint. This is a **strong default**, not a guarantee. Profile the target browser and workload.

- Never `transition: all`. Name the properties.
- Layout properties (`width`, `height`, `margin`, `padding`, `top`, `left`) re-run layout every frame, and `clip-path` and `filter` repaint. The house rule is `transform` and `opacity` only. When a design seems to need another property, find a transform or opacity equivalent, or propose it as a flagged exception with a stated reason.
- Do not drive a child's transform through a CSS variable on its parent; every descendant recalculates style. Set `transform` on the element itself.
- Keep any `filter: blur()` under 20px, and animate it only as a flagged exception. Heavy blur is expensive, especially in Safari.
- Remove `will-change` and extra layers once motion ends.
- Use CSS or WAAPI for predetermined motion, which can stay smooth while the main thread is busy. Use JS for dynamic or interruptible motion. Replace `requestAnimationFrame` work that CSS or WAAPI could express.
- Motion (motion.dev): from `motion` 14.2, `x`, `y`, `scale`, and `rotate` on HTML elements are hardware-accelerated; earlier versions run them on the main thread, so upgrade or animate a full `transform` string. Layout animations (`layout`, `layoutId`), `onUpdate`, `transformTemplate`, inertia, and values written every frame (drag, `useTransform`) run on the main thread in every version. Check the installed version before flagging.

Do not claim all CSS or WAAPI animation is compositor-only. Do not claim a library is slow without checking its version and a measured trace.

## Accessibility

Reduced motion gets a gentler equivalent, never zero feedback. Keep opacity and color changes that aid comprehension; remove travel, parallax, elastic overshoot, and viewport-scale motion. Reduced-motion handling and hover gating ship with the animation, not as a follow-up.

```css
@media (prefers-reduced-motion: reduce) {
  .moving-surface {
    transform: none;
    transition: opacity 200ms ease;
  }
}

@media (hover: hover) and (pointer: fine) {
  .control:hover {
    transform: scale(1.02);
  }
}
```

```jsx
const reduce = useReducedMotion();
const closedX = reduce ? 0 : "-100%"; // the opacity fade still runs
```

Gate hover motion so touch taps do not leave false hover states. Test keyboard use, focus visibility, zoom, and contrast separately from motion preference.

## Review blockers

| Finding | Fix |
| --- | --- |
| `transition: all` | Name exact properties: `transition: transform 200ms var(--ease-out)` |
| Entrance from `scale(0)` | `scale(0.95)` with `opacity: 0` |
| `ease-in` on UI, or a built-in keyword on deliberate motion | The matching house curve |
| Invented or approximated curve or duration | A project token or a house value |
| Pressable with no `:active` feedback | `scale(0.97)` at 160ms `--ease-out` |
| Menu, popover, or dialog that appears or vanishes with no transition | Enter and exit with `--ease-out` within budget |
| Travel on a keyboard-initiated or 100+ a day action | Instant or near-instant |
| Routine UI over 300ms with no stated reason | 150 to 250ms |
| Exit as slow as, or slower than, enter | Shorten the exit |
| `transform-origin: center` on a trigger-anchored surface | The primitive's origin variable (modals exempt) |
| Keyframes on toasts, toggles, or rapidly retriggered state | CSS transition |
| Spring on non-gesture UI | House curve and duration |
| Any property besides `transform` and `opacity` animated without a flagged reason | A `transform` or `opacity` equivalent |
| Motion `x`/`y`/`scale` under load before 14.2 | Upgrade, or a full `transform` string |
| Ungated `:hover` motion | `@media (hover: hover) and (pointer: fine)` |
| No reduced-motion handling, or reduced motion removes all feedback | A gentler equivalent, usually opacity |
| A group entrance where every item appears at once | 30 to 80ms non-uniform stagger |
| Smoothness claimed without rendering | Mark visual and performance checks "not run" |

## Verification

- Inspect at normal speed first, then at 2 to 5x duration or in the DevTools Animations panel. Check origin, the ends of the easing, and whether coordinated properties stay in sync. Slow motion finds discontinuities but does not replace normal-speed judgment.
- Step frame by frame when opacity, transform, blur, or color drift apart.
- Spam reversible controls and interrupt gestures mid-flight.
- Toggle reduced motion in browser tooling.
- Test pointer gestures on representative real hardware when touch feel matters, for example by loading the dev server over the LAN with Safari remote devtools attached.
- Use a performance trace for frame or compositor claims.
- When feel is uncertain, look again the next day.
- Record which checks ran. Unrun visual checks stay "not run."

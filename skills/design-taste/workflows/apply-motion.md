# Apply motion

Use for implementation, tuning, and debugging. Source edits require user implementation intent. Make the call: pick one motion, state the reason in one line, and write the code. Do not offer a menu of options.

## Contents

- [Workflow](#workflow)
- [Decision order](#decision-order)
- [Common recipes](#common-recipes)
- [Never ship](#never-ship)
- [Debugging](#debugging)
- [Report](#report)

## Workflow

1. Identify interaction, trigger, frequency, purpose, input methods, and current behavior.
2. Inspect existing tokens, component primitives, motion libraries, and reduced-motion conventions. Extend them instead of adding a parallel system. If the request needs a component (menu, dialog, toast, drawer) rather than an animation, use the project's accessible primitive; do not hand-roll one without focus management.
3. Walk the [decision order](#decision-order) in sequence. Frequency and purpose gate everything after them.
4. Define a verification gate before editing. Include one mechanical check and only the visual or device checks available in the environment.
5. Implement the smallest change. Reduced-motion handling and hover gating ship in the same change, not as a follow-up. Preserve interruptibility, live-state continuity, origin, and input during transitions.
6. Run the focused mechanical check, then the [never ship](#never-ship) self-check. Use browser evidence for feel, reduced motion, touch, or performance claims.
7. Report as described in [Report](#report).

## Decision order

### 1. Frequency

| Frequency | Decision |
| --- | --- |
| Keyboard-driven (shortcut, command palette toggle, arrow-key or focus navigation) | Instant or near-instant: no movement or scale, at most a brief opacity change |
| 100+ times a day (core navigation, tab switches, list rows) | Same as keyboard-driven |
| Tens of times a day (hover, frequent toggles) | Subtle feedback at the short end of the timing range |
| Occasional (menus, dialogs, drawers, toasts) | Standard enter and exit |
| Rare or first-time (onboarding, success, completion) | Room for more expression |

House stance is polished: every interactive element gets subtle feedback (press, hover on pointer devices only, enter and exit for menus and dialogs). Removing motion is the answer only for the first two rows or for motion that fails step 2. When a request asks for showy motion on a keyboard-driven or high-frequency action, say so plainly and keep the response immediate.

### 2. Purpose

Name one before continuing: feedback, spatial consistency, state indication, preventing a jarring change, explanation (marketing or onboarding only), or delight (rare tier only). If none applies, do not build it. Data the user is reading or acting on does not move for style.

### 3. Tool

Take the cheapest tool that fits:

| Need | Tool |
| --- | --- |
| Press, hover, or a class or attribute toggle | CSS transition |
| Entry on mount without JS state | CSS `@starting-style` |
| Predetermined motion that must stay smooth while the page is busy | CSS animation on `transform` and `opacity` |
| Programmatic control without a library | WAAPI (`element.animate()`) |
| Drag, gestures, exit that must delay unmount, layout animation | The project's motion library |

Do not install a motion library for a fade. Use CSS or WAAPI for predetermined motion and JS for dynamic, interruptible motion; confirm main-thread costs with a trace before claiming either is faster.

### 4. Properties

- Animate `transform` and `opacity` only. Never `transition: all`; name each property. If the design seems to need `height`, `clip-path`, `filter`, or a layout property, find a transform or opacity equivalent, or flag the tradeoff to the user instead of shipping it.
- Never enter from `scale(0)`. Start near final size (`scale(0.9)` to `scale(0.97)`) with `opacity: 0`.
- Trigger-anchored surfaces (popover, dropdown, menu, tooltip) use the primitive's computed origin variable. Centered modals stay centered.
- Prefer percentage `translate()` (relative to the element's own size, for example `translateY(100%)`) over hard-coded pixel offsets.
- Set `transform` on the animated element directly. Do not drive child transforms from a parent CSS variable.
- Before relying on motion-library shorthands (`x`, `y`, `scale`) on a busy page, check the installed version's acceleration behavior; a full `transform` string is the safe form.

### 5. Easing, duration, spring

- Default curve: `--ease-out: cubic-bezier(0.23, 1, 0.32, 1)`. Take other curves from project tokens or the loaded motion standards; never hand-roll or approximate one.
- Never `ease-in` on UI. Never a built-in keyword curve on deliberate motion.
- Press 100 to 160ms, menus 150 to 250ms, routine UI under 300ms. Modals, drawers, sheets, and toasts are the only routine exceptions.
- Springs are for drag and gestures only. Start from the live value, carry release velocity, and keep visible bounce for drag-to-dismiss.

### 6. Interruption and exit

- Use transitions, not keyframes, for anything a user can fire twice in a second (toasts, toggles, menus). Transitions retarget from the current value; keyframes restart from zero.
- Exit the way it entered: a toast that slides in from the bottom leaves through the bottom.
- Use asymmetric timing where the user is deciding: slow the deliberate phase (hold-to-confirm runs linear over the hold), snap the system response (release returns in about 200ms with `--ease-out`).
- Never lock input until motion completes.

### 7. Reduced motion and pointer gating

Ship both with the animation. Reduced motion gets a gentler equivalent, never zero feedback: keep opacity, drop translate, scale, parallax, and overshoot. Wrap hover motion in `@media (hover: hover) and (pointer: fine)`. In JS, branch target values on the library's reduced-motion hook.

## Common recipes

```css
/* Press feedback: every pressable control (polished default) */
.button {
  transition: transform 160ms var(--ease-out);
}
.button:active {
  transform: scale(0.97);
}
```

```css
/* Entry without a mount effect */
.popover {
  opacity: 1;
  transform: scale(1);
  transform-origin: var(--radix-popover-content-transform-origin);
  transition: opacity 180ms var(--ease-out), transform 180ms var(--ease-out);

  @starting-style {
    opacity: 0;
    transform: scale(0.95);
  }
}

@media (prefers-reduced-motion: reduce) {
  .popover {
    transform: none;
    transition: opacity 180ms var(--ease-out);
  }
}
```

Use the primitive's real state attributes and origin variable. Keep centered modals centered.

For crossfades that visibly double-expose content, fix timing, overlap, and layout first (for example, shorten the outgoing fade). A blur bridge animates `filter`, which is outside the transform-and-opacity rule; propose it only as a flagged exception that needs browser testing.

For gesture interactions, preserve pointer offset, capture the pointer, track a short velocity history, project momentum when choosing a snap point, and hand release velocity to the spring if the library supports it. Never lock input until an animation completes.

## Never ship

| Never | Instead |
| --- | --- |
| `transition: all` | Name the exact properties |
| `scale(0)` entrance | `scale(0.95)` plus `opacity: 0` |
| `ease-in` or a built-in keyword curve on UI | `cubic-bezier(0.23, 1, 0.32, 1)` or the project token |
| Movement or scale on a keyboard-driven or 100+ a day action | Instant or near-instant |
| Routine UI over 300ms with no stated reason | 150 to 250ms |
| Centered origin on a trigger-anchored surface | The primitive's origin variable (centered modals exempt) |
| Keyframes on toasts, toggles, or rapidly retriggered elements | CSS transitions |
| Animated layout, paint, or filter properties | `transform` and `opacity` |
| Ungated `:hover` motion | `@media (hover: hover) and (pointer: fine)` |
| Missing reduced-motion handling, or a branch that removes all feedback | A gentler equivalent |
| A pressable control, menu, or dialog with no feedback | Press, pointer hover, or enter and exit |
| A group that enters all at once | 30 to 80ms stagger that never blocks input |
| Input blocked until motion completes | Interruptible motion |

## Debugging

- Increase duration temporarily, play at 2 to 5 times duration, or use DevTools animation playback controls to find origin, easing, and coordination errors.
- Step frame by frame when two properties drift.
- Interrupt the animation repeatedly and reverse direction.
- Compare reduced-motion behavior with default behavior.
- Trace representative workload before making frame-rate or compositor claims.

## Report

The code is the deliverable. Keep the report to a few lines:

- **Gate result:** frequency tier and named purpose. If part of the request was declined, say which part and why.
- **Ingredients:** tool, properties, curve, and duration or spring config, one line each.
- **Changes and checks:** exact files changed, checks run, and checks not run.
- **Feel check:** when the result depends on feel that code cannot settle (a crossfade, a spring, a gesture), name the check (slowed playback, frame stepping, real-device touch) and mark it `not run` unless it ran.

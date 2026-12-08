# Apple-inspired fluid interface design

Guidance distilled from Apple's WWDC design talks, chiefly *Designing Fluid Interfaces* (2018), and translated to the web (CSS, Pointer Events, `requestAnimationFrame`, Motion). Treat platform values and library mappings as starting points; confirm current APIs, browser support, and behavior before implementation.

House defaults win wherever an Apple example disagrees: curves for everything except direct manipulation and the settle after a gesture, `transform` and `opacity` only, a gentler equivalent under reduced motion, and hover gated to `(hover: hover) and (pointer: fine)`. Shared timing and easing values live in the motion standards reference. Gesture build code (tracking, velocity sampling, projection, rubber-banding) lives in the gestures reference; this file keeps the reasoning and Apple's values.

## Contents

- [Core model](#core-model)
- [Response](#response)
- [Direct manipulation](#direct-manipulation)
- [Interruptibility](#interruptibility)
- [Springs: damping and response](#springs-damping-and-response)
- [Velocity handoff and momentum](#velocity-handoff-and-momentum)
- [Boundaries and gesture intent](#boundaries-and-gesture-intent)
- [Spatial consistency](#spatial-consistency)
- [Frame-level smoothness](#frame-level-smoothness)
- [Materials and depth](#materials-and-depth)
- [Multimodal feedback](#multimodal-feedback)
- [Accessibility](#accessibility)
- [Typography](#typography)
- [Design foundations](#design-foundations)
- [Process and verification](#process-and-verification)
- [Quick reference](#quick-reference)

## Core model

An interface feels alive when motion starts from the current on-screen value, inherits the user's velocity, projects momentum forward, and can be grabbed and reversed at any instant. It behaves like the physical world: responds instantly, moves continuously, carries momentum, resists at boundaries, and can be redirected mid-motion.

Apple frames design as serving four human needs: safety and predictability, understanding, achievement, and joy. Motion earns its place only when it serves one of them without delaying action.

## Response

The moment lag appears, the feeling of directness falls off a cliff.

- Acknowledge on `pointerdown`, not release. Commit the action at the semantic event (`pointerup`, `click`).
- Audit every latency on the input path: debounces, artificial timers, waiting for a transition, double-tap delays. Anything not essential is a regression.
- Feedback is continuous during the interaction. A drag, slider, or drawer tracks the pointer the whole way, never animating only once the gesture ends.

```css
.button { transition: transform 160ms cubic-bezier(0.23, 1, 0.32, 1); }
.button:active { transform: scale(0.97); transition-duration: 100ms; } /* press: 100 to 160ms */
```

## Direct manipulation

"Touch and content should move together." A dragged element stays glued to the finger and keeps the offset from where it was grabbed; snapping its center to the pointer breaks the illusion. Use pointer capture once drag intent is clear, keep a short timestamped position history for release velocity, and never run a transition or spring while the pointer is down.

## Interruptibility

"The thought and the gesture happen in parallel." This is the single most important principle.

- Every animation can be grabbed and reversed mid-flight. A closing sheet the user grabs again follows the finger; it does not finish closing first.
- Never lock out input during a transition.
- Always animate from the presentation (live) value, never the logical target. Starting from the target causes a visible jump.
- Never use `@keyframes` for anything gesture-driven; keyframes cannot be caught and reversed smoothly.
- When a gesture reverses, blend velocity instead of hard-cutting it. Swapping one animation for another creates a velocity discontinuity, a "brick wall". iOS does this with additive animations; on the web, pick a spring that retargets from the current velocity.
- Decompose 2D motion into independent X and Y springs. One spring on a 2D distance desyncs when the axes move at different speeds.
- Non-gesture state changes (menus, toggles, popovers) use CSS transitions with the house curves. Transitions retarget from the current value when spammed, which is enough when no velocity is involved.

## Springs: damping and response

A fixed-duration animation cannot respond to new input; a spring can, because new input only changes its target. Apple replaced mass, stiffness, and damping with two designer-facing parameters:

- **Damping ratio** controls overshoot. `1.0` is critically damped: a smooth settle with no bounce. Below `1.0` the value overshoots and oscillates.
- **Response** is how quickly the value approaches its target, in seconds. Lower is snappier. It is not a duration: a spring's settle time emerges from its parameters.

House scope: springs drive direct manipulation and the settle or momentum after a gesture, nothing else. A menu or modal opened by a button uses a curve (`cubic-bezier(0.23, 1, 0.32, 1)`; drawers `cubic-bezier(0.32, 0.72, 0, 1)`).

- Settle after a slow drag or snap-back: damping `1.0`.
- Settle after a flick or throw: damping about `0.8`. Overshoot on a card you flicked feels right; on a menu that faded in it feels wrong.

| Interaction | Damping | Response |
| --- | ---: | ---: |
| Move or reposition (for example picture-in-picture) | `1.0` | `0.4` |
| Rotation | `0.8` | `0.4` |
| Drawer or sheet | `0.8` | `0.3` |

Web mapping: Motion's `bounce` plus `visualDuration` is the closest analogue to damping ratio plus response. Motion's `damping` field is a physics coefficient, not Apple's ratio. Current Motion docs say a `duration` spring lasts exactly its duration and ignores velocity, while `visualDuration` incorporates it, so use `visualDuration` for gesture handoff. Verify against the installed version and check reversal visually.

```js
import { animate } from "motion"

// Slow drag released: critically damped settle
animate(el, { y: 0 }, { type: "spring", bounce: 0, visualDuration: 0.4, velocity })
// Flick released: slight bounce, only because the gesture carried momentum
animate(el, { y: target }, { type: "spring", bounce: 0.2, visualDuration: 0.4, velocity })
```

## Velocity handoff and momentum

When a gesture ends, the animation continues at the finger's exact velocity, so there is no seam between dragging and animating. This detail most separates fluid from fine.

- Pass the release velocity as the spring's initial velocity. Motion takes absolute px/s. APIs that want relative velocity need `gestureVelocity / (target - current)`: an element at `y = 50` heading to `150` with the finger at 50 px/s starts at `0.5`. Guard near-zero distance.
- "Take a small input and make a big output." Don't snap to the boundary nearest the release point. Project where the flick would rest, the way scrolling decelerates, then snap to the target nearest that projection: `current + (v / 1000) * d / (1 - d)` with `d` about `0.998` (`0.99` is snappier). This exponential-decay form is Apple's sample code; the textbook `v^2 / (2 * deceleration)` is not what ships.

## Boundaries and gesture intent

- At an edge, resist progressively instead of stopping hard. A hard stop reads as frozen; continuous resistance reads as "responsive, but there's nothing more here".
- Tap: highlight on touch-down, commit on touch-up, with about 10px of slop. Allow cancel by dragging away and re-arming by dragging back.
- Drag or swipe: require about 10px of movement before committing to a direction, then track 1:1.
- Detect plausible gestures in parallel from the first move, then cancel the losers confidently. Avoid recognizers that report only a final state.
- Double-tap detection delays every single tap; pay that cost only where double tap exists.
- Ignore extra pointers unless multi-touch is intentional.

## Spatial consistency

"If something disappears one way, we expect it to emerge from where it came."

- Enter and exit along the same path. A panel that slides in from the right dismisses to the right.
- Anchor menus, popovers, and sheets to their trigger with `transform-origin`, so the relationship between button and content is obvious. Viewport-centered modals stay centered.
- Hint in the direction of the gesture. People predict an end state from a trajectory, so intermediate frames should point at the outcome (Control Center modules grow up and out toward the finger) rather than interpolate blindly.

## Frame-level smoothness

Smoothness is about what is in the frames, not only the frame rate.

- For very fast motion, a subtle stretch along the direction of travel (`scale`) encodes speed better than a sharp streak. Apple also uses motion blur; on the web prefer the stretch, because animated filters leave transform and opacity.
- `requestAnimationFrame` is the web's display-synced clock (Apple's is `CADisplayLink`). Animate `transform` and `opacity`, and add `will-change` only after measuring a layer shift or dropped frames.

## Materials and depth

Translucent materials form a floating functional layer that adds structure without stealing focus. On the web, approximate them with `backdrop-filter`.

- Build nav bars, toolbars, and sheets as translucent layers with content scrolling underneath, not opaque strips that consume a fixed band.
- Material weight encodes hierarchy: heavier, darker materials separate structural regions such as sidebars; lighter ones draw attention to interactive elements. Never stack a light translucent surface on another; legibility collapses.
- Bigger surfaces read as thicker: stronger blur and a deeper shadow than small chips. Use a heavier shadow over busy content and a lighter one over plain backgrounds.
- Dim to focus, separate to keep flow. A modal task pairs its surface with a scrim and pushes the background back. A parallel, non-blocking panel uses translucency and offset without a scrim. Stacked sheets dim and push back each parent.
- Text over materials gets higher contrast, slightly heavier weight, and a small tracking bump, never flat gray. Put color on a solid layer, not the translucent foreground.
- Prefer scroll edge effects to hard dividers: fade a small gradient mask where content meets floating chrome, only where they overlap.
- Materialize on entry with `opacity` and `scale` (for example from `0.96`) so the surface reads as a material arriving, not a plain fade. Apple also animates blur radius; on the web keep the blur static, because animation stays on transform and opacity.
- Test `backdrop-filter` cost on representative hardware and ship a solid fallback.

```css
.toolbar {
  background: rgb(255 255 255 / 60%);
  backdrop-filter: blur(20px) saturate(180%);
  border-top: 1px solid rgb(255 255 255 / 40%); /* light catching the material's edge */
}
@supports not (backdrop-filter: blur(1px)) {
  .toolbar { background: rgb(255 255 255 / 92%); }
}
```

This is an example, not a token set.

## Multimodal feedback

Three rules from *Designing Audio-Haptic Experiences*:

1. **Causality.** It must be obvious what caused the feedback. Fire it on the causal event (the toggle flipping, the item snapping home) and match its character to the action's physicality.
2. **Harmony.** Visual, sound, and haptic land on the same frame. A CSS transition lagging the audio or haptic destroys the illusion.
3. **Utility.** Add feedback only where it earns its place: success, error, commit, snap. Over-feedback trains people to ignore all of it.

On the web, feature-detect `navigator.vibrate` (Safari lacks it), never autoplay sound, and let people turn sound off.

## Accessibility

Reduced motion means a gentler, non-vestibular equivalent, never zero feedback. Respond to three independent signals:

- **`prefers-reduced-motion: reduce`:** replace slides, springs, and parallax with short opacity crossfades or static changes. Drop overshoot. Keep opacity and color changes that aid comprehension, and keep direct-manipulation tracking.
- **`prefers-reduced-transparency: reduce`:** make materials frostier or solid: raise background opacity, drop the blur. Browser support varies, so the solid style must also work as the fallback.
- **`prefers-contrast: more`:** near-solid backgrounds with a defined, contrasting border.

Also avoid full-viewport moving backgrounds, slow looping oscillation near 0.2 Hz (one cycle per 5s), and abrupt brightness jumps; crossfade light and dark theme changes. Make large moving objects semi-transparent while they travel, and fade big surfaces out during a large reposition and back in once settled. Keyboard operation and visible focus stay independent of pointer motion.

```css
@media (prefers-reduced-motion: reduce) {
  .sheet { transform: none; transition: opacity 200ms ease; }
}
@media (prefers-reduced-transparency: reduce) {
  .toolbar { background: var(--surface-solid); backdrop-filter: none; }
}
@media (prefers-contrast: more) {
  .toolbar { background: var(--surface-solid); border: 1px solid var(--text); }
}
```

## Typography

From *The Details of UI Typography* (WWDC 2020). The house default is the system stack, `system-ui, sans-serif`, which renders SF Pro on Apple platforms and already ships optical sizes, tracking tables, and legibility tuning. Use a custom face only with a reason.

- Keep `font-optical-sizing: auto` so supporting browsers pick SF Pro's Text or Display cut per size.
- Tracking is size-specific, never one value. Display sizes take negative tracking (about `-0.02em`), body stays near `0`, small text gets slightly positive tracking. The system font may already apply size-specific tracking in Safari, so compare Safari and Chromium before adding `letter-spacing` and avoid tightening twice.
- Leading runs inverse to size: tight on headings (about `1.05` to `1.1`), comfortable on body (`1.4` to `1.6`). Loosen it for scripts with tall ascenders and descenders; tighten it for dense UI.
- Build hierarchy from size, weight, and leading as a set. Emphasize with weight: it adds presence without taking space.
- Respect the user's text size. Keep the root at `100%` and space in `rem` or `em` so layout scales with text. In iOS Safari, `font: -apple-system-body` follows Dynamic Type; it is WebKit-only, so keep the `rem` sizing as the fallback.

```css
:root { font: 100%/1.5 system-ui, sans-serif; } /* SF Pro on Apple platforms */
.display {
  font-size: clamp(2rem, 1.5rem + 2.5vw, 4rem);
  line-height: 1.05;
  letter-spacing: -0.02em; /* check against the system font's own tracking first */
  font-optical-sizing: auto;
}
```

## Design foundations

The craft above serves Apple's eight design principles (*Principles of Great Design*). Reason with these names:

1. **Purpose.** Make with intention and decide what not to build. Every feature spends the user's time, attention, and trust.
2. **Agency.** Keep people in control and offer choices. Back it with forgiveness: easy undo for slips, a confirmation only for truly destructive, irreversible actions, used sparingly.
3. **Responsibility.** Act in the user's interest. Ask for permissions at the right moment and only for what's needed. Anticipate misuse and harm, especially with AI, and cut a feature whose risk outweighs its value.
4. **Familiarity.** Build on what people know. Metaphors are neither too literal nor too abstract, and they honor their physics. Things that look the same behave the same and live in the same place. Break a familiar pattern only when you can show it is better, then test it.
5. **Flexibility.** Design for different devices, contexts, languages, expertise, and abilities. Quick touch on a phone differs from deep, precise work on a desktop. When no single layout fits, let people personalize.
6. **Simplicity, not minimalism.** Strip the unnecessary so the core purpose shines; hiding everything only looks simple. Be concise and clear, use hierarchy so the most important thing is most obvious, and show the common path first with advanced options one level deeper. Sometimes adding context simplifies (a scrubber that shows time remaining).
7. **Craft.** Every spacing, timing, and alignment value is a deliberate choice you can defend. Jittery scroll, misaligned icons, and layouts that break on rotation read as carelessness.
8. **Delight.** The result of getting the other seven right, not confetti on top. Decide the emotion (calm, confident, excited) and reinforce it in every decision.

Tactical rules that serve them:

- **Feedback comes in four kinds:** status, completion, warning, error. Confirm meaningful actions, expose ongoing status, warn before problems, and validate inline rather than on submit.
- **Wayfinding.** Every screen answers: where am I, where can I go, what's there, how do I get out. Never trap the user.
- **Grouping and mapping.** Proximity implies relationship. Place a control near what it affects and arrange controls to mirror what they change. A control that needs a label to explain it has weak mapping.
- **Specific labels beat safe generic ones.** Name navigation for its contents ("Progress", "Library"), not vague umbrellas ("Home").

## Process and verification

- Prototype interactively; an interactive demo is worth "a million static designs" and sets a concrete bar for the final build. Use `prototype` mode for throwaway variants.
- Design interaction and visuals together: "you shouldn't be able to tell where one ends and the other begins".
- Test with real people in real context. Review motion at normal speed and in slow motion or frame by frame.
- Interrupt and reverse gestures repeatedly. Compare slow drag, fast flick, cancellation, and boundary resistance.
- Use real touch hardware when velocity or haptics matter.
- Toggle reduced motion, reduced transparency, and increased contrast.
- Take a performance trace before claiming filter or gesture work is smooth. Record library versions and the checks that actually ran.

## Quick reference

| Need | Technique | Starting value |
| --- | --- | --- |
| Press feedback | Curve on pointer-down | `scale(0.97)`, 100 to 160ms, `cubic-bezier(0.23, 1, 0.32, 1)` |
| Button-driven open or close | Curve, not spring | ease-out above; drawer `cubic-bezier(0.32, 0.72, 0, 1)` |
| Settle after slow drag | Critically damped spring | damping `1.0`, response `0.3` to `0.4` |
| Settle after flick | Under-damped spring | damping about `0.8`, response `0.3` to `0.4` |
| Gesture to spring | Hand off release velocity | px/s, or `v / (target - current)` if normalized |
| Flick landing point | Project momentum | `current + (v / 1000) * d / (1 - d)`, `d` about `0.998` |
| Interrupt cleanly | Start from the live value | read the on-screen transform |
| Reversal | Carry velocity through retarget | spring that blends velocity |
| Boundary | Rubber-band | progressive resistance |
| Translucent chrome | `backdrop-filter` layer | content scrolls under; solid fallback |
| Type tracking | Size-specific | display about `-0.02em`, body near `0` |
| Reduced motion | Gentler equivalent | short opacity crossfade, no overshoot |

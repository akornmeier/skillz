# Gestures

How to build web drag, swipe, sheet, fling, and hold interactions that feel physical. While the pointer is down, the UI is the finger. The moment it lifts, physics finishes the motion. Every rule below follows from that split.

Springs belong here and nowhere else: direct manipulation and the settle or momentum right after a gesture. Button-driven open and close uses the house curves. Confirm library APIs against the installed version before relying on the examples.

## Contents

- [Build or reuse](#build-or-reuse)
- [Two phases](#two-phases)
- [Track phase](#track-phase)
- [Intent and thresholds](#intent-and-thresholds)
- [Release phase](#release-phase)
- [Momentum projection](#momentum-projection)
- [Rubber-banding](#rubber-banding)
- [Interruptibility](#interruptibility)
- [Linked values](#linked-values)
- [Motion drag props](#motion-drag-props)
- [CSS-only sheets](#css-only-sheets)
- [Hold gestures](#hold-gestures)
- [Spatial consistency](#spatial-consistency)
- [Touch checklist](#touch-checklist)
- [Reduced motion](#reduced-motion)
- [When it still feels wrong](#when-it-still-feels-wrong)

## Build or reuse

A drawer done right needs momentum dragging, backdrop opacity tied to drag progress, velocity-aware dismissal, snap points, focus trapping, Escape to close, and software-keyboard handling. That is weeks of edge cases.

- Bottom sheet or drawer: keep the project's existing primitive (for example Vaul). With none, default to Base UI Drawer (`@base-ui/react/drawer`), which ships swipe to dismiss (`swipeDirection`), `snapPoints`, and focus management.
- Hand-roll only what no primitive covers: swipe cards, custom drag to reorder, bespoke canvases.

## Two phases

Mixing the phases up is the most common cause of gestures that feel wrong.

```text
Is the pointer down?
├── Yes: TRACK. Position maps 1:1 to the pointer.
│        No easing, no duration, no spring, no CSS transition.
└── No:  RELEASE. Physics finishes the motion.
         A spring seeded with release velocity, or a CSS transition
         when the component is CSS-only. Never a keyframe animation.
```

## Track phase

- **1:1 means 1:1.** Drive position from a motion value (`useMotionValue`) or direct `transform` writes. A spring or transition while tracking makes the element trail the finger, like dragging through syrup.
- **Preserve the grab offset.** Move by the pointer delta from where the user grabbed; never snap the element's center to the pointer.
- **Write `transform` on the dragged element.** Never update a CSS variable on a parent every move: custom properties inherit, so each change restyles every descendant. This exact bug made Vaul's drag lag past about 20 list items until it set `transform` on the element.
- **No framework state per `pointermove`.** A re-render per move drops frames. Motion values and direct style writes bypass the render cycle.
- **Capture after intent.** Call `setPointerCapture` once the drag commits so tracking continues outside the element. Treat `pointercancel` as a release with zero velocity.
- **One pointer.** Ignore non-primary pointers unless multi-touch is the point.
- **Sample for velocity.** Keep `(position, timeStamp)` samples from the last 100ms.

```js
const THRESHOLD = 10 // px before a press becomes a drag
let drag = null

el.addEventListener("pointerdown", (e) => {
  if (!e.isPrimary || drag) return
  stopSettleAnimation() // interrupt: currentY now holds the live value
  drag = { id: e.pointerId, startY: e.clientY, originY: currentY, active: false, samples: [] }
})

el.addEventListener("pointermove", (e) => {
  if (e.pointerId !== drag?.id) return
  if (!drag.active) {
    if (Math.abs(e.clientY - drag.startY) < THRESHOLD) return
    drag.active = true
    drag.startY = e.clientY // re-anchor so the element doesn't jump by the threshold
    el.setPointerCapture(e.pointerId)
  }
  currentY = drag.originY + (e.clientY - drag.startY)
  el.style.transform = `translateY(${currentY}px)`
  drag.samples.push({ y: e.clientY, t: e.timeStamp })
})

function end(e, cancelled) {
  if (e.pointerId !== drag?.id) return
  const { active, samples } = drag
  drag = null
  if (active) settle(cancelled ? 0 : releaseVelocity(samples, e.timeStamp)) // release phase
}
// On window: a release outside the element before capture must still clear the drag
window.addEventListener("pointerup", (e) => end(e, false))
window.addEventListener("pointercancel", (e) => end(e, true))

function releaseVelocity(samples, now) {
  const recent = samples.filter((s) => now - s.t <= 100)
  if (recent.length < 2) return 0 // finger paused before lifting: no fling
  const a = recent[0], b = recent.at(-1)
  return ((b.y - a.y) / Math.max(b.t - a.t, 1)) * 1000 // px/s
}
```

## Intent and thresholds

- Require about 10px of movement (hysteresis) before committing to a drag, then track 1:1.
- Lock the axis at commit. A vertical sheet that sees mostly horizontal movement hands the gesture back to the page.
- Recognize every plausible gesture in parallel from the first move, then cancel the losers once intent is clear. Avoid recognizers that report only a final state (`swipeleft`-style events); they discard the continuous tracking that feedback needs.
- Tap: highlight on `pointerdown`, commit on `pointerup` inside the target. Allow about 10px of slop, cancel when the pointer drags away, re-arm when it returns.
- Pay the double-tap delay only where double tap exists. `touch-action: manipulation` removes the double-tap-zoom delay.
- Scrollable sheet: drag the sheet only when its content is scrolled to the top and the gesture moves down; otherwise let the content scroll.

## Release phase

- **Settle with a spring seeded with release velocity.** The element leaves the finger at the speed it was moving. A fixed-duration ease makes every fling land identically, which reads as fake.
- **Dismiss on distance OR velocity.** Passing about 40 to 50% of travel dismisses, and so does a fast flick over a short distance. Starting flick thresholds: release velocity above about 500 px/s, or average speed over the whole gesture `Math.abs(distance) / elapsedMs > 0.11` (px/ms). Tune on a real device. Distance-only thresholds make flicks feel ignored.
- **Bounce only after a drag.** A drag applies force, so a slight bounce on release feels physical. The same element closed by a button gets a curve and no bounce: no force was applied. Keep bounce at 0.1 to 0.3; small elements need a little more to read the same.
- **Snap back fast.** Below threshold, return quickly. A slow snap-back feels like the UI arguing in slow motion.
- **Check velocity units.** Motion takes absolute px/s in `velocity`. Some spring APIs want velocity relative to remaining distance: `v / (target - current)`. Guard near-zero distance.
- **Split 2D motion into independent X and Y springs.** One spring on a 2D distance desyncs when the axes move at different speeds.

## Momentum projection

Don't pick the snap point nearest the release position. Project where the flick would come to rest, then snap to the target nearest that projection. This is Apple's exponential-decay form from *Designing Fluid Interfaces*; the textbook `v^2 / (2 * deceleration)` is not what ships.

```js
// decelerationRate: 0.998 feels like normal scrolling, 0.99 is snappier
function project(velocity, decelerationRate = 0.998) {
  return ((velocity / 1000) * decelerationRate) / (1 - decelerationRate) // px
}

const projected = clamp(currentY + project(velocity), minY, maxY)
const target = nearestSnapPoint(projected)
animate(y, target, { type: "spring", visualDuration: 0.4, bounce: 0.15, velocity })
```

Treat `0.998` as a starting value and tune it per surface.

## Rubber-banding

Past a boundary, move a shrinking fraction of the pointer distance instead of stopping dead. A hard stop reads as frozen; resistance reads as "responsive, but nothing more here". Damp only the overshoot, then spring back to the bound on release with the release velocity.

```js
function rubberband(overshoot, dimension, constant = 0.55) {
  return (overshoot * dimension * constant) / (dimension + constant * Math.abs(overshoot))
}

const y = raw < minY ? minY - rubberband(minY - raw, height)
        : raw > maxY ? maxY + rubberband(raw - maxY, height)
        : raw
```

In Motion, `dragElastic` controls this (default `0.5`; `0.2` reads firmer).

## Interruptibility

The user must be able to catch a sheet mid-close and drag it back.

- On `pointerdown` during a settle, stop the animation and start tracking from the live value: a motion value's `get()`, or `new DOMMatrix(getComputedStyle(el).transform).m42` for translateY. Starting from the target value causes a visible jump.
- Never lock input while a settle runs.
- Never put `@keyframes` on anything a gesture can touch. Keyframes restart from zero and cannot be caught; Sonner's early CSS enter animation made toasts jump when a second toast arrived. CSS transitions retarget from the current value; springs retarget and keep velocity.
- On reversal, use a spring that carries velocity through the retarget. Replacing one animation with another hard-cuts velocity and feels like a brick wall.

## Linked values

An overlay fades and the page behind scales while the sheet moves. Derive them from drag progress instead of animating them separately:

```jsx
const y = useMotionValue(0)
const overlayOpacity = useTransform(y, [0, drawerHeight], [1, 0])
```

One source of truth keeps the overlay exactly as faded as the drawer is dismissed, including mid-gesture and on reversal. Two separate animations drift apart the moment a gesture is interrupted. Linked properties stay on `transform` and `opacity`.

## Motion drag props

```jsx
const y = useMotionValue(0)

<motion.div
  drag="y"
  style={{ y }}
  dragConstraints={{ top: 0 }}
  dragElastic={0.2}
  dragMomentum={false}
  onDragEnd={(event, info) => {
    if (info.offset.y > threshold || info.velocity.y > 500) dismiss()
    else animate(y, 0, { type: "spring", visualDuration: 0.4, bounce: 0.2, velocity: info.velocity.y })
  }}
/>
```

- `dragMomentum` is on by default: right for a flung card, wrong when the element should stop where the finger stops or when `onDragEnd` hands off to its own spring, as here.
- `dragConstraints` takes a bounds object or a ref.
- Prefer `visualDuration` over `duration` for gesture springs: current Motion docs say a `duration` spring lasts exactly its duration and does not incorporate velocity, while `visualDuration` does.

## CSS-only sheets

Base UI's Drawer is unstyled, so its motion is yours. For a full-width, edge-attached sheet, use the drawer curve over 500ms. The curve is very steep at the start, so 500ms still feels quick and lands with a spring-like settle.

```css
.DrawerPopup { transition: transform 500ms cubic-bezier(0.32, 0.72, 0, 1); }
.DrawerBackdrop { transition: opacity 500ms cubic-bezier(0.32, 0.72, 0, 1); }
.DrawerPopup[data-swiping] { transition: none; } /* never trail the finger */
```

- A small floating drawer that doesn't touch a screen edge takes about 200ms with the house ease-out, `cubic-bezier(0.23, 1, 0.32, 1)`. The 500ms timing only reads right on an edge-attached sheet.
- The component must feel like one entity. Height changes and content crossfades share the drawer's timing family; one slow sub-animation breaks the whole.
- Mark interactive children with `data-base-ui-swipe-ignore` so pressing them doesn't start a drag. On a child that drags along one axis, such as a horizontal chip row, set the value to `x` so vertical drags still move the drawer. Vaul uses `data-vaul-no-drag`.

## Hold gestures

Hold to delete and similar press-and-hold interactions are asymmetric.

- While held, animate with `linear`: the fill visualizes time, and time passes linearly. Any other curve lies about how long is left.
- Released early, snap back in about 200ms with the house ease-out.
- Fill with `transform: scaleX()` from `transform-origin: left`, not width or clip-path, to stay on transform and opacity.
- Commit from a timer started on press and cleared on release or `pointercancel`, matched to the hold duration. Not on `transitionend`: the early-release snap-back fires it too. Provide keyboard access (Space hold, or a non-hold confirmation), a clear label, and a non-motion state indicator.

```css
.hold-fill {
  transform: scaleX(0);
  transform-origin: left;
  transition: transform 200ms cubic-bezier(0.23, 1, 0.32, 1);
}
.hold-button:active .hold-fill {
  transform: scaleX(1);
  transition: transform 1500ms linear;
}
```

## Spatial consistency

An element dismisses in the direction it entered. Sonner's toast slides up from the bottom, so swipe down dismisses it. A gesture that reverses the entrance is felt; one along an axis the element never moved on has to be learned.

## Touch checklist

- Test on a real phone by opening the dev server at the machine's local IP. Trackpad simulation lies about touch, and a 60Hz desktop monitor hides roughness that a 120Hz phone shows.
- Hit targets at least 44x44px. Enlarge small visual targets with an invisible `::before` hit area instead of growing the layout.
- Set `touch-action` on the drag surface to the axis the browser may keep: `pan-x` on a vertical drag, `pan-y` on a horizontal swipe, `none` on a free 2D drag.
- Stop text selection and native image drag during a drag (`user-select: none` on the handle, `draggable="false"` on images).
- Gate hover effects behind `@media (hover: hover) and (pointer: fine)`; touch fires phantom hovers on tap.

## Reduced motion

Tracking is direct manipulation: the user produces the motion, so it stays. What reduces is momentum flings, bounce, and decorative motion around the gesture. On release, settle with a short ease-out and no overshoot instead of a bouncy spring. Never remove the feedback entirely.

```js
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches
animate(y, target, reduce
  ? { duration: 0.2, ease: [0.23, 1, 0.32, 1] }
  : { type: "spring", visualDuration: 0.4, bounce: 0.2, velocity })
```

## When it still feels wrong

| Symptom | Usual cause |
| --- | --- |
| Element trails the finger | A transition or spring is active during tracking |
| Jumps on grab | Animation restarted from the target instead of the live value |
| Jumps or stalls on release | Release velocity not handed off, or a keyframe restarted |
| Flicks ignored | Distance-only dismissal threshold |
| Spring feels weird or wobbly | Too little damping; lower Motion's `bounce` |
| Stutter while dragging | Track-phase rule broken (state per move, parent CSS variable); then take a performance trace |

To diagnose a feeling you can't name, record the gesture and scrub it frame by frame. For a structured pass over existing gesture code, use `review` mode.

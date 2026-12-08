# Design engineering technique catalog

Detailed implementation recipes. Load this file only when `apply` mode, or broad craft advice, needs more than the motion standards. Existing project conventions win. Values are starting points inside the house budgets; verify behavior in the target browser. Recipes use the `--ease-out`, `--ease-in-out`, and `--ease-drawer` tokens from the standards.

## Contents

- [Craft posture](#craft-posture)
- [Component interaction recipes](#component-interaction-recipes)
- [Reveal and transform techniques](#reveal-and-transform-techniques)
- [Gesture and drag techniques](#gesture-and-drag-techniques)
- [Perceived performance](#perceived-performance)
- [Component product craft](#component-product-craft)
- [Debugging motion](#debugging-motion)

## Craft posture

- Train taste by studying strong interfaces, reproducing interactions, and explaining why each detail helps.
- Invisible details compound: defaults, interruption, empty states, focus behavior, and failure handling matter more than decorative novelty.
- Beauty is useful when it improves trust, comprehension, or adoption. It is not permission to slow frequent work.
- Match the product's existing personality and tokens before introducing a new motion language.

## Component interaction recipes

Selectors use Base UI's `data-starting-style` and `data-ending-style` attributes. Substitute your primitive's state attributes and origin variable.

### Press feedback

```css
.button {
  transition: transform 160ms var(--ease-out);
}
.button:active {
  transform: scale(0.97);
}
```

Every pressable gets this. `scale()` also scales the label and icons, which is what reads as a physical press. `:active` is a real press on touch, so it needs no hover gating. In dense toolbars stay at the subtle end (`0.98`). Keep focus indication independent from press feedback.

### Dropdown, popover, menu, select

```css
.popover {
  transform-origin: var(--transform-origin);
  transition: opacity 200ms var(--ease-out), transform 200ms var(--ease-out);
}
.popover[data-starting-style],
.popover[data-ending-style] { opacity: 0; transform: scale(0.95); }
.popover[data-ending-style] { transition-duration: 150ms; }
```

The origin is the point: the panel should look like it came out of the thing that was clicked. Exit runs faster than entry.

### Tooltip

```css
.tooltip {
  transform-origin: var(--transform-origin);
  transition: opacity 125ms var(--ease-out), transform 125ms var(--ease-out);
}
.tooltip[data-starting-style],
.tooltip[data-ending-style] { opacity: 0; transform: scale(0.97); }
.tooltip[data-instant] { transition-duration: 0ms; }
```

The first tooltip waits for a short intent delay. Once one tooltip in a toolbar is open, neighbors skip both delay and animation so scanning never feels blocked. Confirm how your primitive exposes the skip state before writing custom logic.

### Modal

```css
.modal {
  transform-origin: center;
  transition: opacity 250ms var(--ease-out), transform 250ms var(--ease-out);
}
.modal[data-starting-style],
.modal[data-ending-style] { opacity: 0; transform: scale(0.96); }
.backdrop { transition: opacity 250ms var(--ease-out); }
.backdrop[data-starting-style],
.backdrop[data-ending-style] { opacity: 0; }
.modal[data-ending-style],
.backdrop[data-ending-style] { transition-duration: 200ms; }
```

A modal is not anchored to a trigger, so it stays centered. Fade the backdrop with the panel so they read as one surface.

### Drawer or sheet

```css
.drawer {
  transform: translateY(0);
  transition: transform 500ms var(--ease-drawer);
}
.drawer[data-closed] { transform: translateY(100%); }
```

`translateY(100%)` hides the sheet by its own height without measuring it. A drawer opened by click or key uses the curve. Once the user drags it, the release settles with a spring (see [Gesture and drag techniques](#gesture-and-drag-techniques)).

### Entering content and toasts

Prefer a near-final starting state over appearance from zero size. `@starting-style` expresses CSS entry when target browser support is sufficient:

```css
.toast {
  opacity: 1;
  transform: translateY(0);
  transition: opacity 180ms var(--ease-out), transform 180ms var(--ease-out);

  @starting-style {
    opacity: 0;
    transform: translateY(8px);
  }
}
```

Use the framework's presence mechanism when exit animation or older-browser support requires it. Without either, set a mount flag after first render: `useEffect(() => setMounted(true), [])` with `data-mounted={mounted}`.

Toasts enter and exit through the same edge. Sonner tunes its toasts to 400ms `ease` as a deliberate personality choice; that exceeds the routine budget, so adopt it only with a stated reason. When stacked toasts reflow, the opacity change has to work against the height change. There is no formula, so tune it by eye.

### Accordion

```css
.panel-content {
  transition: opacity 200ms var(--ease-out), transform 200ms var(--ease-out);
}
.panel[data-closed] .panel-content {
  opacity: 0;
  transform: translateY(-4px);
}
```

Let the panel open at its natural height and fade the content in. Animating `height` costs layout every frame; propose it only as a flagged exception, to a measured height rather than `auto`.

### Dynamic lists and stagger

Rapidly added or removed items need interruption-safe transitions and stable layout. Stagger only occasional group entrances: one entrance per container, non-uniform gaps of 30 to 80ms, and never delay access to controls while it plays.

```css
.item {
  opacity: 0;
  transform: translateY(8px);
  animation: fade-in 300ms var(--ease-out) forwards;
}
.item:nth-child(2) { animation-delay: 50ms; }
.item:nth-child(3) { animation-delay: 90ms; }
.item:nth-child(4) { animation-delay: 120ms; }
@keyframes fade-in {
  to { opacity: 1; transform: translateY(0); }
}
```

Keyframes are acceptable here because the entrance is predetermined and runs once. Under reduced motion, keep the fade and drop the translate.

### Crossfades

First fix layout, timing, and opacity overlap. If the two states still read as two objects swapping, blur the seam:

```css
.content {
  transition: filter 200ms var(--ease-out), opacity 200ms var(--ease-out);
}
.content.transitioning {
  filter: blur(2px);
  opacity: 0.7;
}
```

Blur blends the states into one perceived transformation, but it animates `filter`, outside the transform-and-opacity rule. Propose it only as a flagged exception, keep it under 20px (Safari is the expensive case), and profile it on representative hardware.

### Hold to confirm

```css
.overlay {
  transform: scaleX(0);
  transform-origin: left;
  transition: transform 200ms var(--ease-out); /* release: snappy */
}
.button:active .overlay {
  transform: scaleX(1);
  transition: transform 2s linear; /* press: deliberate */
}
.button:active {
  transform: scale(0.97);
}
```

`linear` is correct because the fill is a progress indicator. The action still needs keyboard access, cancellation, a clear label, and a non-motion state indicator.

## Reveal and transform techniques

- Translate percentages are relative to the element's own dimensions, so `translateY(100%)` moves an element by its own height.
- `scale()` also scales descendants. That suits press feedback but can distort text or borders at larger ranges.
- Set `transform-origin` to the physical source of trigger-anchored motion.
- `clip-path` reveals repaint every frame and sit outside the transform-and-opacity rule. Reach for `scaleX()` fills, `translate()` inside an `overflow: hidden` wrapper, or opacity first.
- Three-dimensional transforms (`rotateX`, `rotateY`, `transform-style: preserve-3d`) need perspective, backface handling, and reduced-motion treatment. Use them for meaningful depth, not routine navigation.

### Tab indicator

Move one highlight element behind the tabs instead of recoloring each tab. Set its position and width from the active tab and animate only the transform.

```css
.tabs-indicator {
  transform-origin: left;
  transform: translateX(var(--x)) scaleX(var(--w)); /* --w is a unitless ratio */
  transition: transform 250ms var(--ease-in-out);
}
```

Swap the label colors without interpolating them. When tab widths differ, `scaleX()` stretches a rounded indicator; use equal-width tabs or an inner element that counter-scales its corners.

### Scroll reveal

Marketing surfaces only, never functional UI that people visit daily.

```css
.reveal {
  opacity: 0;
  transform: translateY(16px);
  transition: opacity 600ms var(--ease-out), transform 600ms var(--ease-out);
}
.reveal[data-visible] {
  opacity: 1;
  transform: none;
}
```

Set `data-visible` from `IntersectionObserver`, or Motion's `useInView` with `{ once: true, margin: "-100px" }`. Fire it once; re-animating on every scroll-by fights the reader. Under reduced motion keep the fade and drop the translate, and show the content in full before scripts run.

### Comparison slider

Put the top image in an `overflow: hidden` wrapper. From the drag position, move the wrapper with `translateX()` and the image inside it by the opposite amount, so the image stays put while the edge moves. The handle still needs keyboard control.

### Programmatic animation without a library

```js
element.animate(
  [{ opacity: 0, transform: "translateY(16px)" }, { opacity: 1, transform: "none" }],
  { duration: 600, fill: "forwards", easing: "cubic-bezier(0.23, 1, 0.32, 1)" },
);
```

WAAPI gives JS control and interruption through the returned `Animation`, with no bundle cost.

## Gesture and drag techniques

1. Capture the pointer after drag intent is established, and preserve the offset from the grab point.
2. Track recent positions and timestamps for release velocity.
3. Ignore additional pointers unless multi-touch is an explicit feature (`if (isDragging) return`); switching fingers mid-drag otherwise makes the element jump.
4. Use a small intent threshold before committing direction.
5. Apply progressive resistance beyond boundaries rather than a hard stop.
6. Select the destination from both position and velocity.
7. Settle with a spring that starts from the live presentation value, passing velocity when the chosen library supports it.
8. Keep input available while motion settles, and test reversal, cancellation, slow drag, fast flick, and real touch hardware.

```js
// Dismiss on a flick as well as on distance
const velocity = Math.abs(distance) / (Date.now() - dragStartTime);
if (Math.abs(distance) >= DISMISS_DISTANCE || velocity > 0.11) dismiss();

// Write the transform on the dragged element, not through a parent CSS variable
element.style.transform = `translateY(${distance}px)`;
```

Average velocity over the whole drag is the simplest form; velocity from the last few pointer samples reflects a flick more faithfully. The `0.11` threshold is a starting hypothesis. Tune it with device evidence and pair it with distance, direction, and accessibility requirements. Settle the release with `{ type: "spring", visualDuration: 0.5, bounce: 0.2 }`.

## Perceived performance

- Immediate input acknowledgment often matters more than decorative loading motion.
- Skeletons and progress indicators should represent real state and avoid implying precision the system does not have.
- Faster spinner rotation can change perceived wait, but it does not fix latency. Measure actual completion time and avoid motion that increases cognitive load.
- Skip repeated tooltip delays and remove artificial transition waits from frequent workflows.
- Keep loading, success, warning, and error feedback causally attached to the action that produced it.

## Component product craft

### Defaults over option volume

Ship a coherent default before adding configuration. Most users never customize, so the default easing, timing, and visual design must already be excellent. A component with one low-friction install path (render one provider, call a function from anywhere), accessible markup, predictable interruption, and strong edge cases is worth more than a large prop surface.

### Handle edge cases invisibly

Consider hidden-tab timers (pause toast timers while the tab is hidden), pointer gaps between stacked items (fill them with pseudo-elements so hover holds), rapid repeated actions, content reflow, long labels, localization, reduced motion, touch hover, and failed media. Users should not need to understand the machinery.

### Naming and documentation

Use names that communicate purpose; a memorable name can beat a merely descriptive one. Interactive documentation and copyable examples lower adoption cost, but examples must reflect current APIs and accessibility behavior.

### Cohesion

Easing, duration, spacing, sound, haptics, and visual treatment should feel like one product. A playful component can carry more character; a professional tool usually benefits from quieter, faster motion.

## Debugging motion

- Inspect at normal speed first, then slow it down (2 to 5x duration, or the DevTools Animations panel) to locate discontinuities.
- Step frame by frame when opacity, transform, blur, or color drift apart.
- Check that colors crossfade cleanly, easing does not stop abruptly, and `transform-origin` is right.
- Trigger actions repeatedly and reverse them mid-flight.
- Test keyboard, mouse, touch, reduced motion, zoom, and long content.
- Use a performance trace before claiming compositor behavior or frame-rate improvement.
- Review on representative hardware when gesture feel or filters matter; load the dev server on a phone over the LAN with Safari remote devtools attached.
- Record what was not tested.

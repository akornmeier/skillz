# Choreography

Use this when two or more elements move in response to the same event: a staggered list, an entrance with a title and actions, a view swap inside a container, a multi-step flow, an item leaving while its siblings close the gap. It covers the relationships between animations: order, overlap, timing and stillness. A single animation's easing, duration and origin come from the motion standards; whether something should animate at all is a `review` or `opportunities` question.

## Contents

- [Posture](#posture)
- [Hard rules](#hard-rules)
- [Step 1: cast the elements](#step-1-cast-the-elements)
- [Step 2: relate each pair](#step-2-relate-each-pair)
- [Step 3: sync secondary motion](#step-3-sync-secondary-motion)
- [Step 4: adapt timing to the change](#step-4-adapt-timing-to-the-change)
- [Step 5: direction and exits](#step-5-direction-and-exits)
- [Interruption](#interruption)
- [Reduced motion](#reduced-motion)
- [Recipes](#recipes)
- [Workflow and output](#workflow-and-output)

## Posture

Agents choreograph by adding: every child gets `delay: i * 0.1`, the panel slides in and then its items trickle in, the old view waits politely for the new one. Each piece is smooth; together the user waits for the interface to finish performing.

Good choreography is mostly **cutting moving parts and running the rest in parallel**. Sequence only when order carries meaning: reading order, cause and effect, or one thing physically arriving before another. A good sequence reads as one gesture, a wave. A bad one reads as a queue.

## Hard rules

1. **One entrance per container.** If the panel enters, its content is already there. Never animate a parent's entrance and also stagger its children.
2. **No stagger on high-frequency or keyboard-triggered UI.** Menus and dialogs get one container enter and exit (150 to 250ms); their rows, command palette results, tab content and list rows appear with the container.
3. **No uniform stagger.** Identical delay, distance and duration for every item moves like a metronome. Vary timing by importance.
4. **Choreography never blocks interaction.** Anything visible is clickable; a delayed item never holds back a control the user is reaching for.
5. **Every sequence survives interruption.** See [Interruption](#interruption).
6. **Composite-only.** Every moving part animates `transform` and `opacity`, never `transition: all`. Ease-out `cubic-bezier(0.23, 1, 0.32, 1)` for enter and exit; springs only for drag and gestures.

## Step 1: cast the elements

List every element that moves on the event and give each one a role before writing any timing.

| Role | What it is | Treatment |
| --- | --- | --- |
| Lead | The one thing the user must notice: the title, the new view, the item acted on | Starts first, travels farthest (8 to 12px) |
| Support | Secondary content: subtitle, actions, rest of the list | Follows, smaller travel (4 to 6px) |
| Decoration | Badges, pills, dividers, background accents | Fades in place, or nothing |
| Static | Everything else, including containers whose content animates | Does not animate |

If more than one element wants to be the lead, the design has a hierarchy problem that motion cannot fix; say so. Most groups shrink here: a side panel with eight items becomes one move (the panel slides, the items are just there).

## Step 2: relate each pair

```
Same visual object or same moment?
├── Yes → TOGETHER: same start, same timing family
└── No → Does the order carry meaning?
         ├── No → TOGETHER: order without meaning is just delay
         └── Yes → Would both at once look broken (overlap, passing through, two dense views)?
                   ├── Yes → SEQUENCE: the second starts just before the first ends
                   └── No → OVERLAP: a stagger
```

A fifth option is **carry**: when a child's motion cannot be controlled directly (shared layout or `layoutId` animations), animate the parent and let the children ride along.

### Together (default)

- **A leaving element stops taking space immediately**, so siblings close the gap while it fades, not after. Motion: `AnimatePresence mode="popLayout"` (the animating parent needs non-static `position`). Without a library: pin the exiting element with `position: absolute` at its current offset, then animate it out.
- **Swapping views in one container is a crossfade**: the old view exits while the new one enters (`popLayout`, not the default `sync`, which stacks both until the exit ends).
- **Sub-animations of one component share one timing family.** A drawer that opens in 250ms and resizes in 200ms reads as two objects. Use one duration and the same ease-out curve, set once (`MotionConfig` or one CSS custom property).

### Overlap: the stagger

- **Product UI: 30 to 80ms between items, whole group done within about 300ms.** For long lists stagger only the first 5; later items share the 5th item's delay.
- **First-run or marketing moments** seen once per visit may use 100 to 150ms steps on entrances up to about 500ms. Never on routine UI.
- **Order follows importance, not DOM order.** Group a title and first paragraph into one beat when they read as one unit.
- **Vary treatment, not only delay.** Lead travels farthest, support less, decoration fades in place. Shrinking gaps (an eased stagger) read as organic; equal gaps read as mechanical.
- **Direction follows reading order or cause**: top to bottom for content, outward from the point of interaction for user-triggered effects.

### Sequence

Sequence only when overlap would look wrong:

- **Two dense views in a container that changes width and height.** Both visible at once looks chaotic, so the old content leaves before the new starts (`mode="wait"`).
- **One element would visibly pass through another.** Items flying into a container drawn in front of them: show the front face only when they have almost landed, timed with a delay.
- **Cause and effect.** The checkbox fills, then the check appears. Start the second just before the first ends; that overlap turns a queue into one gesture.

## Step 3: sync secondary motion

Each supporting animation hooks onto a moment of the lead (start, impact or settle), not a delay that looks about right.

- **Sync to the cause.** In hover-then-click, the background pulses on the click, with the press, not on hover.
- **Land accents with the lead.** Lines or sparkles around an icon complete as the main shape lands: a short burst in the last 20 to 30% of the lead's timeline, most important accent first, others about 40ms behind.
- **A repeat action skips the buildup.** Once hover is in place, a click plays immediately: same proportions, shifted earlier.

## Step 4: adapt timing to the change

- **Scale duration by distance.** A large resize needs the full fade; a tiny one with the same fade flickers. Derive it from the delta and clamp: `clamp(150ms, Δheight / 500, 270ms)`.
- **With a small, finite set of states, hardcode values per transition.** A dozen hand-tuned transitions beat a clever formula you cannot tune. Use a formula only when there are too many states.

## Step 5: direction and exits

- **Direction follows the mental model.** Forward: new content enters from the right, old leaves left. Back reverses it. Content switching between sibling menus enters from the side of the trigger the user came from.
- **Exits read state when they start.** In Motion, pass direction through `custom` on both `AnimatePresence` and the child, or the leaving element uses its stale direction.
- **Exits are simultaneous, shorter and simpler.** No reverse stagger on close; everything leaves at once, about 20% faster than it entered.
- **An exit mirrors its entry.** Slid in from the right, leaves to the right.

## Interruption

Test each of these before calling a sequence done:

- **Re-trigger mid-flight.** Hover out halfway, click Next twice fast, switch menus while one is opening. Stop in-flight animations before starting new ones; never stack them.
- **Wait before chaining.** Anything that resumes after a reset (an idle hint, a loop) starts only after all reset animations finish (`await Promise.all(...)`).
- **Rapid view switching** with `AnimatePresence` can leave two children mounted. Check it, and give each child a stable, unique `key`.
- **Idle hints** (an occasional tap or wiggle inviting interaction) wait about 2.5s before the first run, repeat rarely (about every 6s), stop during interaction, and resume only after the reset finishes.

## Reduced motion

Collapse the choreography; do not just shorten it. Under `prefers-reduced-motion: reduce`, drop the delays and the travel, keep a short opacity fade (150 to 200ms) so the change is still felt, and let the group appear together. Idle hints stop. If the sequence is the explanation (a step-by-step illustration), cut between its frames with a fade instead of animating between them.

## Recipes

Starting values; tune them on a recording. `EASE_OUT` is `[0.23, 1, 0.32, 1]`.

### CSS stagger with a delay variable

One-shot entrances. Gaps shrink (40ms, then 30ms) so it reads as a wave.

```html
<div class="stagger">
  <h2 style="--delay: 0ms">Title</h2>
  <p style="--delay: 0ms">First paragraph, same beat as the title</p>
  <p style="--delay: 40ms">Supporting paragraph</p>
  <div style="--delay: 70ms">Actions</div>
</div>
```

```css
.stagger > * {
  animation: enter 240ms cubic-bezier(0.23, 1, 0.32, 1) both;
  animation-delay: var(--delay, 0ms);
}
@keyframes enter {
  from { opacity: 0; transform: translateY(8px); }
}
@media (prefers-reduced-motion: reduce) {
  .stagger > * { animation: fade 180ms ease-out both; }
  @keyframes fade { from { opacity: 0; } }
}
```

- `both` is required: it applies the first keyframe during the delay, so later items do not flash their final state.
- Omitting `to` animates to the element's own styles.
- Do not drive per-frame values (a drag) through an inherited custom property on a large tree; it restyles every descendant.

### Motion variants with a non-uniform stagger

```tsx
import { motion, stagger } from "motion/react";

const group = { hidden: {}, show: { transition: { delayChildren: stagger(0.04, { ease: "easeOut" }) } } };
const lead = { hidden: { opacity: 0, y: 10 }, show: { opacity: 1, y: 0, transition: { duration: 0.24, ease: EASE_OUT } } };
const support = { hidden: { opacity: 0, y: 5 }, show: { opacity: 1, y: 0, transition: { duration: 0.2, ease: EASE_OUT } } };
const decoration = { hidden: { opacity: 0 }, show: { opacity: 1, transition: { duration: 0.18 } } };

<motion.section variants={group} initial="hidden" animate="show">
  <motion.span variants={decoration}>New</motion.span>
  <motion.h2 variants={lead}>Title</motion.h2>
  <motion.p variants={support}>Subtitle</motion.p>
  <motion.div variants={support}>Actions</motion.div>
</motion.section>
```

Each role owns its distance and duration; the stagger only sets start times. `stagger(0.04, { from: "center" })` radiates from the middle; pass an index to radiate from the item the user touched. Older Motion versions use `staggerChildren` instead.

### Remove the exiting element from the flow

```tsx
<ul style={{ position: "relative" }}>
  <AnimatePresence mode="popLayout" initial={false}>
    {chips.map((chip) => (
      <motion.li key={chip.id} layout exit={{ opacity: 0, scale: 0.95 }}
        transition={{ duration: 0.2, ease: EASE_OUT }}>
        {chip.label}
      </motion.li>
    ))}
  </AnimatePresence>
</ul>
```

### Crossfade views in a resizing container

The container size and the content swap are one object. Let Motion's `layout` animation (transform-based) carry the size change instead of animating `height`; children also need `layout` so they are scale-corrected.

```tsx
const fadeFor = (from: number, to: number) => Math.min(Math.max(Math.abs(to - from) / 500, 0.15), 0.27);

<motion.div layout transition={{ duration: 0.25, ease: EASE_OUT }} style={{ overflow: "hidden", position: "relative" }}>
  <AnimatePresence initial={false} mode="popLayout">
    <motion.div key={view} layout initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
      transition={{ duration: fadeFor(prevHeight, nextHeight), ease: EASE_OUT }}>
      {content}
    </motion.div>
  </AnimatePresence>
</motion.div>
```

`prevHeight` and `nextHeight` come from a `ResizeObserver` on the content. A missing `key` is the first thing to check when an exit does not play. If the container belongs to a larger component (a drawer), align that component's open duration with this one.

### Direction-aware steps

```tsx
const [[step, dir], setStep] = useState([0, 0]);
const go = (d: 1 | -1) => setStep(([s]) => [s + d, d]);
const slide = {
  enter: (d: number) => ({ x: `${40 * d}%`, opacity: 0 }),
  active: { x: "0%", opacity: 1 },
  exit: (d: number) => ({ x: `${-40 * d}%`, opacity: 0 }),
};

<MotionConfig transition={{ duration: 0.25, ease: EASE_OUT }}>
  <AnimatePresence mode="popLayout" initial={false} custom={dir}>
    <motion.div key={step} custom={dir} variants={slide} initial="enter" animate="active" exit="exit">
      {content}
    </motion.div>
  </AnimatePresence>
</MotionConfig>
```

For small containers or similar views, replace the slide with a crossfade plus an 8px shift.

### Sequence handoff

```css
.box   { animation: pop 160ms cubic-bezier(0.23, 1, 0.32, 1) both; }
.check { animation: pop 140ms cubic-bezier(0.23, 1, 0.32, 1) 120ms both; } /* starts before .box ends */
@keyframes pop { from { opacity: 0; transform: scale(0.8); } }
```

### Carry through the parent

A `layoutId` path cannot be customized, but its destination can move: animate the container `y` with a short delay so the items morph into the target and drop with it. Show the target's front face only when they have almost landed.

### Imperative orchestration

Only when several elements coordinate across several events (hover, click, idle) and you must await completion.

```tsx
const [scope, animate] = useAnimate();
const running = useRef<ReturnType<typeof animate>[]>([]);
function play(steps: ReturnType<typeof animate>[]) {
  running.current.forEach((a) => a.stop()); // never stack sequences
  running.current = steps;
  return Promise.all(steps);
}
const onEnter = () => play([
  animate("[data-animate='icon']", { y: -4 }, { duration: 0.2, ease: EASE_OUT }),
  animate("[data-animate='line']", { opacity: [0, 1], scaleX: [0, 1] }, { duration: 0.24, delay: stagger(0.04) }),
]);
const onClick = () => play([animate("[data-animate='bg']", { scale: [1, 0.97, 1] }, { duration: 0.16 })]);
const onLeave = async () => { await play([/* reset every element */]); startIdle(); };
```

Target elements with `data-animate` selectors inside `scope`. Await `Promise.all` whenever durations differ.

## Workflow and output

1. **Inventory** every element that moves on the event, with `file:line`.
2. **Cast** roles; remove movement from everything that is not lead or support.
3. **Relate** each pair (together, overlap, sequence, carry) and record why.
4. **Write the timeline** before coding and check it against the budgets: product UI groups finish within about 300ms; no stagger on high-frequency surfaces.
5. **Implement** with the lightest tool: CSS for one-shot entrances, Motion variants for state-driven groups, `useAnimate` only for multi-event orchestration.
6. **Verify** by recording the interaction and stepping through it frame by frame, then run the interruption checks and imagine the 50th use of the day. Never claim a recording or frame check that did not run.

Report in three parts:

| Element | Role | Starts | Duration | Motion | Relationship |
| --- | --- | --- | --- | --- | --- |
| Title | Lead | 0ms | 240ms | fade + 8px rise | none |
| Subtitle | Support | 40ms | 200ms | fade + 5px rise | overlaps title |
| Actions | Support | 70ms | 200ms | fade + 5px rise | overlaps subtitle |
| Badge | Decoration | 0ms | 180ms | fade only | together with title |
| Card | Static | | | | carries the group |

Then list up to 5 elements you deliberately kept still, each with its reason, or say none were removed. Finally, name what code cannot settle (whether the stagger reads as a wave, whether the crossfade reads as one object) and the exact moment to scrub on a recording.

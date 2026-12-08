# Motion principles

When and why to animate, the order to decide in, and the craft habits behind motion that feels right. Concrete values live in the motion standards reference.

## Contents

- [Stance](#stance)
- [Rule types](#rule-types)
- [Decision order](#decision-order)
- [Craft foundations](#craft-foundations)
- [Accessibility and evidence](#accessibility-and-evidence)

## Stance

House stance is **polished**: every interactive element gets subtle feedback.

- Pressable elements respond to press.
- Hover feedback appears on pointer devices only.
- Menus, popovers, dialogs, drawers, and toasts animate both enter and exit.

The question is how much motion an interaction earns, not whether it gets any. Two exceptions hold firm:

- **Keyboard-initiated actions** (shortcuts, command palette toggle, arrow-key navigation) stay instant or near-instant. They repeat hundreds of times a day, and travel makes them feel slow and disconnected from the keypress. Raycast opens and closes with no animation for this reason.
- **High-frequency actions** (100+ times a day) get feedback that never delays the result: an instant state change or a near-imperceptible fade.

## Rule types

Do not present every recommendation as a universal law. Label reasoning when it matters:

- **Accessibility requirement:** needed to preserve access or user preferences.
- **Measured technical constraint:** requires evidence from the target browser and workload.
- **House default:** safe starting value, adjustable to product context.
- **Craft preference:** aesthetic judgment, not a correctness claim.
- **Visual-test-dependent judgment:** must be checked in motion, not inferred from code alone.

## Decision order

Decide in this order. Do not reach for a curve before the budget and purpose are settled. Make the call, state the reasoning in one line, and write the code; do not offer a menu of motion options.

### 1. Frequency sets the budget

| How often users see it | Budget |
| --- | --- |
| 100+ times a day, or keyboard-initiated | Instant or near-instant. No entrance travel. |
| Tens of times a day (hover, list navigation) | Subtle feedback only: fast, small, near-imperceptible. |
| Occasional (menus, modals, drawers, toasts) | Standard enter and exit motion. |
| Rare or first-time (onboarding, success, celebration) | The delight budget lives here. |

### 2. Name the purpose

Name one before adding anything beyond baseline feedback:

- **Feedback:** the interface heard the input (press scale, hover response).
- **Spatial consistency:** where something came from or went. A toast that exits the way it entered makes swipe-to-dismiss feel obvious.
- **State indication:** a state change becomes legible, such as a button morphing into its result.
- **Preventing a jarring change:** bridging content that would otherwise teleport.
- **Explanation:** showing how something works (marketing and onboarding only).
- **Delight:** rare or first-time moments only.

"It looks cool" on a frequently seen element is not a purpose. Cut that flourish and keep the baseline feedback.

Also check **function**: data the user is reading or acting on must not move for style. A decorative pointer-tracking effect belongs on a marketing page, not on a chart in a banking app.

### 3. Pick the cheapest tool that works

Walk down the table and stop at the first row that fits.

| Need | Tool |
| --- | --- |
| Hover, press, color, or a state toggled by class or attribute | CSS transition |
| Entry on mount with no JS state | CSS `@starting-style` |
| Predetermined motion that must stay smooth while the page is busy | CSS animation on `transform` and `opacity` |
| Programmatic control without a library | WAAPI (`element.animate()`) |
| Drag, gestures, layout animation, or exit on unmount | The motion library the project already uses (for example Motion) |

Do not install a motion library for a fade. Extend the project's existing easing and duration tokens; a parallel token system is a defect. When the task needs a component (toast, drawer, command menu, dropdown) rather than an animation, start from an accessible primitive instead of hand-rolling a `<div>` with no focus management.

### 4. Pick the properties

Animate `transform` and `opacity`; never `transition: all`. Start entrances near their final size, anchor trigger-attached surfaces at the trigger, and keep centered modals centered. The standards list the exact values and how to flag an exception.

### 5. Curve and duration, or a spring

Use the house curves and durations for everything except drag and gestures. Springs are only for drag, gestures, and the momentum after a gesture, because they carry release velocity and the user can reverse mid-motion. Avoid `ease-in` on UI: it delays the first frames, which is exactly when the user is watching. Take every value from project tokens or the standards; never invent a curve because it looks familiar.

### 6. Interruption and exit

- Anything a user can fire twice in a second (toasts, toggles) uses transitions, which retarget from the current value. Keyframes restart from zero.
- Exit the way it entered. Symmetric paths make dismissal obvious.
- Exit can run faster than entry; the user has already decided.
- Slow on the deliberate phase (a hold-to-confirm fill), fast on the system response (the release snap-back).

### 7. Reduced motion and pointer gating ship with it

They are part of the change, not a follow-up. Every motion change includes its reduced-motion equivalent and gates hover motion to pointer devices.

## Craft foundations

- **Taste is trained.** Study interfaces that feel right, reverse-engineer their motion, and explain why each detail works before borrowing it.
- **Unseen details compound.** Users rarely notice an origin-aware popover or a skipped tooltip delay on its own. Together, those details are why an interface feels right. Defaults, interruption, empty states, focus behavior, and failure handling matter more than decorative novelty.
- **Beauty is leverage.** People choose tools on the whole experience, so good defaults and good motion differentiate. They never justify slowing frequent work.
- Feedback begins with the input and stays continuous through direct manipulation.
- Enter and exit paths preserve spatial identity. Trigger-anchored surfaces originate at their trigger; viewport-centered modals stay centered.
- Gesture motion starts from the live presentation value, stays interruptible, and hands off release velocity when the implementation supports it.
- Be slow where the user is deciding and fast where the system responds.
- **Perceived speed counts as much as measured speed.** A 180ms dropdown feels faster than a 400ms one. `ease-out` at 200ms feels faster than `ease-in` at 200ms. Once one tooltip is open, neighbors that skip delay and animation make the whole toolbar feel faster.
- **Cohesion.** Easing, duration, and visual design should match the product's personality. Crisp tools get quieter, faster motion; playful consumer products can carry more character. A component feels right when its motion, design, and even its name agree.
- Good defaults and invisible edge-case handling matter more than configuration breadth.
- Some pairings have no formula, such as opacity against height in an entering list or the blend of a crossfade. Tune them by eye, then look again the next day with fresh eyes.
- Prototype interaction and visuals together when static reasoning cannot answer the question (`prototype` mode).

## Accessibility and evidence

Reduced motion means a gentler equivalent, never zero feedback. Keep opacity and color changes that aid comprehension; replace large movement, parallax, elastic overshoot, and viewport-scale transitions with them. Check target-platform support for reduced-transparency and increased-contrast signals before relying on them.

Do not infer smoothness from API choice. CSS, WAAPI, JavaScript animation, `clip-path`, filters, and promoted layers all depend on property, browser, layer count, memory, and workload. Measure when performance is material.

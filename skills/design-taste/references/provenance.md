# Provenance

The motion leaves are adapted from Emil Kowalski's skills, `https://github.com/emilkowalski/skills`, at commit `f2a50de0df80919bea4a498af1c7d2b38bce5ebf`, fetched 2026-12-08 and licensed MIT. The type leaves are adapted from the Typography Handbook, also MIT. Both notices are in `NOTICE.md`.

Upstream paths are relative to that repository. Where upstream disagrees with a house default in `SKILL.md`, the house default wins, and the note says so.

## Leaves

| Leaf | Upstream source at f2a50de | Status | Note |
| --- | --- | --- | --- |
| `references/motion-principles.md` | `skills/emil-design-eng/SKILL.md`, `skills/animate/SKILL.md` | changed | Adds the decision order and craft stance. Baseline feedback is the norm, not "no animation". |
| `references/motion-standards.md` | `skills/review-animations/STANDARDS.md`, `skills/animate/SKILL.md` | changed | Adds the easing table, exit and stagger rules, and review blockers. Springs only for gestures; `transform` and `opacity` only, so upstream's `clip-path` and accordion-height exceptions became flagged exceptions. |
| `references/design-engineering-catalog.md` | `skills/emil-design-eng/SKILL.md`, `skills/animate/RECIPES.md`, `skills/ask-sonner/SKILL.md` | changed | Recipes reworked to `transform` and `opacity`: hold to confirm uses `scaleX()`, tabs use one moving indicator, scroll reveal fades. The mouse-tracking spring recipe is dropped. |
| `references/apple-design.md` | `skills/apple-design/SKILL.md` | changed | Gesture build code moved to `gestures.md`. Springs only for gestures, press timing from the house range, static blur on materials. |
| `references/gestures.md` | `skills/gestures/SKILL.md`, `skills/apple-design/SKILL.md` | new | Adds vanilla Pointer Events code. Uses Motion's `visualDuration`, which carries gesture velocity. |
| `references/animation-vocabulary.md` | `skills/animation-vocabulary/SKILL.md` | changed | Takes upstream's corrected "Layout thrashing" and "Perceptual duration". "Reduced motion" means a gentler equivalent. |
| `references/choreography.md` | `skills/choreograph/SKILL.md`, `skills/choreograph/RECIPES.md` | new | Springs replaced by the house curve; stagger and timeline retimed under 300ms; container height moves by transform. |
| `references/animation-performance.md` | `skills/animation-performance/SKILL.md` | new | Any property besides `transform` and `opacity`, animated blur included, needs a flagged exception in new work and is a finding in existing code. |
| `references/animation-plan-template.md` | `skills/improve-animations/PLAN-TEMPLATE.md` | changed | Plan titles use a colon. The example keeps an opacity cue under reduced motion. |
| `workflows/apply-motion.md` | `skills/animate/SKILL.md` | changed | High-frequency actions are instant or near-instant; everything else gets the polished baseline. |
| `workflows/review-motion.md` | `skills/review-animations/SKILL.md`, `skills/remove-animations/SKILL.md` | changed | Adds the `Subtract` pass. It proposes removals, edits only on request, and never removes baseline feedback. |
| `workflows/improve-motion.md` | `skills/improve-animations/SKILL.md`, `skills/improve-animations/AUDIT.md` | changed | Missing feedback is a finding. Execution runs sequentially when subagents are unavailable. |
| `workflows/find-opportunities.md` | `skills/find-animation-opportunities/SKILL.md` | changed | A missing baseline counts as a gap. No bounce, no `clip-path` fills, no height-animated accordions. |
| `workflows/prototype.md` | `skills/prototype/SKILL.md`, `skills/prototype/PICKER.md` | changed | The logic-prototype mode is removed. The picker moves its highlight by transform only. |
| `references/tokens.md` | none | local | House palette, type, density, and motion tokens. |
| `references/typography.md` | none | local | Typography Handbook web rules; see `NOTICE.md`. |
| `references/print.md` | none | local | Typography Handbook print rules; see `NOTICE.md`. |
| `templates/typography.css` | none | local | Typography Handbook starter stylesheet, retuned to the house palette. |

## Not adopted

| Upstream | Status | Reason |
| --- | --- | --- |
| `skills/animate-expo` | dropped | React Native and Expo; this package covers the web. |
| `skills/ask-emil` | dropped | A router over upstream skills; the mode table replaces it. |
| `skills/break-ui` | dropped | Worst-case data testing; outside design taste. |
| `skills/fix-layout-shift` | dropped | Ships scripts; outside this refresh. |
| `skills/learn-taste` | dropped | Writes rules into projects; not adopted. |
| `skills/mobile-native` | dropped | The Mobile screen checks cover the chosen rules. |
| `skills/pick-ui-library` | dropped | Library selection; outside design taste. |
| `skills/write-swift` | dropped | Swift code guidance. |

## History

Before this package, the motion leaves lived in separately installed packages from the same repository, and `prototype` was maintained locally. The installer recorded no source revision, so these hashes are the only record of what was installed. Git history holds the old files.

### Installer folder hashes

| Package | Folder hash |
| --- | --- |
| `animation-vocabulary` | `e6dc24ca1ff1e70c9677df9a1d2d1c80415cbb3c` |
| `apple-design` | `e9f5b472dfb28d8cf29f64001b6c01ef94b8168b` |
| `emil-design-eng` | `0e6f8d7223a0abe73f81e890b3ec76257029a834` |
| `find-animation-opportunities` | `4edcac8e6465888285b5607c80adb6c0c151f060` |
| `improve-animations` | `ec57cb65ea60a23af278d305d1425ce4f998f510` |
| `review-animations` | `0012fc43a25cce5df019102ab28bb6a68ad9db3d` |

### Pre-consolidation file hashes

| Package | File | SHA-256 |
| --- | --- | --- |
| `animation-vocabulary` | `SKILL.md` | `d718b48fe3c7898804d588f050a2e266d82c9f5ef51da256c8cb8b5951527757` |
| `apple-design` | `SKILL.md` | `11840b24a11d7f94f39c6aaab074750ae4e4de4ef54ee4b1dd97e16ebd485e61` |
| `emil-design-eng` | `SKILL.md` | `433b5a239cda18e0576e4e558532e7e53512e21fafe5b85db4894c28ec399b72` |
| `find-animation-opportunities` | `SKILL.md` | `3d6533767ebcf4fb73ee7a2d9544a88671d09d50c4bf36c9b824768bca1dd9fb` |
| `improve-animations` | `AUDIT.md` | `a05f47b8f1e6cb6cd403704e447cc8e4fdf381466a149939606330301c09d7f9` |
| `improve-animations` | `PLAN-TEMPLATE.md` | `2ec7a0332f57c4234a38d10b54e4d6b9ed96b2a5e224d8a6e936839698ff5678` |
| `improve-animations` | `SKILL.md` | `68f17bbc4671593d2f43dba26a679243e2153ba5f26965fb7d59df52842534ff` |
| `prototype` | `LOGIC.md` | `317db3f242bd98460aca651a2c0bdb77d617b4ffad878a0e6e2dd8265a0139b6` |
| `prototype` | `SKILL.md` | `3bd51aa2e3310255ac4d42e462b16f56eea410e9bf71397085359f13ac63fc51` |
| `prototype` | `UI.md` | `e2d669531f5bbdb4c118ed66e37b3f11255a81c5099e5c1e39a675a2613e428d` |
| `prototype` | `agents/openai.yaml` | `5af65e43ab41a350436697b81e27b7f848d36782043b73c322bb2c9fa9cc55dc` |
| `review-animations` | `SKILL.md` | `27c1ec78634a08bcb588229497f4fbc3bcb9db8f8032dcdd275eb844f30fc004` |
| `review-animations` | `STANDARDS.md` | `12b1a9dcee667981294ea065651b755910977f676e6300a31614003cde444db9` |

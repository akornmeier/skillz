---
name: full-send
description: "Takes a change unattended from its current state to a merged PR: prove it, file it, babysit review and CI, then merge. Use when the user says \"full send\"."
---

# Full Send

Own the work unattended until merged or handed off. Require explicit "full send" before assuming autonomy.

Permissions granted:
- Merge once Merge Gate and stateless spec guard pass; rebase and `--force-with-lease` this branch only.
- **Testing permission:** run any test method Proof needs (browser, simulators/devices, dev servers, screenshots, visual checks) without asking, overriding ask-first/leave-to-user project rules while keeping command/fixture rules. Never grants production edits, data deletion, prompt bypass, or exhausting metered quotas.

## Spike Mode

For a throwaway **spike** or prototype, skip planning/review: leave unpushed or open a draft PR marked `Review: unreviewed (spike)` (`spec_guard.py prepare --draft` per [change-bar.md](../sol-loop/references/change-bar.md#review-line)) and **never merge**. Promoting requires normal proof, `sol-loop`, and Merge Gate.

## Steps

1. **Finish the change.** Fresh thread per phase/PR; note start time (45-min / 35-turn cap before Step 4). Branch off default if needed. Check `specs/COURSE.md` Protected Boundaries and follow [change-bar.md](../sol-loop/references/change-bar.md#scope-simplicity-tests). Disable auto-merge and dequeue any existing PR before pushing.
2. **Prove it (cheap first).** Observe negative control + focused checks ([check tiers](../sol-loop/references/change-bar.md#check-tiers)); hold costly soaks/paid runs until after review. Before any paid run, verify quota (refuse/ask if below worst-case estimate, `<20%` buffer, or unverified). Inspect UI/runtime directly. Commit the candidate (`<r1-sha>`).
3. **Pipeline CI & review (`sol-loop`).**
   - Fetch `origin`, compute `base=$(git merge-base HEAD origin/<base>)`, and run `../sol-loop/scripts/footprint.py --base "$base" [--plan <spec> --phase <N>] --context <ctx> --review-bundle <file> --json`, `../planf3/scripts/spec_guard.py check --base origin/<base> --head HEAD [--spec <plan>] --json` (no `--pr-body`), and secret checks. Pause and ask on any unwaived `pause: true` tripwire.
   - **Early draft PR (CI+review overlap):** when local checks pass, diff is not `plain_doc_only`, and no PR exists, stamp `Review: unreviewed (in review)` via `../planf3/scripts/spec_guard.py prepare --draft` (applying JSON `review_line` on authorized handoff hits per change bar), push, and open a draft PR (`file-pr` publish-only) so CI runs alongside `sol-loop` R1. Keep one writer per branch (no edits while reviewers run; fold draft-CI failures into R2 `--delta-from`).
   - Run `sol-loop` passing the pre-built bundle (flagship R1; bounded fast/mid-tier routine R2 per change bar; 2-flagship high-risk). On `Stuck`/unwaived `pause: true`, ask with stuck summary (PR stays draft). On `UNREVIEWED`, keep draft `Review: unreviewed (<reason>)` and ask before Step 5.
4. **Costly proof once, prepare receipt & push.** Commit exact reviewed tree (`<reviewed-sha>`). Run any costly soak/paid suite **once** (`specs/(completed/)?*.plan.md` `- Evidence:`/`[x]` updates preserve `patch-id`). Rebase onto `origin/<base>` if needed, then run one pre-push gate:
   `python3 ../planf3/scripts/spec_guard.py prepare --base origin/<base> --head HEAD --reviewed-head <reviewed-sha> [--spec <plan>] --body-in <in> --body-out <out> --review-line "<line>" [--draft] --json`
   (restamps live `head` on clean rebase; apply change bar's JSON `review_line` on authorized handoff hits). On `patch-id` mismatch, re-run `sol-loop` before pushing. On match, push (`--force-with-lease` if rebased) and create/update PR via `file-pr` publish-only (Proof, optional `<details>`, `Footprint:`, `Review:`). **Never mark an early draft ready** until covering review and required CI pass on the receipt's exact live `head`. Hand off on unauthorized protected/course/criteria hits.
5. **Babysit (`babysit-pr`).** Use one watcher (`watch_pull_request` in T3 Code, `pr-wait` elsewhere). Fix real findings/CI failures with proof + `sol-loop` + `spec_guard.py prepare` before pushing. Mark early draft ready once covering review and required CI are green on the receipt's exact live `head`. Stop on two-attempt limit.
6. **Merge (or hand off).** Fetch `origin`, read live PR head SHA & live body, run `spec_guard.py check --base origin/<base> --head <live_head_sha> [--spec <plan>] --pr-body <live_body_file> --json` pre-merge. **Force handoff** in Spike mode or on unauthorized [change-bar handoff triggers](../sol-loop/references/change-bar.md#scope-simplicity-tests). Else confirm Merge Gate and merge head-pinned (`expectedHeadSha` with `auto: false` or `--match-head-commit`). Never `--admin` or auto-merge while pending.
7. **Report.** Summarize PR link, merge commit/handoff, proof, `Footprint:` (advisory tripwires only — never edit `COURSE.md` for a file-size warning), decisions, doc/plan updates. End linked plan batches with **Suggested next steps** (in T3 Code, [T3 Code Next-Step Buttons](../planf3/SKILL.md#t3-code-next-step-buttons)).

## Merge Gate

On latest commit: proof covers diff; `Review:` `patch-id` matches `HEAD` (`spec_guard.py check`; `approved`/`waived`: `head` matches `HEAD`, `rebased: false`); PR ready (not draft); required checks green on that `head`; findings fixed/dismissed with reason; required approvals met, no changes-requested; branch up to date and mergeable.

## Asking the User

Use the harness question tool (`AskUserQuestion`, `request_user_input`, etc.) — in T3 Code call `unwatch_pull_request` first. Include PR link, blocker, and options (recommendation first). Ask only when blocked:
- Cannot prove change, merge gate cannot pass, goal materially ambiguous, or another PR obsoletes this one.
- Out-of-grant action (production edit, data deletion, outside-repo edit, closing a PR, force-pushing another branch).
- Protected paths, governed `COURSE.md`/ADR edits, accepted `ac-*` changes, high-risk/`>800`-LOC handoff, unwaived `pause: true` tripwire, or blocked-dependency pivot.
- **45 minutes** or **35 turns** before Step 4, external quota `<20%`, or [two-attempt stop](../sol-loop/references/change-bar.md#scope-simplicity-tests).

Without a question tool (or answer), leave PR open/unmerged and open your final message with the question.

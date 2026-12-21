---
name: hillclimb
description: Frames an improvement goal as a council-scored hill climb (target items, scoring unit, pass bar, scope limits, a three-provider council) and runs fix-and-rescore rounds until every member scores every item at or above the bar. Use when the user says "hillclimb" or "hill climb", or asks to keep improving something until a review council agrees it reaches a target score.
---

# Hillclimb

Turn "make it better" into a fixed frame, then climb: the council scores every item, you fix blockers, and active members rescore until every member clears the bar. This skill owns frame, roster, and round briefs; follow [council](../council/SKILL.md) for delegation, round counting, results table, and satisfaction/deadlock rules.

## 1. Frame the goal

Fill each field (use defaults when silent):
- **Target:** exact enumerated items (e.g. non-gitignored `skills/*/`, PR files, doc pages). Cannot score "everything".
- **Unit:** one score per item; overall score = member's lowest item score.
- **Bar:** every member scores every item >= 9/10.
- **Rubric:** 3–5 dimensions from request/repo guide; else correctness, effectiveness, economy, safety. Name unusual items so members judge against intent.
- **Out of scope:** no new features, no non-error restructuring, nothing outside target, no unapproved paid/model-run checks, plus user limits.
- **Checks:** commands that must pass every round (tests, linters, validators).
- **Delivery:** branch + PR named from user's words if requested; else commits on a branch.

Ask only when target cannot be enumerated or request conflicts with a default (propose default).

## 2. Set the council

- Use user-named members; else one each from Claude (latest Opus), OpenAI (latest flagship, e.g. GPT Astra), and Muse (latest flagship) at council's effort.
- Resolve exact model IDs at runtime (`orchestrator_capabilities` in T3 Code or harness list); never reuse memorized IDs. Pick top tier and state which.
- Stop before round 1 if any member is unavailable or `<3` providers are reachable; never substitute.
- Record provider, model ID, and effort in the frame. Keep roster fixed (a replacement starts a new table column).

## 3. Prepare round 1

Fix known issues and run checks first; show frame, roster, and checks in a few lines. When delivering a PR, branch, commit, and open a draft PR via `file-pr` (`Review: unreviewed (council pending)` via `spec_guard.py prepare --draft`) before round 1 so members review the same commit (if nothing to commit yet, open draft on first fixes; if nothing to fix, open no PR). Build the brief from [references/brief.md](references/brief.md) and send complete/unchanged to all members in parallel (no history).

## 4. Run rounds

1. Wait for all active members before editing; they read the same checkout.
2. Merge findings by item; verify every claim against source before acting or logging (reviewer claim != proof).
3. Fix verified blockers with smallest edits; decline rest (out of scope, unverified, nits, features) with one-line reasons. Delegate large disjoint fixes to separate-file subagents.
4. Run checks per [change bar](../sol-loop/references/change-bar.md#check-tiers) (reusing unchanged results), commit, and push if delivering a PR (stays draft until all satisfied at live head).
5. Send the next-round brief (frame, ledger, delta) to every unsatisfied member and any satisfied member whose scored items changed since the commit they approved. **Skip** already-satisfied members only when zero target items changed (for example, a round that only declines/resolves disputed findings without editing files; carry their prior score forward in the results table). Any edit to a target item requires every member to rescore the new commit.

Stop on council satisfaction, or stop and ask on plateau (no member's lowest score rises from prior round, showing what holds each low). Post-satisfaction, apply only pure error fixes (disclose non-behavior fixes; behavior fixes trigger another round).

## 5. Report

Put council's results table in the PR body (noting cells are lowest per-item scores). Once satisfied, stamp the council `Review:` line via `spec_guard.py prepare --reviewed-head <sha>` (meeting change-bar independence quorum) and mark ready only once required CI passes on that exact `head`; else keep draft. Report rounds, main changes, declined follow-ups, checks run, and unverified items.

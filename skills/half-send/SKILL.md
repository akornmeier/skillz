---
name: half-send
description: "Does full-send's unattended prove, file, and babysit work but stops with the PR ready for the user to merge, never merging. Use when the user says \"half send\", even as a closing \"half send.\" that reads like emphasis."
---

# Half Send

Thin alias for [full-send](../full-send/SKILL.md) with **`merge: never`**. An explicit "half send" grants full-send's unattended workflow, testing permission, proof, early draft-PR CI+review overlap, `sol-loop`, stateless `spec_guard.py prepare`/`check`, `babysit-pr`, and ask/budget/quota/tripwire stops without merge permission.

## Overrides

- **Never merge:** disable existing auto-merge and dequeue the PR before starting and before each push (block if you cannot). Never merge, enable auto-merge, enter a merge queue, push to the default branch, or bypass protection. Rebase + `--force-with-lease` on this branch only.
- **Stop at readiness gate:** never mark an early draft PR ready until covering review and required CI pass on the receipt's exact live `head`. Replace Merge with a live check (fetch `origin`, inspect live head/body/base/checks/reviews/mergeability, run `spec_guard.py check --base origin/<base> --head <live_head_sha> --pr-body <live_body_file>`). Call `unwatch_pull_request` in T3 Code before handoff or questions.
- **Verdicts:** **Ready to merge** (open & unmerged), **Waiting for required approval** (only human approval left), or **Blocked** (stuck/unreviewed `sol-loop`, budget/quota/2-attempt stop, or any [change-bar pause/handoff trigger](../sol-loop/references/change-bar.md#scope-simplicity-tests); unreviewed PR stays draft).
- **Report:** PR link, final head, verdict, proof, `Footprint:`, reviewer outcome, decisions, doc/plan updates, remaining risks, confirmation the PR is open and unmerged, and updated **Suggested next steps** on linked plan batches (in T3 Code, [T3 Code Next-Step Buttons](../planf3/SKILL.md#t3-code-next-step-buttons)).

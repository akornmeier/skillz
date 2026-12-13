---
name: council
description: 'Runs a three-model review council: one high-effort delegate from each of three providers reviews the work and scores it out of 10, repeating rounds until all are satisfied. Use when the user says "council".'
metadata:
  harness: "claude, codex, muse"
---

# Council

Before an audit, address outstanding PR comments, fix known issues, and run
relevant checks. Give council the updated implementation; do not defer known
fixes until reviews return. If the user wants to discard the implementation
and explore new ideas, skip fixes to code being replaced.

Bring in three delegates to help with the user's request, usually for review
or feedback. Use one strong model from each of three different providers, at
high reasoning effort. If the user's instructions name council members, use
those. Otherwise pick the latest flagship model from three providers, for
example Claude Opus, OpenAI's latest flagship (such as GPT Astra), and Gemini Neon or Meta Muse.

Examples:

- Claude Opus 5.5 (`xhigh`)
- Muse Wonder Full (`xhigh`)
- Codex GPT-6.3 Astra (`xhigh`)
- Gemini 4 Neon (`xhigh`)

In T3 Code, use `orchestrator_capabilities` to resolve the models, then
`delegate_task` to start one delegate per model in parallel. Elsewhere, use
the harness's subagent tools. If you cannot reach three providers, or a named
member is unavailable, report it instead of substituting.

Give each delegate the request and relevant context. For review or feedback,
keep their work read-only. Collect their responses and summarize the useful
findings, disagreements, and recommended next steps.

For a code review, ask each delegate for a score out of 10. Apply the
[change bar](../sol-loop/references/change-bar.md) first and put its result
in the brief; delegates run no suites.
Count each full review pass as one round.
A fresh review after fixes starts a new round.

If the work ends in a pull request, put the results in the PR description.
Put this section before the closing model and harness line. Once every member
is satisfied at a commit and the satisfied members meet the change bar's
independence quorum, also add the change bar's council Review line for that
commit:

```markdown
## Council review

Rounds: 2

| Delegate    | Round 1 | Round 2 |
| ----------- | ------- | ------- |
| Claude Opus | 7/10    | 9/10    |
| GPT Astra   | 8/10    | 10/10   |
| Meta Muse   | 7/10    | 9/10    |
```

If a delegate gives no score, write `no score`. Do not invent one.
If the PR is open, edit the description. Do not post a comment for this.
If there is no PR, put the same results in the final reply only.

If you agree with their recommendations, make the changes and request a fresh
review after. Continue this process until all delegates are satisfied with the
outcome: every score is at least 9/10, or the user's own bar if they set one.
A finding you declined as out of scope, with a written reason, does not block
satisfaction. If an in-scope item stays disputed after two rounds, stop, show
both sides in 2-3 lines each, and let the user decide.

A plan or spec review stops after 3 rounds unless the user set another cap;
report the scores and what remains. After round 1, list findings that add
criteria, deliverables or files as follow-ups unless the user approves them.
`hillclimb` keeps its own stop rules.

Do not let repeated reviews result in scope creep. It is your job to fight to
keep scope limited.

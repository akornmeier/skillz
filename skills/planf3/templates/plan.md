# Plan: Paginate the orders list

- Created: 2026-01-01
- Milestone: none
- Refs: none
- Status: active
- Pre-authorized: none
- Complexity budget: +1 new file, 0 new deps, 0 new flags; Areas: orders
- Simpler shape rejected: inline limit check in controller — duplicates validation across two endpoints
- Deletes: none (additive)

## Goal

Why the work exists and what changes for the user, in one short paragraph.

## Acceptance criteria

- [ac-default] `GET /orders` without `pageSize` returns 20 orders.
- [ac-max] A `pageSize` above 100 returns 100 orders.

Non-goals: cursor pagination.

Constraints: no new dependencies. Rollback: revert PR (pure additive query param).

Open decisions: none.

## Phase 1: Page size

### [ ] task-parser: Parse the page size

- Serves: ac-default, ac-max
- Depends: none
- Files: `src/orders/query.ts`, `src/orders/query.test.ts` (new)
- Read `pageSize` from the query, default 20, clamp to 100.
- Check (agent): `pnpm test -- query`
- Expect: exit 0; negative control fails before fix; missing gives 20, 500 gives 100, 7 gives 7.
- Evidence: Not run.

### [ ] task-docs: Document the cap

- Serves: ac-max
- Depends: none
- Files: `docs/api/orders.md`
- Check (agent): `grep -n "pageSize" docs/api/orders.md`
- Expect: one match that names the 100 cap.
- Evidence: Not run.
- Check (owner): Load a large page in staging.
- Expect: 100 rows, no timeout.
- Evidence: Not run.

## Validation

- Check (agent): `pnpm test`
- Expect: exit 0.
- Evidence: Not run.

## Notes

What a builder needs that the tasks do not say: decisions, risks, links. Mermaid allowed.

## Amendments

---
type: Task
id: CE-314
title: 'criterion set: recompute or choose the Claimed-by cell (--claimed-by)'
brief: Add --claimed-by or recompute the Claimed-by cell
pri: LATER
state: closed
deps: []
goals: [G-2]
source: session 2026-12-11b
created: 2026-12-11
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

criterion set: recompute or choose the Claimed-by cell (--claimed-by)

`criterion set` cannot choose which marker file is the claimant, so a criterion claimed in two files gets the wrong Claimed-by cell.
Source: zanzibar feedback, entry '2026-12-10: criterion set cannot choose which marker file is the claimant'.
Verified: `criteria.py::CLAIMED_BY` only; no --claimed-by flag exists; no task covers it.
Fix sketch: a --claimed-by option, or recompute the cell from the markers.

## Traps

## Read first

- graph-reachability-zanzibar-index docs/context-engine-feedback.md, '2026-12-10: criterion set cannot choose which marker file is the claimant'

## Log

- 2026-12-22d (claude-code/opus-5.6): Planned, not started (DEC-472 stops new tasks before the move to another machine). Plan: docs/evidence/next-batch-record-integrity-plan-2026-12-23.md
- 2026-12-24b (claude-code/sonnet-5.6): closed: criterion set --claimed-by chooses the claiming file a row names (c3017c02, DEC-486)
  residual risk: none
- 2026-12-24b (claude-code/sonnet-5.6): The reply names the other claiming files when the cell is kept too (83896fab); AC-291 is tested. Its decision is DEC-486.

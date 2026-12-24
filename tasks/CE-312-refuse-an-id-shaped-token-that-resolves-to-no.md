---
type: Task
id: CE-312
title: Refuse an id-shaped token that resolves to no record in session close, comment, record new and ask answer text
brief: 'US-31/US-32: refuse unresolved id-shaped tokens before stamping'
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

Refuse an id-shaped token that resolves to no record in session close, comment, record new and ask answer text

Digest text written by session close is not checked against the repo's id format: a run-together or unresolved id gets stamped. Owner: "we should use lint to catch that earlier" (US-31, amended).
Source: zanzibar feedback, entry '2026-12-07: digest text written by session close is not checked against the repo's id format'.
Verified: no task covers it; CE-307 is only the G-D3 `file::symbol` half (`guards.py::links`), not id-shape.
Fix sketch: refuse the write before stamping, in session close, comment, record new and ask answer text. Related: CE-213 (record-id twin), US-32.

## Traps

## Read first

- graph-reachability-zanzibar-index docs/context-engine-feedback.md, '2026-12-07: digest text written by session close is not checked against the repo's id format'

## Log

- 2026-12-22d (claude-code/opus-5.6): Planned, not started (DEC-472 stops new tasks before the move to another machine). Plan: docs/evidence/next-batch-lint-ids-plan-2026-12-23.md
- 2026-12-22d (claude-code/opus-5.6): Zanzibar's note, read 2026-12-23: the check must let text quote a bad token as an example (a code span, say), or the bug cannot be described.
- 2026-12-24b (claude-code/sonnet-5.6): closed: unresolved and run-together ids are refused where the text is written (dc817356, c02cb0bd, DEC-487)
  residual risk: INV-293

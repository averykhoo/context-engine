---
type: Task
id: CE-313
title: 'Session close/start gate-neutral: the engine enforces receipt and id-shape checks itself so repos need not scan records'
brief: 'US-32: engine does receipt and id-shape checks itself'
pri: LATER
state: closed
deps: [CE-312]
goals: [G-2]
source: session 2026-12-11b
created: 2026-12-11
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

Session close/start gate-neutral: the engine enforces receipt and id-shape checks itself so repos need not scan records

A repo's gate that reads records fights the engine's own record commits over freshness keys. Owner principle (US-32): tests on docs should not cover the record commits; deconflict engine records and the repo's gate.
Source: zanzibar feedback, entry '2026-12-07: record commits and the gate's freshness keys fight over sequencing' (recurred 2026-12-11).
Verified: technical asks overlap CE-279, CE-297, CE-309, CE-211 (comments filed there); ASK-64 closed. This is the residual: the engine enforces the receipt and id-shape checks itself so a repo need not scan records, and says which checks may read records (a framework rule).
Depends on CE-312 (id-shape refusal); owner words US-31, US-32. Bears on the 0.7 contract (Gate section).

## Traps

## Read first

- graph-reachability-zanzibar-index docs/context-engine-feedback.md, '2026-12-07: record commits and the gate's freshness keys fight over sequencing'

## Log

- 2026-12-22d (claude-code/opus-5.6): Planned, not started (DEC-472 stops new tasks before the move to another machine). Plan: docs/evidence/next-batch-lint-ids-plan-2026-12-23.md
- 2026-12-24b (claude-code/sonnet-5.6): closed: the rule that a repo's gate need not re-check engine records is stated and pinned (96e5caa1)
  residual risk: none

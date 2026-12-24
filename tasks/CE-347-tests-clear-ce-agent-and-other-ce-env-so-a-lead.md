---
type: Task
id: CE-347
title: Tests clear CE_AGENT (and other CE_* env) so a lead's environment does not fail session-starting tests
brief: "Seen in CE-346: CE_AGENT=CE-346 set -> 7 tests fail 'session_start is the coordinator's'; conftest should unset it"
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-21a
created: 2026-12-21
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

Tests clear CE_AGENT (and other CE_* env) so a lead's environment does not fail session-starting tests.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-22d (claude-code/opus-5.6): Planned, not started (DEC-472 stops new tasks before the move to another machine). Plan: docs/evidence/next-batch-kit-small-plan-2026-12-23.md
- 2026-12-24b (claude-code/sonnet-5.6): closed: tests drop CE_SESSION, CE_ACTOR, CE_AGENT and CE_CO_AUTHOR at import (1beae87a)
  residual risk: none

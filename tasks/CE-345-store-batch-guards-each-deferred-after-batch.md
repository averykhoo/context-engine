---
type: Task
id: CE-345
title: 'Store.batch guards each deferred after-batch callable: a raise becomes a WARNING, keeps the commit line and the missed-pause refusal'
brief: 'From CE-298 verifier4: the after_text join is unguarded; also KeyboardInterrupt after a committed close'
pri: LATER
state: closed
deps: []
goals: [G-2]
source: session 2026-12-20b
created: 2026-12-20
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

Store.batch guards each deferred after-batch callable: a raise becomes a WARNING, keeps the commit line and the missed-pause refusal.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-22d (claude-code/opus-5.6): Planned, not started (DEC-472 stops new tasks before the move to another machine). Plan: docs/evidence/next-batch-record-integrity-plan-2026-12-23.md
- 2026-12-24b (claude-code/sonnet-5.6): closed: a raise in deferred work is a warning, not a failed operation (490e31e8)
  residual risk: none

---
type: Task
id: CE-336
title: Refuse demoting a blocker below NEXT while a non-epic dependent sits in NOW or NEXT; refuse task new/dep add that put a blocked task in NEXT (DEC-374)
brief: 'gaps left by CE-275: demote-the-blocker, task new with pri NEXT and open deps, dep add on a NEXT task'
pri: NOW
state: closed
deps: []
goals: [G-3]
source: session 2026-12-20a
created: 2026-12-20
moved: 2026-12-20b
updated: 2026-12-20b
status: deprecated
closed: 2026-12-20b
---

Refuse demoting a blocker below NEXT while a non-epic dependent sits in NOW or NEXT; refuse task new/dep add that put a blocked task in NEXT (DEC-374).

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-20b (claude-code/sonnet-5.5): closed: done in 0c3ac1d6; verifier PASS, gate --tests green
  residual risk: INV-287

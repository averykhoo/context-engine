---
type: Task
id: CE-275
title: Board shows only open deps; promote and rerank keep a task out of NEXT while an open dep sits below NEXT, epics excepted (DEC-374)
brief: task list prints closed deps as if blocking (CE-28, CE-17); enforce DEC-374 at promote/rerank
pri: NOW
state: closed
deps: []
goals: [G-3, G-7]
source: session 2026-12-05b
created: 2026-12-05
moved: 2026-12-20a
updated: 2026-12-20a
status: deprecated
closed: 2026-12-20a
---

Board shows only open deps; promote and rerank keep a task out of NEXT while an open dep sits below NEXT, epics excepted (DEC-374).

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-11a (claude-code/opus-5.5): rerank: to NEXT: DEC-374, task list prints closed deps as blocking, misleading every rerank (G-3)
- 2026-12-20a (claude-code/sonnet-5.5): PROVISIONAL call: an epic (DEC-374 exception) is a task carrying the label 'epic'; no other marker exists in code (working.py::EPIC_LABEL). Show also lists closed deps apart as 'closed deps:'.
- 2026-12-20a (claude-code/sonnet-5.5): closed: CE-275: close; done in 4c9c024
  residual risk: INV-283

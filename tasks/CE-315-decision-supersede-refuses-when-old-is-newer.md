---
type: Task
id: CE-315
title: decision supersede refuses when OLD is newer than NEW (argument order)
brief: Refuse OLD newer than NEW; undo is CE-215
pri: NOW
state: closed
deps: []
goals: [G-2]
source: session 2026-12-11b
created: 2026-12-11
moved: 2026-12-18a
updated: 2026-12-18a
status: deprecated
closed: 2026-12-18a
---

decision supersede refuses when OLD is newer than NEW (argument order)

`decision supersede` takes OLD then NEW, and swapping them is easy and silently accepted.
Source: intervals feedback, entry '2026-12-10 · decision supersede takes OLD then NEW'.
Verified: `working.py::Engine.supersede` refuses self, an already-superseded OLD and a SUPERSEDED/REJECTED NEW, but never compares ages.
Fix: refuse (or warn) when OLD is newer than NEW. The undo is the general rollback, CE-215 (comment filed there), not a new op.

## Traps

## Read first

- intervals docs/context-engine-feedback.md, '2026-12-10 · decision supersede takes OLD then NEW'

## Log

- 2026-12-18a (claude-code/sonnet-5.5): closed: done in 3d19a7c
  residual risk: none

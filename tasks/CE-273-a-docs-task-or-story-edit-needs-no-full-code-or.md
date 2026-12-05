---
type: Task
id: CE-273
title: A docs, task or story edit needs no full code or fuzz gate (US-27)
brief: Prose and record edits never need the full gate; story edits check tests exist; new tests do. Start from zanzibar
pri: NEXT
state: open
deps: []
goals: [G-6, G-7]
source: session 2026-12-03a
created: 2026-12-03
moved: 2026-12-03a
updated: 2026-12-05b
---

A docs, task or story edit needs no full code or fuzz gate (US-27).

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-05b (claude-code/claude-opus-5-5): Owner 2026-12-05b (US-27 amendment): a story change presumably changes its tests too, but narrowing a story or adding pending items must not trigger the full gate.

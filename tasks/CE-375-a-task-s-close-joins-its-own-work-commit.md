---
type: Task
id: CE-375
title: A task's close joins its own work commit
pri: LATER
state: open
deps: [CE-363]
goals: [G-6]
source: session 2026-12-24b
created: 2026-12-24
moved: 2026-12-24b
updated: 2026-12-24b
---

A task's close joins its own work commit (`task close CE-n --paths ...`, one commit with `Closes:`).

The planner for CE-363 measured 27 of 358 commits saved and leans yes: it fits the owner's one commit per task at least (DEC-22). It costs running the lint and gate checks before the close writes, a commit path nothing uses today, and a change to FRAMEWORK §6.10's "`Closes:` after the work's commit". To be done after CE-363.

## Traps

- One commit per task stays; several closes are not joined.

## Read first

- DEC-22, DEC-36
- CE-363

## Log

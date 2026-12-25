---
type: Task
id: CE-375
title: A task's close joins its own work commit
pri: LATER
state: closed
deps: [CE-363]
goals: [G-6]
source: session 2026-12-24b
created: 2026-12-24
moved: 2026-12-25a
updated: 2026-12-25a
status: deprecated
closed: 2026-12-25a
---

A task's close joins its own work commit (`task close CE-n --paths ...`, one commit with `Closes:`).

The planner for CE-363 measured 27 of 358 commits saved and leans yes: it fits the owner's one commit per task at least (DEC-22). It costs running the lint and gate checks before the close writes, a commit path nothing uses today, and a change to FRAMEWORK §6.10's "`Closes:` after the work's commit". To be done after CE-363.

## Traps

- One commit per task stays; several closes are not joined.

## Read first

- DEC-22, DEC-36
- CE-363

## Log

- 2026-12-25a (claude-code/sonnet-5.6): Built in 4a6d0378 (DEC-504; AC-318). Measured since 2026-12-19: of 66 closes, 24 of 251 commits (10%) could be saved, 18 of them within 15 minutes of the work commit. CLAUDE.md was not edited: its line that Closes goes on task close's commit after the work's is now only the two-step case. Leftovers: CE-384, CE-385.
- 2026-12-25a (claude-code/opus-5.6): closed: task close --paths makes one commit of the work and the close (4a6d0378)

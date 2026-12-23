---
type: Task
id: CE-352
title: 'G-W5: an open owner question alone should not require a NOW item'
brief: Leave questions out of the empty-NOW rule, as rerank_due does
pri: LATER
state: closed
deps: []
goals: [G-2]
source: session 2026-12-22d
created: 2026-12-22
moved: 2026-12-22d
updated: 2026-12-22d
status: deprecated
closed: 2026-12-22d
---

G-W5 asks for one item at NOW while any board item not at HOLD is open, and an owner question counts as one. So a board whose only open item is a question waiting on the owner fails lint until the question is moved to NOW or answered. `working.py::Engine.rerank_due` already leaves questions out. Found by reading `working.py::Engine._now_short` and `::Engine._now_refill` (2026-12-22), not reproduced yet. The owner agreed to the fix ("sure", 2026-12-22).

Done when an open question alone does not require a NOW item, in lint and in the close and task-close warnings alike, while an open task still does, and FRAMEWORK and the by-hand lint page say so. Reproduce it with a failing test first.

## Traps

## Read first

## Log

- 2026-12-22d (claude-code/opus-5.6): CI run 51221949631 went red on tests/test_hold.py, which still pinned the old rule; test and AC-193 updated, and seen red with the exemption removed.
- 2026-12-22d (claude-code/opus-5.6): closed: Open questions need no NOW item (3df464f0); verified independently; CI green on bfb34f80 (run 51237426368). Leftover wording on CE-353

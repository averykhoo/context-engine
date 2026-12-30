---
type: Task
id: CE-328
title: Gate a snapshot, not the live tree (gate run --paths/--snapshot) so commit <subset> can go green under concurrent lanes
brief: adhoc built snapgate.py by hand; see gate.py::scope_id, check_commit
pri: NEXT
state: open
deps: []
goals: [G-6]
source: session 2026-12-18a
created: 2026-12-18
moved: 2026-12-30b
updated: 2026-12-30b
---

Gate a snapshot, not the live tree (gate run --paths/--snapshot) so commit <subset> can go green under concurrent lanes.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-30b (claude-code/opus-5.6): rerank: G-6, G-3: an adopter works round this by hand (docs/evidence/scratch-adopter-feedback-2026-12-18.md item 1). It has no design: plan first, and stop at the planner's open calls.

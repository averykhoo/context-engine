---
type: Task
id: CE-227
title: Trial a context-starved second verifier on high-risk tasks (10 tasks)
pri: SOMEDAY
state: closed
deps: []
goals: [G-1]
source: session 2026-11-10c
created: 2026-11-10
moved: 2026-12-27d
updated: 2026-12-27d
status: deprecated
closed: 2026-12-27d
---

Trial a context-starved second verifier (DEC-327, idea 4): on high-risk tasks, a second verifier gets only the spec (the task body and criteria) and the diff, with no plan and no builder report. It tests whether the plan's framing biases our verifier.

- Trial: 10 tasks. Record per task the defects each verifier found, their overlap, and the extra cost (about +$0.5 per task, since verifiers run cache-cold per US-23).
- Adopt it for a task class only if the starved verifier finds real defects the normal one missed.
- Define "high-risk" before the trial: for example, code touching the engine's write path, or an unpinned design.

## Log

- 2026-12-10a (claude-code/claude-opus-5-5): rerank: SOMEDAY. No exit criterion; a DEC-327 trial not yet started.
- 2026-12-27d (claude-code/opus-5.6): closed: dropped by the owner (DEC-511): never started; the idea moves to CE-327
  residual risk: none
- 2026-12-27d (claude-code/opus-5.6): Why dropped (DEC-511): never started since DEC-327, needs 10 high-risk tasks to show anything, serves no exit criterion. The idea is kept on CE-327.

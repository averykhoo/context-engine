---
type: Task
id: CE-367
title: An agent can still end an owner's decision with decision set REJECTED or DEFERRED
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-24b
created: 2026-12-24
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

An agent can still end an owner's decision with `decision set` REJECTED or DEFERRED.

CE-360 closed the `decision supersede` path only. `decision set` can still move an owner's own decision to REJECTED or DEFERRED with no owner words behind it; decision-set.md documents this as a rule the engine cannot check.

Done when an agent cannot do so without the owner's words behind it, or lint names it, or the owner accepts the rule as it is.

## Traps

- An agent recording the owner's own no or later must still be able to.

## Read first

- DEC-488
- `working.py::Engine.supersede`

## Log

- 2026-12-24b (claude-code/sonnet-5.6): Measured by the planner and again by the builder: of 490 decisions, 192 are the owner's own, and none would have been refused. INV-294 is retired; INV-23 now stands for BUILT only.
- 2026-12-24b (claude-code/sonnet-5.6): closed: decision set refuses to end an owner's decision without the owner's words (e965759a, 5585923e, DEC-496)
  residual risk: INV-298

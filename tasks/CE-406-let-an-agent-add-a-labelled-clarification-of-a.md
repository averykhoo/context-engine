---
type: Task
id: CE-406
title: Let an agent add a labelled clarification of a detail to an owner's decision
brief: the owner finds it fair for ambiguous details, never for core goals (SAID-55)
pri: LATER
state: open
deps: []
goals: [G-2]
source: session 2026-12-31a
created: 2026-12-31
moved: 2026-12-31a
updated: 2026-12-31a
---

Let an agent add a labelled clarification of a detail to an owner's decision.

Today an agent's call on an owner's decision is always its own decision plus a pointer (DEC-377, DEC-403). The owner finds a
clarification fair where it settles an ambiguous detail, never an ambiguous core goal. Wanted: a clarification written by
an operation, labelled as the agent's, awaiting review, that settles a detail only. Anything that touches a goal or changes
what was decided stays its own decision.

## Traps

- The engine cannot tell a detail from a goal: that rests on the agent and the review, so the design says who reviews and when.
- It loosens a framework rule, so a fable reader reviews it (DEC-529).
- `decision accept --owners` must not read a clarification as covered by the owner's acceptance.

## Read first

- `src/context_engine/decisions.py`

## Log

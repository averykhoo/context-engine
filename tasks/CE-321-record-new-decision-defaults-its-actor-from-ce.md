---
type: Task
id: CE-321
title: record new decision defaults its actor from CE_ACTOR
brief: Default from CE_ACTOR, flagged as an agent call
pri: LATER
state: closed
deps: []
goals: [G-2]
source: session 2026-12-11b
created: 2026-12-11
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

record new decision defaults its actor from CE_ACTOR

`record new decision` without --set actor=... does not default the actor from CE_ACTOR.
Source: python-peass feedback, bullet 9.
Verified: `working.py::Engine.record_new` takes the actor only from the fields given (accepted as plausible by the verifier).
Fix: default to the session's actor, flagged as an agent call.

## Traps

## Read first

- python-peass docs/context-engine-feedback.md, 2026-12-07 adoption review, bullet 9

## Log

- 2026-12-22d (claude-code/opus-5.6): Planned, not started (DEC-472 stops new tasks before the move to another machine). Plan: docs/evidence/next-batch-record-integrity-plan-2026-12-23.md
- 2026-12-24b (claude-code/sonnet-5.6): closed: a decision with no actor is refused, naming both flags to pass (ee284d78, DEC-484)
  residual risk: none

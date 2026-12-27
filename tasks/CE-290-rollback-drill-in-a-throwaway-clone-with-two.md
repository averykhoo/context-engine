---
type: Task
id: CE-290
title: Rollback drill in a throwaway clone with two sessions
brief: Never in this working tree
pri: NOW
state: closed
deps: []
goals: [G-7]
source: session 2026-12-06g
created: 2026-12-06
moved: 2026-12-27d
updated: 2026-12-27d
status: deprecated
closed: 2026-12-27d
---

Rollback drill in a throwaway clone with two sessions (fable review, ASK-59)

A shared file, a created file, a rename, one record undo of each kind, a crash partway; findings go into the runbook. Re-run its uncommitted arm once local history exists.

## Traps
- Never in this working tree: a throwaway clone outside the repo.

## Read first
- docs/evidence/rollback-review-fable-2026-12-06.md; docs/runbooks/procedures.md § Rollback and close

## Log

- 2026-12-27a (claude-code/opus-5.6): rerank: to NOW (G-7): rollback (FRAMEWORK 6.13) is done by hand and has never been drilled; CE-292's order puts this first, and DEC-322's amendment makes it a trigger for CE-215. Needs no owner.
- 2026-12-27d (claude-code/opus-5.6): closed: drilled three times in a clone; the faults it showed are corrected in the runbook and FRAMEWORK 6.13
  residual risk: INV-306

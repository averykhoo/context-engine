---
type: Task
id: CE-290
title: Rollback drill in a throwaway clone with two sessions
brief: Never in this working tree
pri: LATER
state: open
deps: []
goals: [G-7]
source: session 2026-12-06g
created: 2026-12-06
moved: 2026-12-06g
updated: 2026-12-06g
---

Rollback drill in a throwaway clone with two sessions (fable review, ASK-59)

A shared file, a created file, a rename, one record undo of each kind, a crash partway; findings go into the runbook. Re-run its uncommitted arm once local history exists.

## Traps
- Never in this working tree: a throwaway clone outside the repo.

## Read first
- docs/evidence/rollback-review-fable-2026-12-06.md; docs/runbooks/procedures.md § Rollback and close

## Log

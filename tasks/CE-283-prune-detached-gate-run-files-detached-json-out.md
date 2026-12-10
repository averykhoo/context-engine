---
type: Task
id: CE-283
title: Prune detached gate run files (detached/*.json, *.out)
brief: "housekeeping: delete old finished/abandoned detached state, never a running run's"
pri: LATER
state: closed
deps: [CE-279]
goals: [G-7]
source: session 2026-12-06c
created: 2026-12-06
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

Prune detached gate state: `<ledger dir>/detached/<id>.json` and `<id>.out` (CE-279, gate_detach.py) are gitignored and only grow. Housekeeping should delete finished, refused and abandoned runs' files older than a set age (keep the newest few that `gate status` shows), never a running run's; with a by-hand step in manual-mode.md and a test.

## Traps
- Never delete a file of a run `gate_detach.classify` calls running.

## Read first
- src/context_engine/gate_detach.py::runs, ::lines; DEC-400.

## Log

- 2026-12-10b (claude-code/sonnet-5.5): escalated: planner->fable: prune at each detached start (A), no criterion, test 5 added, .log files a follow-up, module constants
- 2026-12-10b (claude-code/sonnet-5.5): closed: built and verified; code in b36114b
  residual risk: none

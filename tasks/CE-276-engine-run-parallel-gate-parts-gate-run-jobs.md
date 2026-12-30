---
type: Task
id: CE-276
title: Engine-run parallel gate parts (gate run --jobs)
brief: needs the G-V3 lock first; ledger append is unlocked; mind CPU/8 GB with other sessions
pri: SOMEDAY
state: closed
deps: [CE-135]
goals: [G-1]
source: session 2026-12-05c
created: 2026-12-05
moved: 2026-12-30d
updated: 2026-12-30d
status: deprecated
closed: 2026-12-30d
---

Parts are separate commands and can run in separate processes today, but gate.py::_run_one appends the run ledger unlocked. Build a concurrent gate run only after CE-135 (G-V3 lock). Origin: US-10 'maybe in parallel', AC-60, CE-17 open call 1.

## Log

- 2026-12-22d (claude-code/opus-5.6): rerank: CI runs the whole gate here (DEC-458), but repos without CI keep the local path (DEC-20), so not dropped; no adopter declares gate parts today
- 2026-12-30d (claude-code/opus-5.6): closed: Dropped on the owner's word (DEC-526): no repo is known to use it, and CI jobs already run in parallel. INV-271 stays: FRAMEWORK 8.5 says not to run parts concurrently

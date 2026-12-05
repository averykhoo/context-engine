---
type: Task
id: CE-276
title: Engine-run parallel gate parts (gate run --jobs)
brief: needs the G-V3 lock first; ledger append is unlocked; mind CPU/8 GB with other sessions
pri: LATER
state: open
deps: [CE-135]
goals: [G-1]
source: session 2026-12-05c
created: 2026-12-05
moved: 2026-12-05c
updated: 2026-12-05c
---

Parts are separate commands and can run in separate processes today, but gate.py::_run_one appends the run ledger unlocked. Build a concurrent gate run only after CE-135 (G-V3 lock). Origin: US-10 'maybe in parallel', AC-60, CE-17 open call 1.

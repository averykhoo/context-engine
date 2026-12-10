---
type: Task
id: CE-247
title: Lint fails C0 control bytes in routed docs and records
pri: NOW
state: closed
deps: []
goals: [G-2]
source: session 2026-11-17b
created: 2026-11-17
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

Lint fails C0 control bytes in routed docs and records.

adhoc-microphone-array (AD-112 item 26): C0 control bytes in tracked docs pass lint; there is no such check in guards.py, okf.py or store.py. docs/evidence/engine-feedback-2026-11-17.md, F26.

## Traps

- Tab, newline and carriage return are not the target: allow them (CRLF files exist in adopters).
- Name the file, line and byte, so the fix is one edit; a stamped record's body needs a record op, not a hand edit.

## Read first

- docs/evidence/engine-feedback-2026-11-17.md: F26
- guards.py (the doc guards), store.py::Store._validate

## Log

- 2026-12-10b (claude-code/sonnet-5.5): builds G-D15 (control bytes in routed docs and records); escalated: planner->fable: C for stamped append-only bodies (DEC-429), DEL included, routes and records only
- 2026-12-10b (claude-code/sonnet-5.5): closed: built and verified; see commits f219be7 f4fac3b 390370e 40c72d0

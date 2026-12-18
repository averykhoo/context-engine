---
type: Task
id: CE-310
title: Refuse a write whose CE_SESSION names a closed session; name the caller's open one
brief: Refuse writes under a closed CE_SESSION; name the open one
pri: NOW
state: closed
deps: []
goals: [G-2]
source: session 2026-12-11b
created: 2026-12-11
moved: 2026-12-18a
updated: 2026-12-18a
status: deprecated
closed: 2026-12-18a
---

Refuse a write whose CE_SESSION names a closed session; name the caller's open one

A write made under another session's closed key is accepted silently, so records are attributed to a session that is over.
Source: audio-workspace feedback, entry 17 "A write under another session's closed key is accepted silently".
Verified: `store.py::Store._check_caller` checks only the key and actor shape, and `working.py::Engine._check` delegates to it; no task covers writes under a closed key (CE-215 is rollback, CE-84 only follows a closed session).
Fix sketch: refuse, and name the caller's own open session.

## Traps

## Read first

- audio-workspace docs/context-engine-feedback.md, entry 17

## Log

- 2026-12-18a (claude-code/sonnet-5.5): escalated: fix round after the 2nd verifier FAIL runs on opus (amend/correct test was vacuous)
- 2026-12-18a (claude-code/sonnet-5.5): closed: done in b7a28ab
  residual risk: none

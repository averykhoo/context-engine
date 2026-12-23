---
type: Task
id: CE-344
title: A DEFERRED owner decision does not settle a question at triage; poke the owner to resolve it
brief: 'DEC-460 call 4: refuse DEFERRED as an ask-decide source; orient raises deferred decisions'
pri: NEXT
state: closed
deps: []
goals: [G-7]
source: session 2026-12-20b
created: 2026-12-20
moved: 2026-12-22d
updated: 2026-12-22d
status: deprecated
closed: 2026-12-22d
---

A DEFERRED owner decision does not settle a question at triage: treat it as no decision; fable decides unless FRAMEWORK §6.5 keeps the call for the owner (it may weigh the deferred decision's stated opinion), and the owner is poked to resolve the deferred decision.

Owner words: DEC-460 (call 4 of the 0.7 wording draft). Today `ask decide` accepts a DEFERRED decision as a source; nothing written says so.

## Traps

- none yet

## Read first

- FRAMEWORK §5.3, §6.5; the ask decide code path (grep `DEFERRED` in src/context_engine)
- docs/evidence/contract-0.7-wording-draft.md call 4; §5.3 wording lands with CE-330

## Log

- 2026-12-22d (claude-code/opus-5.6): rerank: engine half of 0.7 wording call 4 (DEC-460), G-7. Order: its code lands just before CE-330's integration; the §5.3 wording lands with CE-330.
- 2026-12-22d (claude-code/opus-5.6): closed: Deferred owner decisions settle nothing and orient asks the owner to resolve them (8e0bea3c, e9867f97); verified independently; CI green on bfb34f80 (run 51237426368). Follow-up CE-353

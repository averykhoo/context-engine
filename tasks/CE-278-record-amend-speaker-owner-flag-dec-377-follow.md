---
type: Task
id: CE-278
title: record amend --speaker owner flag (DEC-377 follow-up)
brief: owner-spoken amendments covered by acceptance; DEC-377 follow-up to CE-251
pri: NOW
state: closed
deps: []
goals: [G-7]
source: session 2026-12-05c
created: 2026-12-05
moved: 2026-12-09b
updated: 2026-12-09b
status: deprecated
closed: 2026-12-09b
---

Add `--speaker owner` to `record amend`, so an amendment that carries the owner's own words is entered with the owner as speaker and the engine counts it as covered by an owner's acceptance.

DEC-377 (CE-251) says this flag is "filed as a follow-up"; this is that task. Until it exists, `decision accept --owners` holds back every owner decision whose `## Amendments` hold an entry the engine did not write (`decisions.py::hand_amendments`).

## Traps
- The owner's words are recorded verbatim by the coordinator only (contract, §6.2); the flag must not let an agent claim the owner as speaker unchecked.
- A new guard needs a sabotage line.

## Read first
- DEC-377; `src/context_engine/decisions.py::hand_amendments`, `amendment_actors`, `OP_OWNED_LEADS`.

## Log

- 2026-12-09b (claude-code/claude-opus-5-5): escalated: planner->fable (DEC-419 batch): rulings in .scratch/ce-237-related/fable-rulings.md; plan .scratch/ce-237-related/plan.md
- 2026-12-09b (claude-code/claude-opus-5-5): agent call (cheap to undo): dep on CE-251 removed; CE-278 needs only CE-251's shipped code (f8106d8), and CE-251's remainder is filing repair questions in adhoc/audio-workspace (DEC-421). Entry shape: DEC-420 (ASK-65 option 1).
- 2026-12-09b (claude-code/claude-sonnet-5-5): closed: record amend --speaker owner per DEC-420; verifier PASS
  residual risk: INV-275

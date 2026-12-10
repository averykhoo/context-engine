---
type: Task
id: CE-306
title: 'Carry out DEC-428: a task commits on its targeted tests; the full gate runs at the end of a batch or when change outgrows the tests'
brief: Keep a commit gate, minutes not an hour; push stays whole-gated plus Linux; contract text waits for 0.7
pri: NOW
state: closed
deps: []
goals: [G-4, G-6]
source: session 2026-12-10b
created: 2026-12-10
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

Carry out DEC-428 (owner, 2026-12-10b): a task is complete on its tests (the targeted tests plus lint and the readers); the full gate runs only at the end of a batch, before a push, or earlier when so much has changed that targeted tests alone do not inspire confidence. Every adopter may work this way, so it is framework text, not just this repo's. The owner keeps a commit gate, but "1 hour is a bit much" (DEC-428 amendment): the commit gate must be the targeted tests, minutes not an hour.

- `context-engine commit` refuses a code path until the `code` scope is green (`gate.py::check_commit`): give it a way to accept a passing targeted run (e.g. `gate run --tests <nodeids>` recorded as a partial result) so a task commit is not blocked on the hour-long gate; the push check stays whole.
- FRAMEWORK §6.8/§8.5 (G-V1), `docs/runbooks/gate.md`, procedures.md and the contract's Gate paragraph say when the full gate runs; contract wording waits for the 0.7 bump (ASK-67).
- This repo's CLAUDE.md § Gate ("Before a commit touching src/ or tests/ ...") follows.

## Traps

- The push stays gated on the whole gate plus the Linux check (DEC-22, DEC-405); only task completion loosens.
- Sabotage still applies to every new test or guard.

## Read first

- DEC-428, DEC-405, `src/context_engine/gate.py::check_commit`, CLAUDE.md § Gate

## Log

- 2026-12-10b (claude-code/sonnet-5.5): ASK-72 (owner-only CLAUDE.md § Gate edit, diff in the body) and ASK-73 (may the close accept --tests, default keeps whole gate) filed 2026-12-10, board only.
- 2026-12-10b (claude-code/sonnet-5.5): CLAUDE.md § Gate is owner-only: the proposed edit naming the --tests commit route is the full diff in the body of ASK-72 (ASK-73 asks whether the close may accept a --tests run)
- 2026-12-10b (claude-code/sonnet-5.5): escalated: planner->fable: A (key a targeted row on the whole require scope's content id); selection check stays names-each-changed-test-file plus INV-277; gate.md stays under 8000 bytes (stop, never raise the cap); close CE-306 and put the CLAUDE.md diff in ASK-72, the close question in ASK-73
- 2026-12-10b (claude-code/sonnet-5.5): closed: gate run --tests and the targeted commit route built (e836a5f); push stays whole-gated

---
type: Task
id: CE-408
title: Lint ties agent_amend_from to the amendments an older engine really wrote
brief: 'the date can be moved forward again to excuse later entries; fable: not a blocker'
pri: LATER
state: open
deps: []
goals: [G-2]
source: session 2026-12-31a
created: 2026-12-31
moved: 2026-12-31a
updated: 2026-12-31a
---

Tie `[guards] agent_amend_from` to what an older engine really wrote.

CE-405 lets a repo start G-D10's ban on agent amendments at its upgrade day. Nothing ties that day to the real upgrade, so
the date can be moved forward again, by a tracked edit, to excuse later entries. The write refusal still holds, so only
an older engine on another machine, or a hand-forged entry with its op line, could benefit. Found by the fable review of
CE-405 (DEC-529), which judged it no blocker.

Two options: lint fails a key later than the newest plain agent `amend` op line on an owner's decision plus one day (cheap,
no new operation); or `upgrade` writes the date with an op line, and lint fails a key with none.

## Traps

- none yet

## Read first

- `src/context_engine/guards.py`

## Log

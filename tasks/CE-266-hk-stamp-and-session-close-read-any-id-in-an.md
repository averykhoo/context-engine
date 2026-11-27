---
type: Task
id: CE-266
title: "hk stamp and session close read any id in an asked receipt as raised, so 'none raised: ASK-n' stamps ASK-n"
brief: Read raised ids from ask.raised op lines, not receipt wording; sabotage both checks
pri: LATER
state: closed
deps: []
goals: [G-1]
source: session 2026-11-27e
created: 2026-11-27
moved: 2026-11-27f
updated: 2026-11-27f
status: deprecated
closed: 2026-11-27f
---

hk stamp and session close read any id in an asked receipt as raised, so 'none raised: ASK-n' stamps ASK-n.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-11-27e (claude-code/claude-opus-5-5): Found 2026-11-27e in adhoc-microphone-array (verifier .scratch/ce-263/rollout2-adhoc-microphone-array-verify.md Part B, reproduced with hk run start --check): working.py::Engine._hk_stamp takes every working.py::ID_RE match in an asked receipt, so 'none raised: ASK-30 still to be raised in chat' plans 'hk stamp ASK-30: last_asked 2026-11-27c'. working.py::Engine.session_close's check uses the same findall, so a closer who cannot reach the owner must name the NOW/NEXT ask to close, and the stamp then resets its overdue clock. Fix: stamp from ask.raised op lines (or the stub's asked field), skip a 'none ...' receipt, and give session_close's named-set check the same reading.
- 2026-11-27f (claude-code/claude-opus-5-5): closed: hk stamp and session close read only the ids an asked receipt opens with (ledger.py::asked_ids, shared); 'none raised: ASK-30 ...' names none (2ccbc9f, 867dbbe; gate 2320 passed; verifier PASS round 2)
  residual risk: INV-269

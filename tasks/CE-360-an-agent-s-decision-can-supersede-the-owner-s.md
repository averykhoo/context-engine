---
type: Task
id: CE-360
title: An agent's decision can supersede the owner's, and nothing says so
brief: Found while checking CE-349, there before it
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-22d
created: 2026-12-23
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

Found by CE-349's verifier, 2026-12-23, and there before CE-349: in a test repo the owner's DEC-1 was superseded by an agent's DEC-2 (`working.py::Engine.supersede`). The operation was accepted, DEC-1 stopped counting as owner intent, and lint reported nothing new. Tried with the test suite's smaller config, not this repo's full one.

Done when an agent's decision cannot make an owner's decision stop counting without owner words behind it, or lint names it, and FRAMEWORK says which.

## Traps

- An agent recording the owner's own newer words is `actor: owner`, and must still be able to supersede.

## Read first

- `working.py::Engine.supersede`, and CE-349's rule for `working.py::Engine.retire`

## Log

- 2026-12-24b (claude-code/sonnet-5.6): Measured by the plan and re-measured by the verifier: of 479 decisions then, 4 were SUPERSEDED, all agents' calls, so no past record is affected.
- 2026-12-24b (claude-code/sonnet-5.6): closed: decision supersede refuses to replace an owner's decision with an agent's own call (a8637607, 2b139a1b, DEC-488)
  residual risk: INV-294

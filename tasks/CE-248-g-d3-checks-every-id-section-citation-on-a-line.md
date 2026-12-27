---
type: Task
id: CE-248
title: G-D3 checks every id-section citation on a line, not only the first (INV-262)
brief: measure new reds in each adopter (read-only lint) before landing; a wider check may need CE-239 waivers
pri: LATER
state: closed
deps: []
goals: [G-6, G-2]
source: session 2026-11-17b
created: 2026-11-17
moved: 2026-12-27a
updated: 2026-12-27a
status: deprecated
closed: 2026-12-27a
---

G-D3 checks every id-section citation on a line, not only the first (INV-262).

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-24b (claude-code/sonnet-5.6): Built and merged (841f2a0a, 469e1aaf; DEC-500; AC-301), CI green on 724da530. Stays open: the brief asks for the new reds to be measured in each adopter, read-only, before landing, and no adopter repo was on the build machine. That needs a machine that holds them, before main moves to this code. Residual to file at the close: in a stamped record at rest only the first citation on a line is checked (INV-262 is retired).
- 2026-12-24b (claude-code/sonnet-5.6): Measured read-only, the old engine (994a0f8d) against the new, in four adopters (the zanzibar index, python-peass, multiinterval, adhoc): identical lint output, 0 new reds; a planted bad second citation is missed by the old engine and caught by the new. Only thing left: audio-workspace, which is only on the owner's PC; measure at its upgrade. It does not block main.
- 2026-12-27a (claude-code/opus-5.6): closed: every citation on a line is checked at each write; built, on main, and measured in four adopters with no new reds
  residual risk: INV-305

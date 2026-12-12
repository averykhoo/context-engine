---
type: Task
id: CE-323
title: "Kit template: exclude the adopter's register (docs/invariants.md) from the example code gate scope"
brief: prefer the template example over a lint guard; a guard turns adopters red (DEC-438)
pri: LATER
state: open
deps: []
goals: [G-3]
source: session 2026-12-12a
created: 2026-12-12
moved: 2026-12-12a
updated: 2026-12-12a
---

Adopter kit template: the commented example `[gate.scopes.code] exclude` in
`src/context_engine/kit/context.toml.template` leaves out `docs/invariants.md`, an adopter's default
`[working] register`. So an adopter's residual-filing `task close` stales its code gate, the same
problem CE-297 fixed for this repo (and CE-309's `tier_here` meets it in every adopting repo).

Preferred: add `docs/invariants.md` to the template's example exclude (cheap; adopters take it on
upgrade). Not preferred: a lint guard that the configured register is outside the required scope,
since it turns existing adopters red and is not cheap to undo (DEC-438, fable's ruling).
Check first: which readers an adopter's tests would need (the scope guard says).

## Traps

## Read first

- DEC-438, CE-297, docs/evidence/close-gate-tier-design-2026-12-11.md

## Log

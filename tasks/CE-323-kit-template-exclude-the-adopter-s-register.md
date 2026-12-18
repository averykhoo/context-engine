---
type: Task
id: CE-323
title: "Kit template: exclude the adopter's register (docs/invariants.md) from the example code gate scope"
brief: prefer the template example over a lint guard; a guard turns adopters red (DEC-438)
pri: NOW
state: closed
deps: []
goals: [G-3]
source: session 2026-12-12a
created: 2026-12-12
moved: 2026-12-18a
updated: 2026-12-18a
status: deprecated
closed: 2026-12-18a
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

- 2026-12-12c (claude-code/opus-5.5): DEC-442 (owner): the fix must reach the other repos, some told to stop running the gate all the time; promoted to NEXT so it ships with CE-309 in the next kit release.
- 2026-12-18a (claude-code/sonnet-5.5): closed: done in c371745

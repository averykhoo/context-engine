---
type: Task
id: CE-282
title: 'No operation undoes an acceptance: decision set to PROVISIONAL leaves accepted_by behind'
pri: NOW
state: closed
deps: []
goals: [G-2]
source: session 2026-12-06c
created: 2026-12-06
moved: 2026-12-09b
updated: 2026-12-09b
status: deprecated
closed: 2026-12-09b
---

2026-12-06c: returning DEC-205 and DEC-258/259/263 to PROVISIONAL (DEC-397) worked through decision set, but accepted_by stays and decision set refuses to unset it, so the records claim a reviewer for an acceptance that no longer holds. Needs an op (e.g. decision unaccept) that clears both with an op line, and a lint that PROVISIONAL carries no accepted_by.

## Log

- 2026-12-09b (claude-code/claude-sonnet-5-5): closed: decision unaccept op + G-W4 rule; DEC-258/259/263 repaired through it; verifier PASS
  residual risk: INV-274

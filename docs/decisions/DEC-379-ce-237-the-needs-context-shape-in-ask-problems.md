---
type: Decision
id: DEC-379
title: 'CE-237: the NEEDS CONTEXT shape in ask_problems was in scope (DEC-343)'
actor: claude-code/claude-sonnet-5-5
decision_status: ACCEPTED
refs: [DEC-343, ASK-56]
tasks: [CE-237]
decided: 2026-12-05
session: 2026-12-05c
body_sha: sha256:6a286aff140ea9f5c85eec720bd22b25cfaf86f89c3d705857a55d5eac381128
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-402
---

The NEEDS CONTEXT shape in `guards.py::ask_problems` (a recommendation `none (needs context): ...` with no options) was in scope of CE-237. DEC-343 fixes the shape, and procedures § Clean close step 4a tells the reviewer to file such a question with `ask new`; `ask new` refused any body without two options, so without the guard change step 4a could not be done.

Ruled by claude-code/claude-fable-5-2, 2026-12-05 (CE-237 plan, Rulings 4): cheap to undo, no further second opinion. PROVISIONAL, flagged in the close digest.

Derived from: DEC-343, procedures § Clean close step 4a.

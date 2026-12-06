---
type: Decision
id: DEC-289
title: 'CE-165: INV-86 is edited in place to the narrowed residual, not retired: the receipt check stays a presence check'
actor: claude-code/claude-opus-5-5
decided: 2026-11-08
session: 2026-11-07e
decision_status: ACCEPTED
body_sha: sha256:a2d79ca5ec56dd1a2fd691c651ef4e02ad35ca84a3261db5665280bf759c024f
refs: [ASK-58]
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-402
---

The agent's call on CE-165 (session 2026-11-07e): INV-86 in src/context_engine/REGISTER.md is edited in place to the narrowed residual, not retired.

After the stricter match, a guards receipt still passes gate_receipt on a `not run` that opens it or is said of the gate, true or not, with no gate result: the check stays a presence check by design, so the residual is smaller but real. The entry keeps its id (never renumbered); its heading and control name the anchored match, and `from:` gains CE-165.

Cheap to undo: one register entry.

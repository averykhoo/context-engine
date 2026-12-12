---
type: Task
id: CE-309
title: session close checks a stated gate tier against the run ledger; orient shows the tier and closes since the last whole-green
brief: 'DEC-435: close needs what a commit needs and states its tier; push keeps the whole gate'
pri: NOW
state: closed
deps: [CE-297]
goals: [G-3]
source: session 2026-12-11b
created: 2026-12-11
moved: 2026-12-12c
updated: 2026-12-12c
status: deprecated
closed: 2026-12-12c
---

`session close` checks a stated gate tier against the run ledger; orient shows the tier and the closes since the last whole-green.

Carries out DEC-435 (owner, ASK-73: "1 that sounds good for 73, it'll probably need some implementation details but I'll leave that to fable too, or opus"). The design, settled by claude-fable-5-2 with no open calls, is `docs/evidence/close-gate-tier-design-2026-12-11.md`: receipt grammar (`whole`, `targeted`, `red`, `partial`, `not run`), the check in `working.py::session_close` against `gate.py` on the `code` scope's id, red/partial needing a Still owed line and a `whole gate` baton, `[working] whole_gate_every = 5`, the engine-written last whole-green id, orient's `- gate:` line, runbook edits, nine sabotage rows. Contract wording waits for the 0.7 epic (DEC-433).

Acceptance:
1. With `[gate] require` set, `session close` refuses a receipt that does not open with a tier.
2. It refuses a tier the run ledger does not bear out on the scope's current id, and names the true one.
3. It refuses `not run` when the session committed a file in the scope.
4. A `red` or `partial` close, or a `targeted` close reaching `whole_gate_every`, is refused without its Still owed line and its `whole gate` baton.
5. Every such close's receipt ends with the engine-written last whole-green id.
6. Orient shows the last close's tier, the count and that id.

Order (design § 6): after CE-297 (REGISTER.md is in `code`), before CE-298.
## Traps
- `config.py::GATE_RECEIPT` and the kit template stay byte-identical (AC-32); tiers parse in a new TIER_RE in `ledger.py`.
- gate.md is at 7964 of 8000 bytes: raise its cap with dated provenance, edit the kit copy too.
## Read first
- docs/evidence/close-gate-tier-design-2026-12-11.md
## Log

- 2026-12-11b (claude-code/opus-5.5): rerank: to NEXT, second of CE-297 > CE-309 > CE-298 (DEC-435); G-3
- 2026-12-11b (claude-code/sonnet-5.5): feedback 2026-12-11b (zanzibar, '2026-12-07: record commits and the gate's freshness keys fight over sequencing', recurred 2026-12-11): owner principle US-32, a repo's gate should not cover the engine's record commits. Case study for this task; residual is CE-313.
- 2026-12-12c (claude-code/opus-5.5): DEC-443 (owner) changes acceptance 4: never refuse a close for reaching whole_gate_every; from then on orient and every close nag (Still owed line and whole-gate baton written by the engine) until a whole green. The owner's alternative, N closes then a 24h buffer before forcing, is noted; nag-only is the owner's stated lean ('that might be a better idea'). red/partial still need their Still owed line.
- 2026-12-12c (claude-code/sonnet-5.5): escalated: planner->fable, 1 calls (nag baton: ruled (b) no baton for the count nag, PROVISIONAL; plan.md Rulings)
- 2026-12-12c (claude-code/sonnet-5.5): closed: built per DEC-435/DEC-443 in 1f63fb4; verifier PASS (.scratch/2026-12-12c/ce309/verify.md)
  residual risk: INV-280, INV-281

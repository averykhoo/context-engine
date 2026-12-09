---
type: Task
id: CE-286
title: "Enforce DEC-377's rule: an agent's call is never written as an amendment to an owner decision"
pri: NOW
state: closed
deps: []
goals: [G-2]
source: session 2026-12-06d
created: 2026-12-06
moved: 2026-12-09b
updated: 2026-12-09b
status: deprecated
closed: 2026-12-09b
---

DEC-403 (ASK-60) adopted DEC-377's proposal. record amend on a decision whose actor is the owner refuses a non-owner actor and points at record new decision with a ref; a lint flags existing ones. Sabotage both.

## Log

- 2026-12-09b (claude-code/claude-opus-5-5): escalated: planner->fable (DEC-419 batch): rulings in .scratch/ce-237-related/fable-rulings.md; plan .scratch/ce-237-related/plan.md
- 2026-12-09b (claude-code/claude-sonnet-5-5): escalated: builder sonnet->opus after 2 verifier FAILs (round 1: cutoff dated by forgeable header; round 2: typed corrected:/imported-note lead bypasses agent_amendments, pointer continuation text)
- 2026-12-09b (claude-code/claude-opus-5-5): closed: DEC-377 enforced: refusal, --see pointer, lint by op line; verifier PASS after 3 FAILs
  residual risk: INV-276

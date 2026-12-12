---
type: Task
id: CE-297
title: 'src/context_engine/REGISTER.md stales the code gate: every task close with an INV entry forces a full gate'
brief: 'Options (CE-267 lead): exclude it and add its readers, leave it, or move it out of src/'
pri: NOW
state: closed
deps: []
goals: [G-3]
source: session 2026-12-06l
created: 2026-12-07
moved: 2026-12-12a
updated: 2026-12-12a
status: deprecated
closed: 2026-12-12a
---

src/context_engine/REGISTER.md stales the code gate: every task close with an INV entry forces a full gate.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-11b (claude-code/opus-5.5): rerank: to NOW, first of CE-297 > CE-309 > CE-298: REGISTER.md is in the code scope, so CE-309's tier check needs it settled (design § 6); G-3
- 2026-12-11b (claude-code/sonnet-5.5): feedback 2026-12-11b (zanzibar, '2026-12-07: record commits and the gate's freshness keys fight over sequencing'): case study of record commits fighting a repo's gate freshness keys; owner words US-32. See CE-313.
- 2026-12-12a (claude-code/sonnet-5.5): escalated: planner->fable, 2 calls (rulings PROVISIONAL in .scratch/2026-12-12a/ce297/plan.md: drop count from orient; adopter fix is a follow-up task)
- 2026-12-12a (claude-code/opus-5.5): closed: REGISTER.md out of the code scope, 7 readers added; verifier PASS (1137896)
  residual risk: none

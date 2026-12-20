---
type: Task
id: CE-298
title: Clean close step 7 runs the readers without the agent remembering when no push follows (AC-223)
brief: 'US-25 2026-11-30a: the agent should not think about the readers run; DEC-413'
pri: NEXT
state: closed
deps: [CE-267, CE-309]
goals: [G-3]
source: session 2026-12-07a
created: 2026-12-07
moved: 2026-12-20b
updated: 2026-12-20b
status: deprecated
closed: 2026-12-20b
---

Clean close step 7 runs the readers without the agent remembering when no push follows (AC-223).

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-11a (claude-code/opus-5.5): rerank: to NOW: dep CE-267 closed, AC-223 open; US-25, the close runs the readers by tool (G-3); workable today while the 0.7 plan waits on the owner
- 2026-12-11b (claude-code/opus-5.5): rerank: to NEXT behind CE-297 and CE-309 (fable's order, docs/evidence/close-gate-tier-design-2026-12-11.md § 6: step 7 settles on CE-309's tier rule); G-3
- 2026-12-19c (claude-code/opus-5.5): Moved to LATER 2026-12-19c to make room for CE-330 in NEXT (CE-333 to NOW, DEC-455); it is blocked on CE-267 and CE-309 anyway.
- 2026-12-20b (claude-code/sonnet-5.5): closed: done in 07c546ab; verifier PASS on the Op.call path (3rd round), AC-223 tested; gate --tests green
  residual risk: INV-288
- 2026-12-20b (claude-code/opus-5.5): verifier4 (opus, 2026-12-20b) PASS on the final state: both verifier3 items fixed, sabotage A/B red, test_close_readers 11 passed; lint clean on a clean worktree of HEAD (3404ef9f alone was G-T2 red). Follow-ups filed: unguarded Store.batch join and Ctrl-C after a committed close. Report: .scratch/2026-12-20b/bugs-336-298-320/verifier4.md

---
type: Task
id: CE-273
title: A docs, task or story edit needs no full code or fuzz gate (US-27)
brief: Prose and record edits never need the full gate; story edits check tests exist; new tests do. Start from zanzibar
pri: NEXT
state: closed
deps: []
goals: [G-6, G-7]
source: session 2026-12-03a
created: 2026-12-03
moved: 2026-12-05c
updated: 2026-12-05c
status: deprecated
closed: 2026-12-05c
---

A docs, task or story edit needs no full code or fuzz gate (US-27).

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-05b (claude-code/claude-opus-5-5): Owner 2026-12-05b (US-27 amendment): a story change presumably changes its tests too, but narrowing a story or adding pending items must not trigger the full gate.
- 2026-12-05c (claude-code/claude-sonnet-5-5): escalated: planner->fable: ruled the plan's 4 open calls (template commented example, readers with budget stop, keep push rule, lint-only story edits); PROVISIONAL
- 2026-12-05c (claude-code/claude-sonnet-5-5): owner calls raised: ASK-45 zanzibar adoption (US-27), ASK-44 prose-only push; nothing in CE-273 waits on them
- 2026-12-05c (claude-code/claude-sonnet-5-5): built: guard G-V5 (guards.py::tests_in_scope, config.LINT_IDS): the required gate scope keeps every test (AC-232); this comment also names it for G-D12
- 2026-12-05c (claude-code/claude-opus-5-5): escalated: builder fix after 2 FAILs ran on opus
- 2026-12-05c (claude-code/claude-opus-5-5): escalated: builder fix after 2 FAILs ran on opus
- 2026-12-05c (claude-code/claude-opus-5-5): closed: Records and prose edits need lint and readers, never the test command (83e8915, fafb036); G-V5 keeps tests in the required scope; verified PASS (docs/evidence/ce-273-verify-r2-2026-12-05.md); zanzibar's split is its own task there (DEC-387)
  residual risk: none

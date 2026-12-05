---
type: Task
id: CE-273
title: A docs, task or story edit needs no full code or fuzz gate (US-27)
brief: Prose and record edits never need the full gate; story edits check tests exist; new tests do. Start from zanzibar
pri: NEXT
state: open
deps: []
goals: [G-6, G-7]
source: session 2026-12-03a
created: 2026-12-03
moved: 2026-12-03a
updated: 2026-12-05c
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

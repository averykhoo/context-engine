---
type: Task
id: CE-28
title: Cross-repo owner-question index generated at session start (FRAMEWORK §5.6)
brief: "Built 4af6217, off by default. Left: ASK-53, owner's yes to set question_index here; then close."
pri: NEXT
state: closed
deps: [CE-15]
source: session 2026-10-12b
created: 2026-10-12
moved: 2026-12-05c
updated: 2026-12-05c
goals: [G-6, G-1]
status: deprecated
closed: 2026-12-05c
---

Filed by CE-16 from the coverage map (docs/evidence/framework-coverage-2026-10-12.md): procedure §5.6 (the owner digest). The digest itself is built: session close refuses a summary outside 1 to 7 lines (working.py::Engine.session_close) and writes it into the ledger. Not built: the generated cross-repo index (e.g. ~/.claude/owner-questions.md with last_asked) and the one-line start-of-session reminder about other repos' overdue questions. Only useful once a second repo runs the framework, hence the dep on CE-15. The answer-in-place file is CE-19.

## Log

- 2026-11-06c (claude-code/claude-opus-5-5): Moved SOMEDAY->LATER (DEC-162): three repos run the framework and the owner's question queue is invisible across them; the CE-15 dep stays.
- 2026-11-20d (claude-code/claude-opus-5-5): rerank: the cross-repo question index is all that is unbuilt of §5.6 (milestone exit criterion 1, G-7)
- 2026-12-05c (claude-code/claude-sonnet-5-5): escalated: planner->fable: five open calls ruled (one line to owner bounded, publish at start and close, close with key off, shards plus index, no new op)
- 2026-12-05c (claude-code/claude-sonnet-5-5): built and committed 4af6217 (verify r2 PASS); key off by default; left: owner yes on ASK-53 to set question_index in this repo's context.toml
- 2026-12-05c (claude-code/claude-opus-5-5): closed: Cross-repo owner-question index built and verified (4af6217, docs/evidence/ce-28-verify-2026-12-05.md); off until a repo sets [working] question_index, which waits on ASK-53 (fable ruling in the plan: close with the key off, naming the ask)
  residual risk: none

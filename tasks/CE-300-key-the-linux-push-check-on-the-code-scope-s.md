---
type: Task
id: CE-300
title: Key the Linux push check on the code scope's content id, so a records-only push skips the Linux run (B1)
brief: Waits on ASK-64; B5 (inherit the CI verdict) only if the owner picks it
pri: NEXT
state: closed
deps: []
goals: [G-3, G-7]
source: session 2026-12-08b
created: 2026-12-08
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

Fable's B1 (docs/evidence/close-push-sequencing-fable-2026-12-07.md §2; rulings in docs/evidence/fable-rulings-ask63-2026-12-08.md, call 7: NEXT, but NEXT is full, so LATER until ASK-64 is answered). gate.py::push_covering matches on the commit hash alone and gate.py::_run_push_check writes no scope id, so every record commit puts the whole Linux gate back. Store the code scope id in the push row; a later HEAD with the same id is covered once lint and the record readers are green. Judge records-only from HEAD's code id against a passed row, never from what the session wrote. Sabotage it. Zanzibar's case study: graph-reachability-zanzibar-index docs/context-engine-feedback.md, 2026-12-07.

## Log

- 2026-12-10b (claude-code/claude-sonnet-5-5): escalated: planner->fable: content cover applies in every gate shape (call 1 ruled (a), PROVISIONAL; (b) sha-only without readers is the alternative)
- 2026-12-10b (claude-code/claude-sonnet-5-5): closed: done in 97a13ea (B1; B5 only if the owner picks it under ASK-64)

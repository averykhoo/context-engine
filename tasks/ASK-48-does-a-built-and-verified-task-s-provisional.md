---
type: Question
id: ASK-48
title: Does a built and verified task's PROVISIONAL decision become BUILT or ACCEPTED in the CE-237 backlog pass?
pri: LATER
state: closed
deps: []
source: session 2026-12-05c
created: 2026-12-05
moved: 2026-12-05c
updated: 2026-12-06a
last_asked: 2026-12-06a
status: deprecated
closed: 2026-12-06a
answered: {on: 2026-12-06, session: 2026-12-06a, decision: DEC-388}
---

**Context:** CE-237 step 3 reviews the 193 PROVISIONAL decisions (census 2026-12-05). Many belong to closed, verified tasks. DEC-342 says reviewed calls are accepted with `accepted_by`; BUILT is today for a decision a task was filed to carry out. `decision set decision_status=BUILT` bypasses every accept guard (covered-by, open-ASK, G-W4) and writes no `accepted_by`. The status the pass writes decides how step 3 runs.

**Options:**

- A. ACCEPTED with `accepted_by` and `covered_by` or `gap` for every reviewed decision: the status means "reviewed", the guards apply, and the engine stays unchanged.
- B. BUILT for decisions of closed, verified tasks: it claims a fact rather than agreement, but needs an engine path (for example `decision accept --built`) and a G-W4 clause first.
- C. ACCEPTED now, and BUILT as a later separate sweep.

**Recommendation:** A, since it needs no engine change, keeps every guard on the path, and leaves BUILT for decisions a task was filed to carry out; B costs a new flag and a guard clause before the pass can start.

## Log

- 2026-12-06a (claude-code/claude-opus-5-5): answered by the owner: DEC-388

---
type: Task
id: CE-343
title: Milestone commits take only their own call's op lines; session close, pause, --sweep stay whole-lane
brief: DEC-460 accepts fable's narrowing; keep G-W7 (a file carries all its lines)
pri: LATER
state: closed
deps: []
goals: [G-2]
source: session 2026-12-20b
created: 2026-12-20
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

Milestone commits (record new/amend, task close, ask answer, baton and the like) take only the op lines their own call wrote, plus any uncommitted line naming the same files; session close, pause and --sweep stay whole-lane.

Owner accepted fable's recommendation (DEC-460, "Okay to whatever fable said"); analysis: `.scratch/2026-12-20b/fable-lane-narrowing.md` (move it to docs/evidence/ when this task starts).

## Traps

- Do not reuse `given` for the batch's paths: `commit.py::_banner_grafts` turns the banner graft off when the handoff is in `given` (CE-175); add a separate seed parameter.
- `Store` keeps only the last write's session (`_wrote`, `_lead`): collect the batch's own lines in `store.py::Store._log`.
- A task close does not seed docs/criteria.md (fable's lean, accepted).
- Rewrites the milestone tests and FRAMEWORK §5.5 rule 4; fable names four regression tests in the analysis.

## Read first

- src/context_engine/commit.py::select, store.py::Store._commit, guards.py::op_records (G-W7)

## Log

- 2026-12-24b (claude-code/opus-5.6): The scratch notes this item cites are now tracked: docs/evidence/scratch-fable-lane-narrowing-2026-12-20.md
- 2026-12-24b (claude-code/sonnet-5.6): closed: a task close takes its own records, not the whole session's (6d9d1e4c, DEC-460, DEC-502)
  residual risk: none

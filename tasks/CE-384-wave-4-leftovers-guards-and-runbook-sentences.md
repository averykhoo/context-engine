---
type: Task
id: CE-384
title: 'Wave 4 leftovers: guards and runbook sentences no test has seen fail'
brief: Each needs a test seen red
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-25a
created: 2026-12-25
moved: 2026-12-25b
updated: 2026-12-25b
status: deprecated
closed: 2026-12-25b
---

Breaking these turned no test red.

- `commit.py::_undone`: the rule for a file the undone commit removed, and that a merge is never the culprit.
- `store.py::Store.created_ids`: `"import"` in the cheap line filter.
- `working.py::Engine._may_join`: the item's own file and the register in the `check_commit` call.
- `store.py::Store.new_and_set`: the `_validate` of the changed record.
- The rollback runbook: the baton before the first undo and that a retry never sorts again, the commit as the unit, and the released-commit sentence.

## Traps

- Check each against the code first: later commits may have closed it.

## Read first

- DEC-504, DEC-505

## Log

- 2026-12-25b (claude-code/opus-5.6): closed: each listed rule has a test seen red
  residual risk: none

---
type: Task
id: CE-374
title: "Second wave leftovers: the todo sweep's upgrade step and the small gaps"
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-24b
created: 2026-12-24
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

What the second wave's verifiers left unfixed. The upgrade step comes first, since adopters need it.

- CE-341 has no upgrade step: under its final sha on main, add "Upgrade (at <sha>): optional: do the kit README § 3 sweep once, then set [guards] todos" to its release note, and that sha with its date to kit README § 4's optional steps.
- lint-g-w.md's by-hand grep for G-W15 covers only `#`, `//`, `/*` and `<!--`; the guard reads more leaders.
- `tests/test_version.py::freeze_problem` says the contract changed when its notes heading is merely missing or malformed.
- No test covers `task find` scoring the brief, or record ids being left out of the score.
- `tools/sabotage_ce339.py`'s `claude-run-push` mutation no longer matches CLAUDE.md's text.

## Traps

- Check each against the code first: later commits may have closed it.

## Read first

- DEC-492, DEC-493, DEC-494

## Log

- 2026-12-24b (claude-code/sonnet-5.6): closed: the sweep's upgrade step, the by-hand grep, freeze_problem and the two task find tests are done (d327a985)
  residual risk: none

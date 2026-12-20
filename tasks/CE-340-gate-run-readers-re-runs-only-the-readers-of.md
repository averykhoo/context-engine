---
type: Task
id: CE-340
title: gate run --readers re-runs only the readers of the files that changed
brief: 'DEC-458: ~990 readers re-run on every doc edit; the 2026-10-14 census maps tests to the files they read'
pri: LATER
state: open
deps: []
goals: [G-1]
source: session 2026-12-20b
created: 2026-12-20
moved: 2026-12-20b
updated: 2026-12-20b
---

gate run --readers re-runs only the readers of the files that changed.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-20b (claude-code/opus-5.5): Measured 2026-12-20b (CE-338): gate run --tests tests/test_commit.py ran 1098 tests in 2174s under load, because --tests also runs the readers; a one-file fix cost 36 min. Affected-only readers would cut this most.

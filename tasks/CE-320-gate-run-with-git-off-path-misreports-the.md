---
type: Task
id: CE-320
title: gate run with git off PATH misreports the ledger as untracked or ignored
brief: Pass the git-not-found refusal through gate.py::_ignored
pri: LATER
state: open
deps: []
goals: [G-6]
source: session 2026-12-11b
created: 2026-12-11
moved: 2026-12-11b
updated: 2026-12-11b
---

gate run with git off PATH misreports the ledger as untracked or ignored

`gate run` with git missing from PATH says the ledger is "tracked or not gitignored", which is not the cause.
Source: python-peass feedback, bullet 8.
Verified: the cause is `gate.py::_ignored` swallowing the "could not run" Refusal that `gate.py::_git` raises, so `gate.py::_ledger_path` reports the wrong reason (the feedback's FileNotFoundError cite is imprecise).
Fix: let the git-not-found refusal through.

## Traps

## Read first

- python-peass docs/context-engine-feedback.md, 2026-12-07 adoption review, bullet 8

## Log

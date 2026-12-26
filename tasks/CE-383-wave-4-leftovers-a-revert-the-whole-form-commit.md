---
type: Task
id: CE-383
title: 'Wave 4 leftovers: a revert the whole-form commit ends silently, and orient failing on a control byte'
brief: The release note claims a refusal or a warning the --only form does not give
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

A cherry-pick or revert and the undone-commit scan have two gaps.

- `commit.py::_commit`, the form using `git commit --only`: a conflicted `git revert` begun between the first look in `commit()` and git's start is ended with no word. Same at the base, so no regression; the release note line on CE-372 claims too much until the same `_in_progress` look is added or the text is narrowed.
- `commit.py::_undone` splits the log on byte 0x01, so a commit subject holding that byte raises IndexError and orient fails.

## Traps

- Check each against the code first: later commits may have closed it.

## Read first

- DEC-504

## Log

- 2026-12-25b (claude-code/opus-5.6): closed: every engine commit now refuses or names a revert begun during it, and a commit subject can hold any byte
  residual risk: none

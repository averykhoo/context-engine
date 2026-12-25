---
type: Task
id: CE-376
title: 'Third wave leftovers: the test-python refusal and two close gaps'
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-24b
created: 2026-12-24
moved: 2026-12-25a
updated: 2026-12-25a
status: deprecated
closed: 2026-12-25a
---

Small gaps left from the third wave.

- CE-316: `gate run` refuses when only a `[gate.push]` check uses `{test-python}` and the clone has no file, though that run (also `--part`, `--readers`) would not use the word. A named interpreter that does not exist, and whether the file is gitignored, are not checked.
- CE-358: a close refused at the banner still costs a second try; the close's race between two sessions has no test.

## Traps

- Check each against the code first: later commits may have closed it.
- The stricter refusal of CE-316 was the plan's deliberate choice.

## Read first

- DEC-499, DEC-501

## Log

- 2026-12-24b (claude-code/sonnet-5.6): From CE-370 at its close, not read by the scratch refusal: a path followed by a dash or wrapped in underscores; pause open's in-flight and resume step, session pause rows and deferred, task set title and brief, and the task reopen message. A dotted scratch directory is refused though it names no file.
- 2026-12-25a (claude-code/sonnet-5.6): Built in 44ad639c (DEC-505; AC-306 and AC-307 amended). Per point: the word a push check alone uses no longer refuses a local run; a missing interpreter is refused; the gitignore check is left out, since init ignores the whole directory; the banner's refusals joined the list; the close race has a test; scratch paths with a dash or underscores are read and a dotted directory is no longer refused; task set title and brief and task reopen are read; pause texts stay unread.
- 2026-12-25a (claude-code/opus-5.6): closed: each leftover checked against the code and fixed or left with its reason (44ad639c)

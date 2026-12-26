---
type: Task
id: CE-385
title: 'Wave 4 leftovers: refusal wording, owner words that are only question ids, and two fan-out trims'
brief: Small; none loses work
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

Small wording and edge cases.

- `ask answer` refuses owner words that are only question ids, with `--file` too, so an answer of just an id cannot be recorded verbatim; the CLI could exempt `--file`.
- A batch given one title says "1 titles for 2 questions".
- A joined close whose commit fails gives two remedies in a row; the exact `context-engine commit` command is the right one.
- `record new --set` and the scratch refusal: a file whose extension starts with a digit is no longer read; a docstring line in `guards.py::scratch_cites` is unwrapped.
- fan-out.md lost two lines not named in CE-220's trim list: the coordinator may start the gate run itself, and a stale base is rebased before any edit. Restore them or leave them out on purpose.

## Traps

- Check each against the code first: later commits may have closed it.

## Read first

- DEC-505

## Log

- 2026-12-25b (claude-code/opus-5.6): closed: wording and edge cases fixed, ids-only answers pass with --file, both fan-out lines restored
  residual risk: none

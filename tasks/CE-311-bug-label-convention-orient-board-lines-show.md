---
type: Task
id: CE-311
title: 'Bug label convention: orient board lines show labels; task new --label'
brief: 'Bug label per US-30: task new --label, orient shows labels'
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-11b
created: 2026-12-11
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

Bug label convention: orient board lines show labels; task new --label

The owner wants a bug label on the board (US-30, owner words, taken in verbatim).
Source: audio-workspace feedback, entry 18 "A bug label on the board".
Verified: `working.py::HAZARD_LABEL` exists and `task list --label` exists; `task new --help` has no --label, and orient shows no label on a board line.
Residual: adopt a bug label convention, let `task new` set labels, and show labels in orient board lines.

## Traps

## Read first

- audio-workspace docs/context-engine-feedback.md, entry 18 (owner words, US-30)

## Log

- 2026-12-24b (claude-code/sonnet-5.6): closed: task new --label, board lines show labels, and FRAMEWORK says what bug means (7192e147)
  residual risk: none

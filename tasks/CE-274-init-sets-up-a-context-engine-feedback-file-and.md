---
type: Task
id: CE-274
title: init sets up a context-engine feedback file and its CLAUDE.md rule in every adopting repo (US-28)
brief: Kit ships the feedback file and rule; init writes them; adhoc, zanzibar, intervals set up by hand first
pri: LATER
state: open
deps: []
goals: [G-6, G-4]
source: session 2026-12-03b
created: 2026-12-03
moved: 2026-12-03b
updated: 2026-12-11b
---

init sets up a context-engine feedback file and its CLAUDE.md rule in every adopting repo (US-28).

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-03b (claude-code/claude-opus-5-5): Done by hand 2026-12-03b: zanzibar fb4d2e6, intervals 6b878cb (local); adhoc's files went out in its own session's d7c782c (pushed). Opus verifier PASS all three. Left: kit + init (AC-233, AC-234).
- 2026-12-11b (claude-code/sonnet-5.5): feedback 2026-12-11b (python-peass, bullet 11): the kit does not ship the feedback file; a further adopter hit it.

---
type: Task
id: CE-316
title: '[gate] command placeholder for a per-clone test python'
brief: Placeholder resolved per clone, never committed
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

[gate] command placeholder for a per-clone test python

A repo whose test interpreter differs per clone cannot name it in `[gate] command`.
Source: python-peass feedback, '2026-12-07: what the adoption review and its fix ran into', bullet 1.
Verified: `gate.py::PYTHON` is `"{python}"` only, the engine's own interpreter; there is no placeholder for the target repo's per-clone test python.
Fix sketch: a placeholder resolved from a per-clone setting (not committed).

## Traps

## Read first

- python-peass docs/context-engine-feedback.md, 2026-12-07 adoption review, bullet 1

## Log

- 2026-12-24b (claude-code/sonnet-5.6): closed: a gate command may name each clone's test interpreter as {test-python} (587eb324, DEC-499)
  residual risk: none

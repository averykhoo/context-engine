---
type: Task
id: CE-317
title: session start warns on an actor with no model id
brief: 'Warn, do not refuse: CE-305/ASK-37 may narrow actor to a role'
pri: NOW
state: closed
deps: []
goals: [G-6]
source: session 2026-12-11b
created: 2026-12-11
moved: 2026-12-18a
updated: 2026-12-18a
status: deprecated
closed: 2026-12-18a
---

session start warns on an actor with no model id

A session can start with an actor like `claude-code/agent` that names no model id, and commits then carry the co-author `Claude <noreply@anthropic.com>`.
Source: python-peass feedback, bullet 2.
Verified at HEAD (probe 2026-12-11b): `working.py::Engine.session_start` checks shape only; the actor pattern matches `claude-code/agent`, and the commit co-author falls back to the bare name.
Fix: warn, not refuse (CE-305/ASK-37 option B may narrow the actor to a role).

## Traps

## Read first

- python-peass docs/context-engine-feedback.md, 2026-12-07 adoption review, bullet 2

## Log

- 2026-12-12c (claude-code/opus-5.5): python-peass feedback 2026-12-12: the actor-mismatch warning on session start flips between claude-code/opus-5.5 and claude-code/claude-opus-5-5, since one op line becomes the signature; prefer the signature with more op lines, or name both.
- 2026-12-18a (claude-code/sonnet-5.5): closed: done in a6c4f38
  residual risk: none

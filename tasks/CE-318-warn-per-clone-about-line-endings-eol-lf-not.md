---
type: Task
id: CE-318
title: Warn per clone about line endings (eol=lf), not only at init
brief: Warn only; init must not write eol=lf (DEC-94, DEC-270)
pri: LATER
state: open
deps: []
goals: [G-6]
source: session 2026-12-11b
created: 2026-12-11
moved: 2026-12-11b
updated: 2026-12-11b
---

Warn per clone about line endings (eol=lf), not only at init

Line endings differ per clone; the warning about them appears only when init runs.
Source: python-peass feedback, bullet 5.
Verified: `bootstrap.py::eol_warnings` is called only from init; no lint, orient or gate check repeats it. Writing eol=lf in init is decided against (DEC-94, DEC-270).
Residual: warn per clone (orient or lint), without writing the attribute.

## Traps

## Read first

- python-peass docs/context-engine-feedback.md, 2026-12-07 adoption review, bullet 5

## Log

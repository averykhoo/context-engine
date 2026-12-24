---
type: Task
id: CE-366
title: session close warns about unpushed commits
pri: LATER
state: open
deps: []
goals: [G-6]
source: session 2026-12-24b
created: 2026-12-24
moved: 2026-12-24b
updated: 2026-12-24b
---

`session close` warns about unpushed commits.

Named in CE-274's Log as also wanted: a close that leaves commits on no remote says so, so work on a cloud machine is not lost unnoticed. Engine code (`working.py`), no part of the feedback lane.

## Traps

- A warning, not a refusal: pushing `main` is the owner's call.

## Read first

- CE-274 § Log

## Log

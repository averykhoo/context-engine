---
type: Question
id: ASK-78
title: May the two idle trials CE-226 and CE-227 be dropped?
brief: They were approved in DEC-327, so only the owner can drop them
pri: LATER
state: open
deps: []
source: session 2026-12-27a
created: 2026-12-27
moved: 2026-12-27a
updated: 2026-12-27a
last_asked: 2026-12-27a
---

## Context

Two small trials the owner approved in DEC-327 have not moved. CE-226 would test whether a cheap reader, given only a plan, predicts what the verifier later finds: 3 of its 5 plans were usable, the results were mixed, its cost was never recorded, and nothing has been added since 2026-11-11. CE-227 would add a second verifier that sees only the task and the diff, on 10 high-risk tasks: it was never started. Both serve G-1 only weakly.

## Options

- Drop both: they are closed with this reason, and can be reopened.
- Keep both at SOMEDAY: they are read again at every re-rank.
- Drop CE-226 only: the second verifier stays possible.

## Recommendation

Drop both. Neither has produced a result in over a month, and the cold-read verifier listed in CE-327 covers most of what CE-227 would test, for small tasks.

---
type: Question
id: ASK-77
title: Accept four calls the agent made in the 0.7 work?
brief: DEC-463, DEC-471, DEC-475 and CE-340's; an arbiter would accept them
pri: NEXT
state: closed
deps: []
source: session 2026-12-22d
created: 2026-12-24
moved: 2026-12-22d
updated: 2026-12-24b
last_asked: 2026-12-24b
status: deprecated
closed: 2026-12-24b
answered: {on: 2026-12-24, session: 2026-12-24b, decision: DEC-478}
---

## Context

Four calls an agent made while building the 0.7 work. Each is built and on `main`, and each was told to the owner in chat before their go-ahead (DEC-467, DEC-473, DEC-477), but none was put as a question of its own. An independent arbiter would accept the first three and flag them; read strictly, FRAMEWORK §6.5's list sends them to the owner, since two change the contract or §6.5 and one adds a part to orient. So they stay PROVISIONAL.

1. DEC-463: a story counts as the owner's intent only through the owner's words it cites, and an invented story never does.
2. DEC-471: "branches need no permission" covers every branch but `main`; `main`, tags, releases and pull requests still need the owner.
3. DEC-475: `init` writes all six agent types, not only the watcher the owner named; orient warns when the plugin is enabled but not installed.
4. CE-340: the two slowest record-reading tests were made fast instead of building "run only the affected readers" (DEC-458). Measured: the selector would have saved about 5% of their time.

## Options

- (a) Accept all four.
- (b) Accept some; say which to change.

## Recommendation

(a): each is cheap to undo, and the fourth got most of the speed-up with less machinery.

## Log

- 2026-12-24b (claude-code/opus-5.6): answered by the owner: DEC-478

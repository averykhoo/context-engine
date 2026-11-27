---
type: Question
id: ASK-40
title: Move CE-202 to SOMEDAY?
brief: 'Rerank 2026-11-20d: intervals is cut over and green; nothing depends on the D17 alias'
pri: LATER
state: closed
deps: []
source: session 2026-11-20d
created: 2026-11-20
moved: 2026-11-20d
updated: 2026-11-27f
last_asked: 2026-11-27f
blocks: [CE-202]
status: deprecated
closed: 2026-11-27f
answered: {on: 2026-11-27, session: 2026-11-27f, decision: DEC-366}
---

## Context

Rerank 2026-11-20d (proposal and verification in `.scratch/rerank-2026-11-20d/`). CE-202 would make `decision import` alias a log's bare unhyphenated ids (D17) when the prefix is kept. intervals, the repo that needed it, is already cut over, with its gate and CI green. Nothing depends on CE-202, its design is not pinned, and it does not move the milestone (Framework fully built). Moving an item to SOMEDAY is a demotion out of the ranked work, so it is raised to the owner.

## Options

- **Move CE-202 to SOMEDAY**, to be picked up if another adopter's import hits bare ids.
- **Keep it at LATER.**
- **Retire it** as no longer needed.

## Recommendation

Move it to SOMEDAY: no adopter is blocked, but a future import of an older log could still need the alias.

## Log

- 2026-11-27f (claude-code/claude-opus-5-5): answered by the owner: DEC-366

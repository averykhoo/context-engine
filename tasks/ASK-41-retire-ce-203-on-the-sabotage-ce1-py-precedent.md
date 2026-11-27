---
type: Question
id: ASK-41
title: Retire CE-203 on the sabotage_ce1.py precedent?
brief: 'Rerank 2026-11-20d: its red results stand as evidence; G-T5 replaces the hand tables'
pri: LATER
state: closed
deps: []
source: session 2026-11-20d
created: 2026-11-20
moved: 2026-11-20d
updated: 2026-11-27f
last_asked: 2026-11-27f
blocks: [CE-203]
status: deprecated
closed: 2026-11-27f
answered: {on: 2026-11-27, session: 2026-11-27f, decision: DEC-367}
---

## Context

Rerank 2026-11-20d (proposal and verification in `.scratch/rerank-2026-11-20d/`). CE-203 would re-point `tools/sabotage_ce55.py`'s stale rows. HANDOFF.md already has a precedent: `tools/sabotage_ce1.py` was left un-runnable, its red results kept as evidence of what was sabotaged when. G-T5 (CE-34, mutation per criterion) is meant to replace the hand-kept sabotage tables altogether. The verifier confirmed the precedent. Retiring an item is the owner's call.

## Options

- **Retire CE-203** on the `sabotage_ce1.py` precedent: the CE-55 table's red results stand as evidence.
- **Keep it at LATER** and re-point the rows.
- **Move it to SOMEDAY** behind CE-34.

## Recommendation

Retire it: re-pointing keeps a hand table alive that G-T5 is meant to replace, and the evidence it holds is already recorded.

## Log

- 2026-11-27f (claude-code/claude-opus-5-5): answered by the owner: DEC-367

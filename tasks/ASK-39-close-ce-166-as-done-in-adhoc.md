---
type: Question
id: ASK-39
title: Close CE-166 as done in adhoc?
brief: 'Rerank 2026-11-20d: adhoc context.toml already sets gate_receipt (AD-113 follow-up)'
pri: LATER
state: closed
deps: []
source: session 2026-11-20d
created: 2026-11-20
moved: 2026-11-20d
updated: 2026-11-27f
last_asked: 2026-11-27f
blocks: [CE-166]
status: deprecated
closed: 2026-11-27f
answered: {on: 2026-11-27, session: 2026-11-27f, decision: DEC-365}
---

## Context

Rerank 2026-11-20d (proposal and verification in `.scratch/rerank-2026-11-20d/`). CE-166 asks adhoc to add `gate_receipt` to its `[working]` config. adhoc's `context.toml` line 116 already sets it, with the provenance comment "MEASURED 2026-11-19 (AD-113 follow-up)". The verifier confirmed this first-hand. Closing is the owner's call (procedures § Rerank step 4).

## Options

- **Close CE-166** as done in adhoc (AD-113 follow-up, 2026-11-19).
- **Keep it open**, if something about adhoc's receipt is still owed.

## Recommendation

Close CE-166: the work it names is done and was measured, and no other item depends on it.

## Log

- 2026-11-27f (claude-code/claude-opus-5-5): answered by the owner: DEC-365

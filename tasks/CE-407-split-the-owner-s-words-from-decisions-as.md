---
type: Task
id: CE-407
title: Split the owner's words from decisions, as stories already are
brief: a decision would cite SAID-n and stay editable; the words stay locked (SAID-55)
pri: LATER
state: open
deps: []
goals: [G-5]
source: session 2026-12-31a
created: 2026-12-31
moved: 2026-12-31a
updated: 2026-12-31a
---

Split the owner's words from decisions, as stories already are.

The owner expected this model: what they said is immutable and lives in a words record, and a decision, which an agent can
make or update, links to it. Stories work that way since 0.7; an owner's decision still holds the words in its own body, so
the whole record is locked. Plan it first: what a decision citing words records may change, how it is accepted, how
`ask answer` writes both, and whether existing decisions migrate or only new ones take the form.

## Traps

- If this lands first, the clarification task may need no operation of its own.
- Existing decision bodies are stamped: a migration keeps every owner word and every hash checkable.

## Read first

- `src/context_engine/decisions.py`

## Log

---
type: Question
id: ASK-45
title: May a session change zanzibar's gate to the engine's scoped parts so a task or HANDOFF edit stops staling its tiles (US-27)?
brief: "Rec: parts split in a task there; outside this repo, so the owner's"
pri: LATER
state: closed
deps: []
source: session 2026-12-05c
created: 2026-12-05
moved: 2026-12-05c
updated: 2026-12-05c
last_asked: 2026-12-05c
status: deprecated
closed: 2026-12-05c
answered: {on: 2026-12-05, session: 2026-12-05c, decision: DEC-387}
---

## Context

US-27 asks that a docs, task or story edit need no full code or fuzz gate. CE-273 builds it in this repo and the kit (rule text, template, a guard). Applying it in graph-reachability-zanzibar is outside this repo: its engine `[gate]` is off, and its own scripts/gate_status.py keys the hour-long pytest tiles on a scope that includes `tasks/` and HANDOFF.md, because tests there read both live, so every task edit stales all four tiles.

## Options

- **Parts split:** turn on the engine's `[gate]` there with `[gate.parts]`: `lean` keyed on all, the tiles keyed on a code scope without `tasks/**`, `HANDOFF.md`, `docs/ledger/**`, the live-board readers (tests/test_handoff_lint_*.py, tests/test_ce167_engine_tree.py, ...) in their own part keyed on all, fuzz a part keyed on `src/**`; then retire gate_status.py or have it read the engine's ledger.
- **Rule only:** adopt the new contract text there (a records commit needs lint only) and leave gate_status.py as it is.
- **Leave it:** zanzibar keeps its gate as is.

## Recommendation

Parts split, in its own task there: it is the only option that stops a task edit staling the tiles, and the engine already has the parts. It changes another repo's gate, so it is the owner's to allow.

## Log

- 2026-12-05c (claude-code/claude-opus-5-5): answered by the owner: DEC-387

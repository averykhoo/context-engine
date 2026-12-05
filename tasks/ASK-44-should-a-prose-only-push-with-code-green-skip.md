---
type: Question
id: ASK-44
title: Should a prose-only push, with code green, skip the whole local gate (CI as the environment check)?
brief: "Rec: keep the push rule; loosening it is the owner's call"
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
answered: {on: 2026-12-05, session: 2026-12-05c, decision: DEC-386}
---

## Context

FRAMEWORK §6.8 and the gate.py docstring say every push runs the whole gate, because a green id covers the sources, not the environment. US-27 speaks of commits only. CE-273 keeps the push rule unchanged (fable ruling, loosening a push rule is the owner's call). A prose-only push of a repo whose code is already green still costs the whole local gate.

## Options

- **Keep:** every push runs the whole gate (today).
- **Loosen:** a push whose code scope is covered by a green run and whose readers are green needs no local re-run; CI is the environment check.

## Recommendation

Keep for now: CI re-runs everything on push anyway, and the cost falls only on a typo fix where code is already green; loosening changes §6.8 and the gate runbook's last row.

## Log

- 2026-12-05c (claude-code/claude-opus-5-5): answered by the owner: DEC-386

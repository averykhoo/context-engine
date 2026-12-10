---
type: Task
id: CE-293
title: 'session pause without a pause record strands the session: close and --follows refuse it'
brief: One command must not leave a session that can be neither closed nor followed
pri: LATER
state: closed
deps: []
goals: [G-2]
source: session 2026-12-06k
created: 2026-12-06
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

session pause without a pause record strands the session: close and --follows refuse it (audio-workspace 16)

Engine.session_pause (working.py) writes only the ledger entry; the pause record is the separate pause_open op. Procedures lists both, but one command alone leaves a session that can be neither closed nor followed.

## Traps
- Either session pause opens the pause record itself (or refuses without one), or close/--follows accept a paused session with no record; pick one and keep manual-mode in step.

## Read first
- docs/evidence/engine-feedback-2026-12-06.md § aw16; docs/runbooks/procedures.md § Pause

## Log

- 2026-12-10b (claude-code/sonnet-5.5): escalated: planner->fable: already-stranded sessions left as they are in code; one runbook sentence names the workaround
- 2026-12-10b (claude-code/sonnet-5.5): closed: built and verified; code in b36114b
  residual risk: none

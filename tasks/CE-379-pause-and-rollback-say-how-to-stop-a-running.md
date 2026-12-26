---
type: Task
id: CE-379
title: Pause and rollback say how to stop a running fan-out
brief: Stop only agents and programs this session started
pri: LATER
state: closed
deps: []
goals: [G-7]
source: session 2026-12-25a
created: 2026-12-25
moved: 2026-12-25b
updated: 2026-12-25b
status: deprecated
closed: 2026-12-25b
---

The pause and rollback procedures do not say what to do with agents and workflows still running. The survey of Spotify's portal-ai-plugins found a usable order: launch nothing new, stop polling, stop what is running, confirm each has stopped, and report any that would not.

Done when: both procedures carry the step, with its by-hand form.

## Traps

- `docs/runbooks/fan-out.md` is at its size cap.

## Read first

- `docs/runbooks/procedures.md`; `docs/runbooks/fan-out.md`

## Log

- 2026-12-25b (claude-code/opus-5.6): closed: a pause and a rollback first stop the agents, workflows and programs the session started
  residual risk: none

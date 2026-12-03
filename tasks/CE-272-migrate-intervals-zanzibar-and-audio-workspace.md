---
type: Task
id: CE-272
title: 'Migrate intervals, zanzibar and audio-workspace to OKF v0.3 (adhoc later: busy)'
brief: Re-pin to the pushed CE-269 engine; superseded_by via record migrate; index.md per bundle; local commits only, no push
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-02b
created: 2026-12-02
moved: 2026-12-03a
updated: 2026-12-03a
status: deprecated
closed: 2026-12-03a
---

Migrate intervals, zanzibar and audio-workspace to OKF v0.3 (adhoc later: busy).

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-02b (claude-code/claude-opus-5-5): zanzibar (7798d0f, 3 migrated) and audio-workspace (7ab8aaf6, 3 migrated) at 8e253bb, verifier PASS (.scratch/ce-272/verifier.md), not pushed; intervals stopped before any change: a live MCP server (PID 16688) runs from its env, kit README 4.1 says stop it first; adhoc's session 2026-12-02b still open
- 2026-12-03a (claude-code/claude-opus-5-5): 2026-12-03a: intervals (c8116d3, 0 to migrate, verifier PASS) and adhoc (ebea72e d369aa7, DEC-7/168/170/182 migrated, gate 2820 passed, verifier PASS) at 8e253bb; all four repos done, local commits only
- 2026-12-03a (claude-code/claude-opus-5-5): closed: done in the four repos' local commits (intervals c8116d3, adhoc d369aa7, zanzibar 7798d0f, audio-workspace 7ab8aaf6); verifier PASS each
  residual risk: none

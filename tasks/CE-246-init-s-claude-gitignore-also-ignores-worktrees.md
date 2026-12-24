---
type: Task
id: CE-246
title: init's .claude/.gitignore also ignores worktrees/
pri: LATER
state: closed
deps: []
goals: [G-4]
source: session 2026-11-17b
created: 2026-11-17
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

init's .claude/.gitignore also ignores worktrees/.

adhoc-microphone-array (AD-112 item 24): `init` writes `.claude/.gitignore` with `settings.local.json` only (bootstrap.py::_ensure_ignore), so Claude Code's `.claude/worktrees/` shows as untracked in every adopter until added by hand. This repo's own `.claude/.gitignore` has the line. docs/evidence/engine-feedback-2026-11-17.md, F24.

## Traps

- Append the line to an existing file without duplicating it, as the current entry is handled; existing adopters get it through CE-240's checklist or by hand (adhoc's CE-241 step).

## Read first

- docs/evidence/engine-feedback-2026-11-17.md: F24
- bootstrap.py::_ensure_ignore

## Log

- 2026-12-22d (claude-code/opus-5.6): Planned, not started (DEC-472 stops new tasks before the move to another machine). Plan: docs/evidence/next-batch-kit-small-plan-2026-12-23.md
- 2026-12-24b (claude-code/sonnet-5.6): closed: every init run makes git ignore .claude/worktrees/ (54592f4e, c6920353)
  residual risk: none

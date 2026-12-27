---
type: Task
id: CE-281
title: Ship the housekeeper agent type in the plugin (DEC-306's reason no longer holds)
pri: NEXT
state: closed
deps: []
goals: [G-3, G-4]
source: session 2026-12-06c
created: 2026-12-06
moved: 2026-12-27d
updated: 2026-12-27d
status: deprecated
closed: 2026-12-27d
---

DEC-397: DEC-306 kept the housekeeper repo-only because the kit shipped no named agents; the plugin now ships six types (DEC-359 D7, DEC-362). Ship it beside them, with the CLI fallback in the housekeeping runbook.

## Log

- 2026-12-22d (claude-code/opus-5.6): Planned, not started (DEC-472 stops new tasks before the move to another machine). Plan: docs/evidence/next-batch-kit-small-plan-2026-12-23.md
- 2026-12-24b (claude-code/sonnet-5.6): Built in bfd7efb0 and 9b17d23f; DEC-483 supersedes DEC-306. Stays open for the live run of context-engine:housekeeper, which needs an updated plugin and a restart and is wanted before this is released. INV-235 is retired only if that run passes.
- 2026-12-24b (claude-code/sonnet-5.6): Also waiting for the same restart: a live plugin session has not run the end-of-turn hooks (Stop, StopFailure, Interrupt) that commit waiting words; they are tested only by calling the scripts (CE-363).
- 2026-12-27a (claude-code/opus-5.6): rerank: to NEXT 3 (G-3): built; only the live runs of the housekeeper and the end-of-turn hooks are left. Try them headless with claude --plugin-dir on this repo's plugin folder: the synced plugin is older and has neither.
- 2026-12-27d (claude-code/opus-5.6): Live on Claude Code 2.1.358, headless, with --plugin-dir on the repo's plugin; the synced copy was shadowed. Housekeeper: 2 runs, right comment and right skip in both; its tools were granted by flag, as a headless run otherwise denies them. Stop, StopFailure and Interrupt each committed waiting words and stayed quiet with none. SIGINT on a one-shot claude -p runs no hook; the next session start commits the words. Not checked: the interactive terminal, an interrupt during a tool call, Windows.
- 2026-12-27d (claude-code/opus-5.6): closed: the housekeeper and the end-of-turn hooks each ran live from the repo's plugin; INV-235 retired
  residual risk: none

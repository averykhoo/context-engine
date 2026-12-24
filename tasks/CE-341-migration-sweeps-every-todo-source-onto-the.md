---
type: Task
id: CE-341
title: Migration sweeps every todo source onto the board and clears it there; code-comment TODOs may stay but name their task id
brief: 'DEC-459: HANDOFF owed lines, TODO files, notes, agent memory, scratch plans, code TODO/FIXME; one list'
pri: LATER
state: closed
deps: []
goals: [G-5]
source: session 2026-12-20b
created: 2026-12-20
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

Migration sweeps every todo source onto the board and clears it there; code-comment TODOs may stay but name their task id.

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-20b (claude-code/opus-5.5): Scope (DEC-459 and its owner amendment): at adoption (FRAMEWORK §11.4, the adopt skill, procedures § Bootstrap/adopt) inventory every place a task is recorded or remembered: HANDOFF 'Still owed' lines, TODO/ROADMAP files, docs and notes, the harness memory dir (~/.claude/projects/<repo>/memory), .scratch plans, issue trackers if any, code TODO/FIXME/XXX comments. File each on the board (keep its old id as an alias, task.import where a list is large), then clear it from its source (delete the line, or leave a pointer to CE-n) so the board is the one list. Code comments: discretion to the agent; a comment may stay but must name its task id. Then a housekeeping/lint check that flags task-shaped lines outside the board (a TODO without a CE-n in code; an owed line in HANDOFF that names no task). Open question for later: audit already-adopted repos (audio-workspace, zanzibar, adhoc, python-peass) for stray lists.
- 2026-12-22d (claude-code/opus-5.6): Planned, not started (DEC-472 stops new tasks before the move to another machine). Plan: docs/evidence/next-batch-todo-sweep-plan-2026-12-23.md
- 2026-12-24b (claude-code/opus-5.6): Built and merged (fc54000a, 1c9d2e22): G-W15 is the opt-in lint check that fails a task-shaped line naming no open item
- 2026-12-24b (claude-code/sonnet-5.6): closed: adoption sweeps every todo source onto the board, and G-W15 names a task-shaped line with no open item (fc54000a, 1c9d2e22, DEC-492)
  residual risk: none

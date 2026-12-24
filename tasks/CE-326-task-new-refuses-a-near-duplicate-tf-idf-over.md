---
type: Task
id: CE-326
title: task new refuses a near-duplicate (TF-IDF over title, brief and body); task find ranks matches
brief: stdlib TF-IDF, no new dependency; the threshold is set from real duplicate pairs
pri: LATER
state: closed
deps: []
goals: [G-2]
source: session 2026-12-15b
created: 2026-12-15
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

Look for duplicates before a task is filed (US-37).

- `task new` scores the new item's title, brief and body against every open board item and those closed recently, with TF-IDF cosine similarity (stdlib only: no new dependency; embeddings are out of scope for now, owner 2026-12-15).
- Above a threshold it refuses, listing the near matches with their scores; the remedy is to comment on the match instead, or to rerun with a flag naming the matches it was compared to (e.g. `--not-dup CE-x,CE-y`), which is recorded on the new item.
- `task find <text>` ranks board items by the same score, so an agent can look before filing; it is also an MCP tool.
- The threshold lives in `context.toml`, with a by-hand step in `manual-mode.md` (DEC-20).
- Set the threshold from real pairs: the duplicates the owner saw in another repo, plus this repo's history (closed tasks that name another as a duplicate), and the non-duplicates nearest to them.

## Traps

- Sabotage the refusal (DEC-11): drop the check and watch its test go red.
- A threshold that flags related-but-different tasks trains agents to pass the flag blindly.

## Read first

- US-37; `working.py::find` (`decision find`, the substring search this generalises)

## Design review

affects: every agent filing a task, every adopter.
- reduced: false refusals train agents to pass the flag | rung: reduce | control: a measured 0.40, and the flag must name each match
- residual: a reworded duplicate, or one filed in another worktree at the same time, is not refused | rung: individual | why: the score is wording, and each tree sees only its own board | control: `task find` at intake, the near matches in the reply

## Log

- 2026-12-22d (claude-code/opus-5.6): Planned, not started (DEC-472 stops new tasks before the move to another machine). Plan: docs/evidence/next-batch-dupes-plan-2026-12-23.md
- 2026-12-24b (claude-code/sonnet-5.6): task new costs about 0.5 to 0.9 s more per filing (447 task files). Titles that differ only by a number are refused as duplicates, so tests/test_mcp.py's cap test sets dup_threshold to 0. An item that does not parse is passed over and named. The step numbers the import page cites were corrected.
- 2026-12-24b (claude-code/sonnet-5.6): closed: task new refuses a near-duplicate and task find ranks the board (ac467ed4, 41bd1eb6, aff21531, 2c02692f, DEC-493)
  residual risk: INV-296

---
type: Task
id: CE-326
title: task new refuses a near-duplicate (TF-IDF over title, brief and body); task find ranks matches
brief: stdlib TF-IDF, no new dependency; the threshold is set from real duplicate pairs
pri: LATER
state: open
deps: []
goals: [G-2]
source: session 2026-12-15b
created: 2026-12-15
moved: 2026-12-15b
updated: 2026-12-22d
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

## Log

- 2026-12-22d (claude-code/opus-5.6): Planned, not started (DEC-472 stops new tasks before the move to another machine). Plan: docs/evidence/next-batch-dupes-plan-2026-12-23.md

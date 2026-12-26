---
type: Task
id: CE-382
title: 'init offers to keep Claude Code transcripts longer: a month, a year or forever'
brief: "The setting is outside the repo and covers every project: write it only on the owner's answer"
pri: NEXT
state: closed
deps: []
goals: [G-6]
source: session 2026-12-25a
created: 2026-12-25
moved: 2026-12-25b
updated: 2026-12-25b
status: deprecated
closed: 2026-12-25b
---

Claude Code deletes local transcripts after 30 days by default, and with them the token history the engine is tuned by. The owner wants `init` to lengthen that or ask to: a month, a year, or basically forever (SAID-44).

`init` runs without a prompt, so it is a flag (`--keep-transcripts month|year|forever`, 30, 365 and 9999 days) and one line in init's output when the setting is absent; the bootstrap and adopt skills have the agent ask the owner. The value goes in the user's own `~/.claude/settings.json`, which covers every project on that machine, so it is written only on their answer.

Measured in one cloud session: 68 MB for about 1,850 replies over two days (about 35 KB each); gzip took it to 26%, xz to 15%.

Done when: the flag writes the setting, keeping everything else in the file; without it nothing outside the repo is touched and the output says how to; a longer value already there is never shortened.

## Traps

- The first write `init` would make outside the repo: never by default.
- A broken or unreadable settings file is left alone and named.
- Transcripts are plain text and can hold secrets: say so beside the question.
- `init` is never run in this repo; test it in temporary homes only.

## Read first

- `src/context_engine/bootstrap.py`; the plugin's bootstrap and adopt skills; CE-380

## Log

- 2026-12-25a (claude-code/opus-5.6): Docs checked 2026-12-25: the setting is wider than transcripts. It also sets when file-history, tool results, plans, debug files and orphaned worktrees are cleared, so a long value keeps those too; measure a busy PC's whole ~/.claude before recommending forever. Minimum 1; no maximum stated; transcripts are not encrypted, and nothing says they are compressed.
- 2026-12-25b (claude-code/opus-5.6): closed: init --keep-transcripts month, year or forever; written outside the repo only when asked (AC-322, DEC-508)
  residual risk: none

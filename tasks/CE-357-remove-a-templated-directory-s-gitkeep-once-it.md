---
type: Task
id: CE-357
title: Remove a templated directory's .gitkeep once it holds a real file
brief: Housekeeping drops it; a directory with nothing else keeps it
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-22d
created: 2026-12-23
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

audio-workspace feedback entry 19 (2026-12-22), which gives these as the owner's words: "can the engine remove gitkeep automatically when it starts populating the templated directories".

`init` writes a `.gitkeep` into each `bootstrap.py::KEEP` directory and nothing removes it. In that repo four sat beside hundreds of records until the owner noticed.

Done when a templated directory's `.gitkeep` goes once the directory holds another tracked file, and stays where it is the only one (`docs/working` there). Housekeeping looks cheaper than the first write; the by-hand page says the same.

## Traps

- none yet

## Read first

- `src/context_engine/bootstrap.py`

## Log

- 2026-12-24b (claude-code/sonnet-5.6): closed: the close removes a .gitkeep once its directory holds another committed file (6a276b36, 724da530, DEC-499)
  residual risk: none

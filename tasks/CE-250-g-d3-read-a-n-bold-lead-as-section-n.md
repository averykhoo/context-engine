---
type: Task
id: CE-250
title: 'G-D3: read a **§N bold lead as section N'
brief: "found by audio-workspace's upgrade: 2 waivers cover correct citations"
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-11-19b
created: 2026-11-19
moved: 2026-12-10b
updated: 2026-12-10b
status: deprecated
closed: 2026-12-10b
---

G-D3: read a `**§N ...**` bold lead as section N

The audio-workspace 0.6 upgrade (CE-241, 2026-11-19) found it: D-284 has `**§2 What the bottom right covers instead...**` and `**§3 Agent follow-on...**`, and D-285 "D-284 §2" and D-418 "D-284 §3" cite them correctly. `guards.py::BOLD_SECTION_RE` (CE-238, fa4ba48) needs a digit right after `**`, so both are red and took 2 of audio-workspace's 5 waivers. Evidence: `.scratch/ce241-audio/verify.md` § 4, `log.md`.

Fix: accept an optional `§` between `**` and the number; sabotage it against both lines.

## Traps

## Read first
- CE-238; `guards.py::BOLD_SECTION_RE`

## Log

- 2026-12-06k (claude-code/claude-opus-5-5): Feedback aw14 (engine-feedback-2026-12-06): BOLD_SECTION_RE (guards.py) still needs a digit right after **, so a **§2 lead is missed. Also reword manual-mode.md § record waive step 1 (both byte-equal copies): the release notes are right that an amendment cannot fix an append-only body.
- 2026-12-10b (claude-code/sonnet-5.5): escalated: planner->fable: no open call touches CE-250; built as planned (BOLD_SECTION_RE allows a § outside head, waive step 1 reworded)
- 2026-12-10b (claude-code/sonnet-5.5): closed: built and verified; see commits f219be7 f4fac3b 390370e 40c72d0

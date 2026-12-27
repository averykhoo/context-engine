---
type: Task
id: CE-199
title: 'Specify US-22: board items held until a set time, done only at or after it'
brief: Specify first (criteria under US-22); the build is a separate task
pri: NEXT
state: closed
deps: []
goals: [G-3]
source: session 2026-11-07d
created: 2026-11-07
moved: 2026-12-27d
updated: 2026-12-27d
status: deprecated
closed: 2026-12-27d
---

Specify US-22: how a board item can be held until a set time, and done only at or after it.

Source: US-22 (owner, 2026-11-07d), recorded `unspecified`; this task specifies it (G-T1), then the build is filed separately.

Questions to settle, with a recommendation each (the owner rules on anything not cheap to undo):
- What "scheduled" means here: a board item that is not workable before a time (a not-before field that orient, `task list` and the NOW/NEXT tiers respect), or a Claude Code scheduled run that wakes a session at that time to do it, or both (the field as the record, a scheduled run as an optional trigger).
- Where the time lives (a frontmatter field such as `not_before`, owned by an op like `task set`), its format and time zone, and what lint checks (G-5: a hand edit stays legal).
- What happens when the time passes: orient surfaces it (like "Rerank due"), it is promoted, or a housekeeping row does it (G-3: no judgement in `hk_`).
- How it interacts with the tier caps (NOW exactly one, NEXT at most five) and with CE-34's "scheduled routine" for G-T5.

Output: criteria under US-22 (`criterion new --from US-22`), the story confirmed live, and a build task filed.

## Traps

- none yet

## Read first

- US-22
- tasks/CE-34-g-t5-mutation-per-criterion-as-a-scheduled-or.md
- working.py::Engine.orient (the "Rerank due" part)

## Log

- 2026-11-07e (claude-code/claude-opus-5-5): fe65fd8: CE-199: file the task that specifies US-22 (scheduled board items)
- 2026-12-27a (claude-code/opus-5.6): rerank: to NEXT 4 (G-3): US-22 is the only unspecified story and every orient flags it; writing its criteria needs no owner unless a choice is costly to undo.
- 2026-12-27d (claude-code/opus-5.6): Waits on ASK-79. On a plain yes: ask answer ASK-79 --file <words> --title "US-22: what a scheduled task does when its time comes"; in US-22 set story_status: live and words: [SAID-22, <that DEC>], and add one line saying the owner answered ASK-79 there; commit it; task close CE-199 --residual none; then decision accept DEC-513 --covered-by <that DEC>. If the answer differs, change AC-324..328 and record a new decision first.
- 2026-12-27d (claude-code/opus-5.6): closed: US-22 specified: five criteria, the owner's answer, the story live, the design in its decision, the build task filed
  residual risk: none

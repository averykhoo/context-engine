---
type: Task
id: CE-30
title: 'Coverage guard: lint that every FRAMEWORK component, ritual heading and G-id appears in the coverage map or on the board'
brief: The measure for G7; sabotage by deleting one map row; the map is FROZEN and dated, so the guard reads the newest one
pri: NOW
state: closed
deps: [CE-14]
source: session 2026-10-12b
created: 2026-10-12
moved: 2026-10-13a
updated: 2026-12-19d
review: [guard]
status: deprecated
closed: 2026-10-13a
---

Filed by CE-16 (docs/evidence/framework-coverage-2026-10-12.md). The map was checked by a one-off id diff on 2026-10-12; nothing keeps it true when FRAMEWORK.md gains a guard or ritual. A lint guard would grep the §2 component names, the §5.6 and §6.n headings and every G-id out of FRAMEWORK.md and refuse any that is in neither the newest coverage map nor a board item body.

## Design review

affects: every later session, since lint runs in the gate (AC-23); the owner, whose attention a false red costs; every repo the kit deploys to, if the guard ships with `[guards]` defaults
- reduced: a FRAMEWORK.md edit adds a component, ritual or G-id that nothing owns, and no one notices | rung: reduce | control: this guard, sabotaged by deleting one map row and by adding an unowned G-id to a fixture spec
- reduced: the guard fails by passing when a FRAMEWORK heading or id format is reworded, so extraction finds nothing and nothing is checked | rung: reduce | control: the guard reds when an extraction class (components, ritual headings, G-ids) comes back empty or below a floor; a sabotage row empties each class
- reduced: a guard or ritual built by an item that has since closed reads as unowned | rung: reduce | control: every task under `tasks/`, open or closed, counts as the board; pinned by a test with a closed owner
- reduced: the guard reads a stale map when a newer one exists | rung: reduce | control: it picks the newest map by the date in its filename; a test with two dated maps
- reduced: a deployed repo with no FRAMEWORK.md or no coverage map gets a red it cannot fix | rung: reduce | control: the spec and map paths come from `[guards]`; an unset path switches the guard off, and a set path that does not exist is a red (as CE-14's lists do), so a renamed spec cannot pass silently
- residual: a passing mention of an id in a board item body ("G-D4 is not done here") counts as ownership | rung: individual | why: telling ownership from mention needs judgement, and a structured owner field on every item would duplicate the map | control: the map's one-class-per-row rule, redone when FRAMEWORK changes materially
- residual: the map is FROZEN, so making the guard green after a FRAMEWORK change means a new dated map or a new board item, never an edit | rung: collective | why: frozen provenance is never edited (CLAUDE.md) | control: the remedy text names both routes; filing a board item is one `task new`
F: goes stale when FRAMEWORK §2, §5.6, §6 or §8 change their heading or id formats (the empty-extraction red catches this); a new coverage map each time the spec grows materially
A: one function in `src/context_engine/guards.py`, done by hand from manual-mode.md § context-engine lint (grep the ids, diff against the map and `tasks/`); `[guards] off` silences it with no code change
M: reuses the guards frame, `Failure` and `[guards]` path scoping from CE-14; extraction patterns live in one place with the sabotage table pointing at them
E: one guard, one test file section, sabotage rows in the existing table; the remedy names the exact missing id and the two ways to own it

## Log

- 2026-10-13a (claude-code/claude-opus-5-5): Built as G-D12 (guards.py::coverage; [guards] coverage_spec and coverage_maps; AC-56). Not closed yet: review next.
- 2026-10-13a (claude-code/claude-opus-5-5): closed: done: G-D12 coverage guard built, reviewed (5 findings fixed), sabotaged (tools/sabotage_ce14.py AC-56, 30 rows; first-hand: dropping G-D11's map row reds); gate green
- 2026-12-19d (claude-code/sonnet-5.5): CE-333 (moved from guards.py, the floors comment above COMPONENT_SECTION_RE): G-D12 floors, provenance JUDGEMENT. FRAMEWORK.md held 23 components, 14 procedures (then called rituals) and 41 G-ids on 2026-10-13a, counted by the extraction patterns; the floor is wrong if the spec is trimmed below it on purpose. The operations' floor is CE-164 / DEC-283 (39 found at 6688e49 on 2026-11-08, 38 at 77e043e).

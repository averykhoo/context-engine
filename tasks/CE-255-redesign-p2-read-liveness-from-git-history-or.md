---
type: Task
id: CE-255
title: 'Redesign P2: read liveness from git history or op lines instead of declaring it (DEC-348)'
brief: Hand edits stay legal; mtime is not tracked by git
pri: SOMEDAY
state: open
deps: []
goals: [G-7]
source: session 2026-11-25a
created: 2026-11-26
moved: 2026-12-22d
updated: 2026-12-22d
---

Redesign P2 (every artifact declares how it changes and whether it is kept current): can liveness be read from git history or engine op lines instead of being declared? (DEC-348)

The owner, DEC-348's amendments: "We might be able to get away with reading the last modified time or git history now that we've formalized the context engine and don't edit md files by hand", then "look into the redesign of p2 later". P2's recorded failure was docs stating gate status, test counts and task progress that went stale, and a single handoff doc (DEC-348; docs/evidence/principles-origins-census-2026-11-26.md, P2).

## Traps

- Hand edits stay legal (FRAMEWORK §0.2, §6.10): a liveness signal read from the engine's op log misses them; git history sees them but a mechanical touch (housekeeping, a re-stamp) is not a real update.
- mtime is not tracked by git: a fresh clone (CI) sets every mtime to checkout time.
- P2 is a FRAMEWORK §1 principle: a change is an A4-tier call, and the why-file (CE-254) gets its section updated.

## Read first

- `docs/framework/FRAMEWORK.md` P2, §7.5
- `docs/decisions/DEC-348-*.md`

## Log

- 2026-12-22d (claude-code/opus-5.6): rerank: no milestone exit criterion needs it; DEC-348 says later

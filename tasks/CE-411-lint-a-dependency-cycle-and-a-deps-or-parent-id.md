---
type: Task
id: CE-411
title: Lint a dependency cycle and a deps or parent id that names no record
brief: a cycle or a mistyped id in deps blocks work with nothing red
pri: LATER
state: open
deps: []
goals: [G-2]
source: session 2026-12-31c
created: 2026-12-31
moved: 2026-12-31c
updated: 2026-12-31c
labels: [bug]
---

Lint passes three broken links between board items, reproduced on 0.7 in a throwaway repo on 2026-12-31 with hand-edited frontmatter:

- a dependency cycle (A `deps` B, B `deps` A): neither can ever be unblocked;
- a `deps` or `parent` id that names no record;
- a label the repo uses nowhere else, such as a typo of `bug` or `hazard`, which a filter by label then misses.

Reported by an adopting repo's session. Wanted: the first two red, naming the item and the id. The third needs a design first, since labels are free words: a hint for a near miss of a label the engine reads is probably enough.

Not checked yet: whether `task new` and `task dep` already refuse the first two at write time.

## Traps

`working.py` skips a dep that is no board item and calls it lint's to report, but lint does not.

## Read first

## Log

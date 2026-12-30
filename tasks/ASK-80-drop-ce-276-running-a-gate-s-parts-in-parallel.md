---
type: Question
id: ASK-80
title: Drop CE-276, running a gate's parts in parallel?
brief: 'Recommend yes: no repo is known to use it; file it again if one asks'
pri: NEXT
state: closed
deps: []
source: session 2026-12-30b
created: 2026-12-30
moved: 2026-12-30b
updated: 2026-12-30d
last_asked: 2026-12-30d
status: deprecated
closed: 2026-12-30d
answered: {on: 2026-12-30, session: 2026-12-30d, decision: DEC-526}
---

**Context:** The rerank of 2026-12-30 proposes retiring CE-276 (the engine runs a gate's parts in parallel, `gate run --jobs`). This repo declares no gate parts, since CI is its whole gate, and the kit has only a commented template. Zanzibar was allowed to split its gate into parts (DEC-387); whether it did is unchecked.

**Options:**
- Drop it, and file it again if a repo asks for it.
- Keep it at SOMEDAY.

**Recommendation:** Drop it: no repo is known to use it.

## Log

- 2026-12-30d (claude-code/opus-5.6): answered by the owner: DEC-526

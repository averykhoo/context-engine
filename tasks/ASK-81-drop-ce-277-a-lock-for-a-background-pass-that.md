---
type: Question
id: ASK-81
title: Drop CE-277, a lock for a background pass that is not planned?
brief: 'Recommend yes: DEC-516 puts that pass at likely never'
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
answered: {on: 2026-12-30, session: 2026-12-30d, decision: DEC-527}
---

**Context:** The rerank of 2026-12-30 proposes retiring CE-277 (a lock for the sync pass's background agents). The pass it protects is not built, and DEC-516 defers that pass to someday or likely never. The coverage map's G-V3 row cites only CE-277, so that row is changed to cite DEC-516 first.

**Options:**
- Drop it; whoever builds the pass files the lock with it.
- Keep it at SOMEDAY.

**Recommendation:** Drop it: it protects something that is not planned.

## Log

- 2026-12-30d (claude-code/opus-5.6): answered by the owner: DEC-527

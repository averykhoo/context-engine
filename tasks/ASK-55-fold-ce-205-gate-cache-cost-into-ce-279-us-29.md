---
type: Question
id: ASK-55
title: Fold CE-205 (gate cache cost) into CE-279 (US-29)?
brief: 'Fold and retire CE-205: same root as CE-279'
pri: LATER
state: closed
deps: []
source: session 2026-12-06b
created: 2026-12-06
moved: 2026-12-06b
updated: 2026-12-06b
last_asked: 2026-12-06b
blocks: [CE-205]
status: deprecated
closed: 2026-12-06b
answered: {on: 2026-12-06, session: 2026-12-06b, decision: DEC-393}
---

**Context:** Rerank 2026-12-06b (proposal `.scratch/rerank-2026-12-06b/proposal.md`, verified PASS) found that CE-205 (gate cache cost) and CE-279 (US-29: a gate longer than an agent can wait still runs to completion) both arise from agents waiting on a long gate. Retiring a task is the owner's call (procedures § Rerank row 4).

**Options:**
- Fold: retire CE-205 with a pointer, and CE-279 carries its concern
- Keep both: CE-205 stays a separate task in LATER

**Recommendation:** Fold: one task should design how long gates run under agents, and CE-279 is now in NEXT.

## Log

- 2026-12-06b (claude-code/claude-opus-5-5): answered by the owner: DEC-393

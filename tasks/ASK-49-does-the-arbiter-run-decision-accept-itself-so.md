---
type: Question
id: ASK-49
title: Does the arbiter run decision accept itself, so accepted_by names it?
pri: LATER
state: closed
deps: []
source: session 2026-12-05c
created: 2026-12-05
moved: 2026-12-05c
updated: 2026-12-05c
last_asked: 2026-12-05c
status: deprecated
closed: 2026-12-05c
answered: {on: 2026-12-05, session: 2026-12-05c, decision: DEC-384}
---

**Context:** DEC-342's title is "Fable reviews and accepts", and the reviewer-accepts evidence expects `accepted_by` to name the arbiter. Procedures § Clean close step 4a and FRAMEWORK §6.6 leave open who runs `decision accept`: the arbiter's Writes are "nothing". Today the coordinator runs the accepts under its own actor (DEC-349..355), so `accepted_by` names the coordinator and the reviewer exists only in scratch.

**Options:**

- A. The arbiter agent runs `decision accept` itself under its own `CE_ACTOR`, so `accepted_by` names it. Changes procedures 4a and the §6.6 arbiter role (an A4 change).
- B. The coordinator runs the accepts under its own actor (today's practice); the reviewer's verdicts stay in the persisted report.
- C. The coordinator runs them and the accept records the reviewer in a new field (new surface).

**Recommendation:** A, since it makes `accepted_by` say who actually judged and matches the title of DEC-342; B is the cheapest but records the wrong name, and C adds a field for what A gives for free.

## Log

- 2026-12-05c (claude-code/claude-opus-5-5): answered by the owner: DEC-384

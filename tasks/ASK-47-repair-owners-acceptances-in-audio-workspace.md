---
type: Question
id: ASK-47
title: Repair --owners acceptances in audio-workspace and adhoc (CE-251)?
brief: 'repair 18 owner decisions whose amendments hold agent calls: 1, 2 or 3'
pri: NEXT
state: closed
deps: []
source: session 2026-12-05c
created: 2026-12-05
moved: 2026-12-05c
updated: 2026-12-05c
last_asked: 2026-12-05c
blocks: [CE-251]
status: deprecated
closed: 2026-12-05c
answered: {on: 2026-12-05, session: 2026-12-05c, decision: DEC-383}
---

**Context:** CE-251 shows `decision accept --owners` accepted owner decisions whose amendments hold agent calls: audio-workspace 14 (D-312, 328, 368, 374, 376, 381, 386, 388, 389, 410, 411, 418, 419, 426) and adhoc DEC-76 and DEC-80 (clear), DEC-74 (mixed), DEC-69 (borderline). The engine now holds such decisions back (DEC-377). Those records still read ACCEPTED, with `accepted_by` the agent. The repair is outside this repo (FRAMEWORK §6.5 A3), and adhoc may be busy.

**Options:**
1. In each repo, raise one owner question listing the agent calls held in those amendments (id, session, one-line quote), asking the owner to review them; leave `decision_status` as it is. Cost: the records read ACCEPTED until answered; `decision show` marks their amendments once the repo re-pins.
2. `decision set <id> --set decision_status=PROVISIONAL` on each. Cost: owner words left PROVISIONAL contradict §6.5; `accepted_by` stays, describing an acceptance that no longer holds; `record new`'s born rule would refuse such a record.
3. Split each agent call into its own PROVISIONAL decision that refs the owner decision, and amend the owner decision with a pointer. Cost: about 18 records across two repos, and it bypasses the arbiter's review.

**Recommendation:** 1, because it is cheap, honest and reversible; ask before touching adhoc.

## Log

- 2026-12-05c (claude-code/claude-opus-5-5): answered by the owner: DEC-383

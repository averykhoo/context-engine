---
type: Question
id: ASK-60
title: "Four open points from the check list: --continues, stale_after, the relates link, DEC-377's rule"
pri: LATER
state: closed
deps: []
source: session 2026-12-06c
created: 2026-12-06
moved: 2026-12-06c
updated: 2026-12-06d
last_asked: 2026-12-06d
status: deprecated
closed: 2026-12-06d
answered: {on: 2026-12-06, session: 2026-12-06d, decision: DEC-403}
---

**Context:** Four points the CE-237 check list (DEC-397) left for the owner. Each decision stays PROVISIONAL until answered.
- DEC-166: `session start --continues` is a second link beside `--follows` (a continuation versus a follow-up fix), and orient adds a "Continues" part showing the thread. The split is fine-grained, and the owner has asked for a leaner orient.
- DEC-373 call 3: `stale_after` stays a time offset. The record says the owner leaned toward following the OKF v0.3 spec, which allows a date, and never chose.
- DEC-217: the owner's "relates/narrows link kind" (DEC-162) was read as already met by the existing `refs` and `relaxes` links, with no new field.
- DEC-377: it proposes a rule: an agent's call is never written as an amendment to an owner decision; it becomes its own decision that refs the owner's.

**Options:**
- A. Keep all four as recorded, and adopt DEC-377's rule.
- B. Keep DEC-217, DEC-373 and DEC-377's rule, and fold `--continues` into `--follows` to trim orient (a small code task).
- C. Answer point by point.

**Recommendation:** A. `--continues` is already used every session and costs one orient line; `stale_after` as an offset is what every repo uses; DEC-377's rule stops the CE-251 problem at its source.

## Log

- 2026-12-06d (claude-code/claude-opus-5-5): answered by the owner: DEC-403

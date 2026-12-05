---
type: Question
id: ASK-52
title: Who surfaces the random sample of accepted C-tier calls that FRAMEWORK 6.5 promises in the digest?
pri: LATER
state: closed
deps: []
source: session 2026-12-05c
created: 2026-12-05
moved: 2026-12-05c
updated: 2026-12-06a
last_asked: 2026-12-06a
status: deprecated
closed: 2026-12-06a
answered: {on: 2026-12-06, session: 2026-12-06a, decision: DEC-391}
---

**Context:** FRAMEWORK §6.5's C tier (Accept) says "a random sample surfaces in the digest", and no procedure step or engine op does it (evidence §5 item 4 was outside the cut-2 build). The text promises a check nobody runs.

**Options:**

- A. Add a by-hand step to procedures § Clean close 4a: two C-tier accepts chosen by a hash of the session key, named in the close summary. A small per-close cost.
- B. Drop the phrase from §6.5, a wording change to the adopted list.
- C. Build the sample in the engine (evidence §5 item 4).

**Recommendation:** A, since it keeps the owner's spot-check that DEC-342's list intends at the cost of one line per close, without engine work; C is more machinery than a two-item sample needs, and B removes the owner's only window on silent accepts.

## Log

- 2026-12-06a (claude-code/claude-opus-5-5): answered by the owner: DEC-391

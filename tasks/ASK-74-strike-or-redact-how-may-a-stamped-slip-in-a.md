---
type: Question
id: ASK-74
title: 'Strike or redact: how may a stamped slip in a record be corrected?'
brief: A (bracketed insertion only) until slips recur; then B strike
pri: LATER
state: closed
deps: []
source: session 2026-12-11b
created: 2026-12-11
moved: 2026-12-11b
updated: 2026-12-12a
last_asked: 2026-12-12a
status: deprecated
closed: 2026-12-12a
answered: {on: 2026-12-12, session: 2026-12-12a, decision: DEC-441}
---

**Context:** The zanzibar feedback (entry '2026-12-07: digest text written by session close is not checked against the repo's id format') reports a stamped digest with a run-together id. Stamped records are append-only and DEC-13 allows only bracketed insertions to correct one, so the slip stays in the text for good. The id-shape refusal task (US-31) prevents new slips but does not fix a stamped one. Source: zanzibar docs/context-engine-feedback.md.

**Options:**
- **A. No correction op.** A bracketed insertion (DEC-13) is the only fix; the slip stays visible.
- **B. A strike correction.** An op that marks a stamped span struck, keeping the original text readable and stamped.
- **C. A redact op.** Removes the span (for secrets or wrong ids), leaving a marker and a ledger line; breaks append-only for that span.

**Recommendation:** A until slips recur after the id-shape refusal lands; then B, because it keeps the text recoverable and the stamp honest. C only for a secret.

## Log

- 2026-12-12a (claude-code/opus-5.5): answered by the owner: DEC-441

---
type: Question
id: ASK-64
title: "Records-only push: key the Linux push check on the code's content (B1), and does such a push take the code's CI verdict (B5)?"
brief: "Changes 'every push runs the whole gate': the owner's (A1, A4)"
pri: NEXT
state: closed
deps: []
source: session 2026-12-08b
created: 2026-12-08
moved: 2026-12-08b
updated: 2026-12-08c
last_asked: 2026-12-08c
status: deprecated
closed: 2026-12-08c
answered: {on: 2026-12-08, session: 2026-12-08c, decision: DEC-418}
---

**Context:** every record commit, a session close included, puts the whole Linux push gate back before a push, because the push check is keyed on the commit hash alone (`src/context_engine/gate.py::push_covering`). US-25's 2026-12-08a amendment makes a prompt push of the close matter (another PC may abandon a session whose close is unpushed), so that cost lands on nearly every push. Fable's fix B1 also keys the push check on the code scope's content id: a records-only push then runs lint and the record readers locally and skips the Linux run. Its risk: a records-only commit that is red only on Linux is caught by CI after the push. B5 would further let such a push take the code's CI verdict instead of owing a new one. This changes "every push runs the whole gate" (contract, CLAUDE.md § Gate) and narrows DEC-386, so it is the owner's (A1, A4; ASK-44's precedent). Rulings: docs/evidence/fable-rulings-ask63-2026-12-08.md.

**Options:**
- **B1 only:** key the Linux push check on the code's content id; a records-only push still owes a CI verdict to the next session.
- **B1 and B5:** as above, and a records-only push takes the code's green verdict, owing none.
- **Neither:** every push keeps running the whole Linux gate.

**Recommendation:** (fable) B1 only. It is DEC-405's reasoning applied to the Linux check: the Linux run already passed on that exact code, and CI still runs on every push. Not B5: with B1, CI on the pushed commit is the only Linux run that sees those records, and the owed verdict is the one record that someone read it; it costs one orient line and one `--ci` flag in the next session.

## Log

- 2026-12-08c (claude-code/claude-opus-5-5): answered by the owner: DEC-418

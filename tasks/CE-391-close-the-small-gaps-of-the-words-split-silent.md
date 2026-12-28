---
type: Task
id: CE-391
title: 'Close the small gaps of the words split: silent hand edits, the withdraw reply, and the Intake row'
brief: No release or roll-out (DEC-480); the kit's runbook copies stay byte-equal
pri: LATER
state: closed
deps: []
goals: [G-2]
source: session 2026-12-27a
created: 2026-12-27
moved: 2026-12-28a
updated: 2026-12-28a
status: deprecated
closed: 2026-12-28a
---

Split from CE-362, whose release and roll-out are held (DEC-480). All four were reproduced on 2026-12-27.

- A hand edit can stop owner words counting, and lint says nothing: dropping an id from a successor's `words` while it still cites others; marking that successor `invented:`; citing, from a retired story, an id no other story cites; `status: deprecated` on a words record. FRAMEWORK §3.2 and record-retire.md say owner words never stop counting on an agent's call.
- The reply of `record retire --by owner` does not name a leading id it ignored because it holds no owner words.
- record-retire.md says to add "the ids before the colon", which would include that ignored id.
- procedures.md § Intake row 5 does not show the leading id and colon that `--why` needs where owner words are kept apart.

Done when: lint reports each of the four hand edits, or FRAMEWORK §3.2 and record-retire.md say it does not; the reply names each ignored id, with a test seen red; both pages are corrected, kit copies included.

## Traps

- A retirement must not turn another story red with no edit to blame (guards.py::statement_problems).
- It touches FRAMEWORK.md and the kit's runbooks, so the builder is on the most tier (DEC-330).
- Do not edit the charter here: that needs the owner's yes and stays on CE-362.

## Read first

- FRAMEWORK §3.2; docs/runbooks/manual-mode/record-retire.md; working.py::Engine._owner_words; tests/test_words.py

## Log

- 2026-12-27a (claude-code/opus-5.6): compared with CE-362 (--not-dup): not a duplicate
- 2026-12-28a (claude-code/opus-5.6): closed: 6a18a817: lint (G-I2) reports the four hand edits, a ruled_by on a words record, and a deleted keeper; the reply names ignored ids; pages corrected. AC-286 and AC-287 reworded. Two independent verifier rounds, the second PASS; its leftover findings fixed. FRAMEWORK §3.2 lists what lint still cannot see.
  residual risk: none

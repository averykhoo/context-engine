---
type: Task
id: CE-304
title: 'Owner-spoken amendments: bind the words, not only the lead (CE-278 verifier F1, F2)'
brief: lint checks the lead but not the words after it; a hand entry with header actor owner needs no op line
pri: LATER
state: closed
deps: []
goals: [G-7]
source: session 2026-12-09b
created: 2026-12-09
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

Verifier findings on CE-278 (.scratch/ce-237-related/ce278-verify.md): F1 an agent can edit the words after a real lead, lint green (fix: words or sha on the op line, compared by lint); F2 a hand-written entry with header actor owner is exempt by OWNERS_OWN_RE and needs no op line (older, DEC-377); F3 FRAMEWORK 5.6 digest list and 6.3 receipt list omit spoken:. Close-digest quote is the only check on --speaker (F4, by design).

## Log

- 2026-12-09b (claude-code/claude-opus-5-5): CE-286 verify2 (P6, P7, P10): the words-not-bound gap also covers plain agent entries (rewritten text or an appended indented line under a pre-cutoff entry stays green) and pointers: CE-286 round 2 makes lint fail an indented line under a `see` pointer, but the words of a plain or spoken entry are still not bound to its op line.
- 2026-12-24b (claude-code/sonnet-5.6): Still unbound: lines logged without a hash, a forged op line, and text written by record retire, record confirm and decision import. Register: INV-275 is answered in both halves; INV-276 narrows to these.
- 2026-12-24b (claude-code/sonnet-5.6): closed: amend op lines carry a hash and lint fails an entry that no longer matches (ffc554e3, 2b139a1b, DEC-490)
  residual risk: INV-295

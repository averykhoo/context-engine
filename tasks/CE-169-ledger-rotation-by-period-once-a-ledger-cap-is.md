---
type: Task
id: CE-169
title: Ledger rotation by period once a ledger cap is set (FRAMEWORK 7.1, by trial 11.4)
brief: 'Cap set (400000 bytes): rotate or raise it before then; the close that crosses it is refused, later ones only red lint'
pri: HOLD
state: open
deps: []
goals: [G-3]
source: session 2026-11-01b
created: 2026-11-01
moved: 2026-12-28a
updated: 2026-12-28a
not_before: '2027-01-25T00:00:00+00:00'
---

Split out of CE-6 by DEC-138: FRAMEWORK §7.1 adopts rotation by trial (§11.4) once a ledger cap is set, and none is set. Rotation touches every ledger reader. Measured 2026-11-01: docs/ledger/session-log.md 88,886 bytes, 76 entries; the op log is not covered by §7.1.

## Traps

## Read first

- FRAMEWORK §7.1, §11.4; CE-6's log

## Log

- 2026-12-28a (claude-code/opus-5.6): Held until 2027-01-25: the ledger should near the 380000-byte headroom warning between about 2027-01-26 and 2027-01-31. Then build rotation or raise the cap. Settle here too: G-D1's refusal first says to move text out of the file, and raising the cap comes last, but FRAMEWORK §7.1 says nothing in the ledger is cut to fit, so for the ledger the remedy should name only rotation or a higher cap.

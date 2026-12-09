---
type: Task
id: CE-304
title: 'Owner-spoken amendments: bind the words, not only the lead (CE-278 verifier F1, F2)'
brief: lint checks the lead but not the words after it; a hand entry with header actor owner needs no op line
pri: LATER
state: open
deps: []
goals: [G-7]
source: session 2026-12-09b
created: 2026-12-09
moved: 2026-12-09b
updated: 2026-12-09b
---

Verifier findings on CE-278 (.scratch/ce-237-related/ce278-verify.md): F1 an agent can edit the words after a real lead, lint green (fix: words or sha on the op line, compared by lint); F2 a hand-written entry with header actor owner is exempt by OWNERS_OWN_RE and needs no op line (older, DEC-377); F3 FRAMEWORK 5.6 digest list and 6.3 receipt list omit spoken:. Close-digest quote is the only check on --speaker (F4, by design).

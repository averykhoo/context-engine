---
type: Task
id: CE-362
title: 'After the words split: release it, take it to the other repos, close its small gaps'
brief: CE-349's slices 6 to 8 and its verifier's leftovers
pri: LATER
state: open
deps: []
goals: [G-6]
source: session 2026-12-22d
created: 2026-12-24
moved: 2026-12-22d
updated: 2026-12-22d
---

What CE-349 left, from docs/evidence/words-stories-split-plan-2026-12-22.md (slices 6 to 8) and its last verifier report, 2026-12-23. This repo's 37 stories were migrated on 2026-12-24.

- **Slices 6 to 8:** the release, the owner's other repos, and later the removal of the old story form (the new one becomes the default in 0.8, DEC-463).
- **A hand edit can still silence owner words and lint does not say so:** dropping an id from a successor's `words`, marking that successor `invented:`, citing an id from a story already retired, or `status: deprecated` on a words record. FRAMEWORK §3.2 and `record-retire.md` promise more than that. Say so there, or add a lint notice.
- **The withdraw reply does not name a leading id that is not owner words** (it is ignored), and the by-hand page says to add "the ids before the colon", which would include it.
- **`procedures.md` § Intake row 5** does not show the leading id and colon that `--why` needs.
- **The charter says the words are "verbatim in US-9"**; they are now in SAID-9, which US-9 cites. Changing the charter needs the owner's yes; do it when the charter is next edited.

## Traps

- Do not run the migration in another repo before its owner has read the new statements.

## Read first

- FRAMEWORK §3.2, the block on words kept apart from stories
- `docs/runbooks/manual-mode/record-retire.md`

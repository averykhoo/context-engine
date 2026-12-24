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
updated: 2026-12-24b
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

## Log

- 2026-12-24b (claude-code/opus-5.6): Side quest, 2026-12-24 (DEC-480; read from Claude Code's cloud docs and this repo, nothing dispatched or pushed): slices 6 to 8 mostly work from a cloud session. Blocked: the cloud's git proxy refuses pushing a tag and deleting a branch. Smallest way round, a guess at 170 lines: (1) a release workflow the owner approves, started by hand with a version and a commit, which checks the commit is on main and green in CI, then tags it; checks in a read-only job, the tag in a second; inputs through env; an existing tag refused; (2) a workflow on pushes to main that deletes merged ci/ branches; (3) release.md, procedures and a test that pins both. The owner creates the release environment with themselves as reviewer. Not confirmed: starting a workflow through the proxy (the owner can press Run workflow instead), and an install from a tag.
- 2026-12-24b (claude-code/opus-5.6): For the other repos, from the cloud: a cloud clone sees only what was pushed, so each needs its local work pushed from the PC first; then a cloud environment with the kit README's setup script. audio-workspace is thought to be on GitLab, where a cloud session cannot push. The owner says which repos are free (DEC-468) and reads the new statements before any words migration. Open tasks citing .scratch/ files that exist only on the owner's PC, to copy into docs/evidence/ after a read for private content: CE-308 (2026-12-18a/milestone-review.md), CE-343 (2026-12-20b/fable-lane-narrowing.md), CE-193 (2026-12-18a/adopter-feedback.md), CE-249 (ce241-adhoc/log.md, ce241-audio/log.md), CE-303 and CE-304 (ce-237-related/fable-rulings.md, ce278-verify.md).
- 2026-12-24b (claude-code/opus-5.6): DEC-481: no step may need the owner at the PC. Found 2026-12-24: two of the adopting repos already have cloud sessions, and the owner's desktop offers Remote Control folders for the others. Workflows are CE-365.

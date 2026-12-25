---
type: Task
id: CE-377
title: 'Fewer-commits leftovers: citations across sessions, id reuse, hand moves and test cost'
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-24b
created: 2026-12-25
moved: 2026-12-25a
updated: 2026-12-25a
status: deprecated
closed: 2026-12-25a
---

Small gaps left from the fewer-commits work (CE-343, CE-351, CE-363).

- `session close` commits words that cite another session's uncommitted record without that record: HEAD is red on G-D3 and the reply says nothing. `commit -m` in that case is refused with G-D3's remedy only, never naming the missing file.
- `record new` takes ids from files and reservations only, so after the newest record's file is deleted its id is reused and G-D2 goes red.
- A hand `git mv` or removal of a record with no waiting op line, named by the caller, commits and leaves G-W7 red.
- A cited record of another session with broken YAML holds back this session's words and path commits.
- The end-of-turn hook exits silently and takes nothing where the project is itself a linked worktree with no `.context-engine`.
- No test fails when the way back loses its "indented two spaces" words, or orient its last clause about committing each named file.
- The way-back tests spend most of their time in lint; taking `Store.commit_paths` in `commit_all` roughly halves the 37 of them.

## Traps

- Check each against the code first: later commits may have closed it.

## Read first

- DEC-502

## Log

- 2026-12-25a (claude-code/sonnet-5.6): Built in 9991bf91, and 7c0c20fa for ask answer's batch (DEC-504; AC-317, AC-313 widened, AC-314). Dropped on purpose: a cited record with broken YAML goes on holding back words and path commits (the refusal names the file, nothing is lost, and the other way is a HEAD that fails lint); the silent end-of-turn hook in a linked worktree with no .context-engine (the session-start hook there already says so and gives the fix). A half-edited board record already stops a session close through hk run close, so the half-edit test uses a decision.
- 2026-12-25a (claude-code/opus-5.6): closed: deleted ids stay taken, commits carry the records they cite, and a hand removal of a record is refused (9991bf91)

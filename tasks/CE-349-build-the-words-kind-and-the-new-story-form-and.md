---
type: Task
id: CE-349
title: Build the words kind and the new story form, and migrate this repo's stories (DEC-462)
brief: Plan slices 1 to 5, in sequence; waits for the owner's go-ahead
pri: NOW
state: closed
deps: [ASK-76]
goals: [G-2, G-5, G-6]
source: session 2026-12-22b
created: 2026-12-22
moved: 2026-12-22d
updated: 2026-12-22d
status: deprecated
closed: 2026-12-22d
---

Build the split of owner words from user stories and migrate this repo (DEC-462), following docs/evidence/words-stories-split-plan-2026-12-22.md: its Rulings section first, which overrides the plan below it, then slices 1 to 5 in order. Slices 6 to 8 (release, other repos, removal of the old form) are filed when slice 5 is done.

Waits for the owner's go-ahead to build.

## Traps

- Before any agent-written story exists, `working.py::Engine._owner_record` must stop counting a live story as owner authority.

## Read first

- docs/evidence/words-stories-split-plan-2026-12-22.md
- DEC-462

## Log

- 2026-12-22d (claude-code/opus-5.6): DEC-467 (owner): build approved. DEC-466: use the linking that exists; no permanent split command, a migration-only step is acceptable. DEC-465: whole message, sanitized with readable placeholders such as {person name}; this replaces the plan's marked cuts. Re-scope the plan to the smallest build before building; runs after CE-339 and CE-330.
- 2026-12-22d (claude-code/opus-5.6): Probe in a throwaway clone (2026-12-22): config alone gives the words kind (record new words -> SAID-1, stamped) and a story with words=[SAID-1,SAID-2]; the key needs types words = list or it is stored as a string. Still missing: an agent-authored story is refused (actor), a story citing SAID-99 is accepted at write time, why SAID-1 finds no citer, and stories are append-only so a statement cannot be edited. Lint was not seen to finish in the probe. Planner: start from these gaps, not from the plan's slices.
- 2026-12-22d (claude-code/opus-5.6): DEC-468 (owner): after the cutover, retire US-26 and merge US-33 into US-29, quoting the owner's words; the other repos' migration waits for the owner's word.
- 2026-12-22d (claude-code/opus-5.6): Built on branch ce-349 (0e4f6e5f, pushed), off by default. Rehearsed on a clone: 37 stories, words unchanged. Owed: the verifier's verdict (statements against the words), merge, then the cutover here (plan § Hand-over), US-26 retired and US-33 merged into US-29 (DEC-468).
- 2026-12-22d (claude-code/opus-5.6): Verifier FAIL at 0e4f6e5f (CI green, run 51249585714): words of a retired story still counted as owner authority; 6 of 16 statements misstated the owner; a failure in the op log left the migration half logged. Fix round running on branch ce-349; not to be merged before a PASS.
- 2026-12-22d (claude-code/opus-5.6): Second verifier PASS at 05078b8f (CI green, run 51285423191); all 12 reworded statements faithful. Fixing its follow-ups before the cutover: an agent's retire can switch off owner words (N1), and --why takes every id it names (N2). Then the owner reads the statements.
- 2026-12-22d (claude-code/opus-5.6): Verifier PASS on 8b8d7630 at 40d3c315 (CI green, run 51310033426). Left over, not blocking: a hand edit can still silence owner words and lint does not say so (drop the id from a successor's words, mark it invented, cite the id from a retired story, or deprecate the words record), while FRAMEWORK 3.2 and record-retire.md promise more than that; the withdraw reply does not name a leading id that is not owner words; procedures.md step 5 does not show the leading id and colon. Not checked: a fresh rehearsal on this repo's 37 stories since the lock change.
- 2026-12-22d (claude-code/opus-5.6): closed: The words kind and the new story form are on main; 37 stories migrated with every body unchanged; US-33 folded into US-29, US-26 retired; verifier PASS, CI green on acfe7206 (run 51495868739)
  residual risk: INV-291

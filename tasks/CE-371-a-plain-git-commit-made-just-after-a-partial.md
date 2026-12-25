---
type: Task
id: CE-371
title: A plain git commit made just after a partial engine commit can revert it unnoticed
brief: Rare, needs two committers in one checkout; was so before CE-364
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-24b
created: 2026-12-24
moved: 2026-12-25a
updated: 2026-12-25a
status: deprecated
closed: 2026-12-25a
---

A plain `git add; git commit` that starts right after a partial engine commit lands can revert it. The plain commit reads the real index before the engine has refreshed the committed paths in it (`commit.py::_reset`), and lands after the engine's last look at HEAD, so its tree holds the old versions. The engine's reply said "committed", truthfully at that moment. Found by CE-364's verifier under heavy contention: 11 of 13 reverted paths had no warning. It was so before CE-364. `git commit -o` and the engine's own commits do not do it.

Not fixed in CE-364: closing the window means updating HEAD and the real index as one step under git's index lock, the kind of rewrite that failed twice in CE-355.

Options to weigh: hold `index.lock` only for the last step; or detect it afterwards (lint, orient or the next engine commit notices a commit whose tree silently restores older versions of paths an engine commit had just changed) and name the commands that put them back.

Done when such a revert is prevented, or is named by the engine no later than the next session's orient, with a test seen red.

## Traps

- Hooks run git during a commit: an index lock held across a hook breaks them.
- A commit that reverts a path on purpose must not be flagged forever.

## Read first

- `src/context_engine/commit.py::_commit_partial`, CE-364, CE-355

## Log

- 2026-12-25a (claude-code/sonnet-5.6): Built in a3f21b67 (DEC-504; AC-315, AC-317 covers ids). Measured by the planner: no candidate in this repo's last 1000 first-parent commits. Not reported: an undone commit older than the 200-commit scan; a file no op line names that was edited again since; a commit that undid only op lines naming no file. A revert kept on purpose with the newer text uncommitted in the tree is named until committed or 200 commits old. Leftovers: CE-383, CE-384.
- 2026-12-25a (claude-code/opus-5.6): closed: orient names a recent commit that put older versions of files back, with the way back (a3f21b67)

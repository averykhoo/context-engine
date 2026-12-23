---
type: Task
id: CE-355
title: context-engine commit can corrupt binaries and drop the executable bit (it re-reads files)
brief: Data damage; reproduced with git commit -o under '* text eol=lf'. First in the next batch
pri: LATER
state: open
deps: []
goals: [G-6]
source: session 2026-12-22d
created: 2026-12-23
moved: 2026-12-22d
updated: 2026-12-22d
---

Reported 2026-12-23 by a session in an adopting repo (engine 0.6.0.dev0): `context-engine commit <paths>` after a `git mv` of a tree corrupted six PNGs and dropped the executable bit on two scripts. It says a plain `git mv` and `git commit` keeps both.

Reproduced the same day with git alone, in a throwaway repo on Windows whose `.gitattributes` says `* text eol=lf`: `git mv a b` then `git commit -o -- a b` re-reads each file from the working tree, so CRLF byte pairs inside a PNG became LF (the blob changed) and mode 100755 became 100644. The same move with a plain `git commit` kept blob and mode. `commit.py` commits with `git commit --only`, the same form. The engine's own command was not run for this. `* text=auto eol=lf`, which the kit README recommends, was not tried.

Done when an engine commit never changes a binary's bytes or a file's mode that the caller did not change: keep a staged rename's blob and mode, or refuse and name the path. A test per case, seen red; the by-hand commit page warns of the same trap for `git commit -o`; the kit README says never to use `* text` without `=auto`.

## Traps

- Any `git add` damages a new binary under `* text` too; that part is the repo's attributes, so a refusal has to name `.gitattributes`.

## Read first

- `src/context_engine/commit.py`

## Log

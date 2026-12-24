---
type: Task
id: CE-355
title: context-engine commit can corrupt binaries and drop the executable bit (it re-reads files)
brief: Data damage; reproduced with git commit -o under '* text eol=lf'. First in the next batch
pri: NOW
state: closed
deps: []
goals: [G-6]
source: session 2026-12-22d
created: 2026-12-23
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

Reported 2026-12-23 by a session in an adopting repo (engine 0.6.0.dev0): `context-engine commit <paths>` after a `git mv` of a tree corrupted six PNGs and dropped the executable bit on two scripts. It says a plain `git mv` and `git commit` keeps both.

Reproduced the same day with git alone, in a throwaway repo on Windows whose `.gitattributes` says `* text eol=lf`: `git mv a b` then `git commit -o -- a b` re-reads each file from the working tree, so CRLF byte pairs inside a PNG became LF (the blob changed) and mode 100755 became 100644. The same move with a plain `git commit` kept blob and mode. `commit.py` commits with `git commit --only`, the same form. The engine's own command was not run for this. `* text=auto eol=lf`, which the kit README recommends, was not tried.

Done when an engine commit never changes a binary's bytes or a file's mode that the caller did not change: keep a staged rename's blob and mode, or refuse and name the path. A test per case, seen red; the by-hand commit page warns of the same trap for `git commit -o`; the kit README says never to use `* text` without `=auto`.

## Traps

- Any `git add` damages a new binary under `* text` too; that part is the repo's attributes, so a refusal has to name `.gitattributes`.

## Read first

- `src/context_engine/commit.py`

## Log

- 2026-12-24b (claude-code/sonnet-5.6): 2026-12-24b: built, uncommitted, awaiting an independent verifier (the task agent had no agent tool, so it planned and built itself). Engine on Linux before: '* text eol=lf' changed a renamed PNG, a renamed CRLF text file and a new binary; '* text=auto eol=lf' changed the renamed CRLF text file; core.filemode=false dropped 100755 under every attribute, on both the --only and the partial path. PROVISIONAL (claude-code/claude-sonnet-5-6): commit always from a temporary index, not --only; a binary git add would rewrite refuses; core.filemode=true and index/disk mode differ, the one unlike HEAD wins, and for a file not in HEAD it refuses; binary means NUL in the first 8000 bytes.
- 2026-12-24b (claude-code/opus-5.6): Fix round 1 after a verifier FAIL (claude-code/claude-opus-5-6), uncommitted. The engine now holds git's index.lock from before it reads the index until the new one is in place; a commit built on a HEAD that moved is taken back (update-ref, compare and swap) and made again. PROVISIONAL, replacing the builder's calls: mode = the one on disk, and an executable bit staged but not on disk refuses (committing it would let the next commit flip it back); binary = git's own `ls-files --eol` check, refused only when its CRLF would be rewritten to a blob HEAD lacks; an edited skip-worktree file refuses, also inside a named directory (before, silently left out); a path is literal, never a glob; post-commit runs after the real index is in place, by a temporary core.hooksPath that wraps the other hooks. `git commit --only` kept for the undamaged paths was rejected: other sessions' op lines need the temporary index anyway, so there would be two paths to keep safe.
- 2026-12-24b (claude-code/opus-5.6): Design changed after two verifier FAILs (session 2026-12-24b). The first build replaced git commit --only with the engine's own index handling; it fixed the damage but could lose or revert work around hooks, signals and locks. Now: keep --only, and before it refuse any path whose blob or mode it would change though the caller did not, naming the path and the way round. This supersedes the PROVISIONAL calls commented earlier on this task (mode rule, binary rule, skip-worktree refusal, literal paths).
- 2026-12-24b (claude-code/opus-5.6): closed: An engine commit refuses, naming the paths, rather than change a binary's bytes or a file's mode nobody changed
  residual risk: INV-292

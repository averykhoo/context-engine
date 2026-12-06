FROZEN: fable design read on local history for uncommitted undo (ASK-59), session 2026-12-06f. Two hook timings and git config were measured; the rest is reasoned and marked unverified where so.

## Owner brief, verbatim

> Maybe get fable to help with the design of this, or decide if it should even be programmatic or if it should be more manual if it's too tricky. I like how jetbrains has local history for all files, and personally use that a lot to rollback without commits, but I'm not sure that's a good idea to replicate in this engine since it implies running a sort of parallel git and autocommit or managing a bunch of snapshots and deciding when to clear or not clear old stuff out. But if it's not too much effort it's probably the best way to handle it, since the agent can check which changes  it made in our own mini version control and that solves all the complexity with minimal effort needed to figure out which agent did what

# ASK-59: local history for uncommitted undo (fable design reader, 2026-12-06)

Reader: claude-fable-5-2. Read-only; nothing in the repo changed but this file.
Read: docs/evidence/rollback-review-fable-2026-12-06.md; procedures.md § Rollback and close;
plugin/hooks/hooks.json; plugin/scripts/ce-engine; src/context_engine/hook.py (docstring);
docs/evidence/worker-hooks-spike-2026-11-26.md (grep). Measured 2026-12-06 on this laptop:
hook launch time, git settings, the Bash tool's environment. "Unverified" marks what I reasoned only.

## 1. Verdict: hybrid. Capture by program, undo by hand from a report

- **Capture is programmatic**: a hook records every edit-tool write (before bytes, after bytes, who,
  when). It is dumb, append-only, decides nothing, and never blocks a tool call.
- **Undo stays manual, read from one report**: `context-engine history show <key>` sorts the session's
  files into `clean` / `mixed` / `gone` and prints the exact restore step for each. The agent does the
  steps under the rollback runbook, on the owner's word. No `history undo` operation at first.
- **Why not fully manual:** H4 has no manual answer. After compaction, for subagents' edits, and for a
  closed session, nobody holds the facts; "left and listed" is safe but undoes nothing uncommitted.
- **Why not a full programmatic rollback:** the tricky part was never restoring bytes, it is deciding
  whose a change is. The log settles that for edit-tool writes and says "unknown" for the rest; a
  program that acted on "unknown" would be the dangerous part. CE-215 stays deferred.
- **The owner's worry (a parallel git, autocommit, snapshot upkeep) does not arise**: no commits, refs or
  index. One content-addressed folder, one JSONL per agent, one retention number, as JetBrains has.
- **What it buys beyond the manifest I proposed before:** with the bytes kept, a destroyed edit is
  recoverable for N days, whoever destroyed it. That turns H1, H2, H5 and H6 from "must never happen"
  into "can be put back", which is why local history feels safe to use.

## 2. The smallest design

### 2.1 Store: own files under `.context/history/`, not git's object DB

    .context/history/objects/<aa>/<sha256>          zlib of the file's exact bytes
    .context/history/log/<harness session_id>/<agent_id or "main">.jsonl

I judge against `git hash-object -w`, for four reasons:
1. **Retention there is not ours.** `git gc --prune=now` or `git prune`, by anyone, deletes every
   unreferenced blob at once and silently. The two-week default counts from the object's mtime and is
   a side effect, not a promise. Keeping blobs safe needs a ref, and a ref needs trees and commits:
   exactly the parallel git the owner does not want.
2. **Cost on Windows.** Measured here: the existing hook path (git alias, sh, python) takes 236, 259,
   280 ms a call; one `git hash-object` adds 58 to 119 ms, twice per hook. Python writing the file
   itself adds no process.
3. **Byte-exactness.** `hash-object` on a path applies clean filters unless `--no-filters`
   (`core.autocrlf` is `false` here, but the kit runs in other repos). Own store: bytes in, bytes out.
4. This repo already sits at 6,258 loose objects (`git count-objects -v`), near `gc.auto`'s default of
   6,700; adding one or two per edit makes auto-gc fire more often (unverified how much it matters).

Git's store would have given free cleanup (2.5 below is about 25 lines instead) and `git diff <blob> <blob>`
(the report writes versions to temp files for `git diff --no-index` / `git merge-file`). `.context/` already
holds `gate/` and `engine.lock` with its own `.gitignore`, and is not `.scratch/`, so no sweep deletes it (H12).

### 2.2 Capture: PreToolUse and PostToolUse on `Write|Edit|NotebookEdit`

One log line per event, raw, nothing resolved at write time:

    {"t": "...", "ev": "pre"|"post", "tool": "Edit", "tool_use_id": "...", "path": "<repo-relative>",
     "sha": "<sha256 or null if the file is absent>", "session_id": "...", "agent_id": "...",
     "agent_type": "...", "transcript_path": "..."}

- `pre` stores the bytes before, `post` the bytes after; they pair on `tool_use_id`. A `pre` with no
  `post` (denied, failed) is ignored. Files outside the repo, ignored-by-size (over, say, 5 MB: hash
  logged, bytes not stored, `"stored": false`) and anything under `.context/` are skipped.
- One file per agent, so parallel subagents never append to the same file. Objects are written to a
  temp name then renamed; an existing object is left alone.
- Always exit 0, no stdout: same promise as `hook.py`. Standard library only.
- **Possible halving (probe):** the PostToolUse event's `tool_response` for Write/Edit may carry the
  original file content. If it does, one PostToolUse hook is enough. Unverified; pre+post is the
  design until probed.

**What it misses**, and the answer: Bash writes (`sed -i`, redirects, formatters, generators,
`git mv`, `rm`), MCP writes, other harnesses, a human in an editor. The engine's own record writes
are missed too, but the op log already attributes those. I keep the earlier rule: **the log is a lower
bound; never infer ownership from a before/after tree diff** (in a shared tree that hands B's edits to A).
A cheap sweep still earns its place, as *exclusion*, not attribution:
- at `session start` and at close, log one `sweep` line: `git status --porcelain` paths with each
  dirty or untracked file's sha256 (bytes not stored);
- a file dirty at my start with the same hash now is **provably not mine**; a file dirty now, clean at
  my start and in nobody's log is **unattributed**: listed, left, the owner's call.
A sweep after every Bash call would narrow "unattributed" at 250 ms per call: defer; the drill decides.

### 2.3 Attribution: harness session to CE key

- The Bash tool's environment carries `CLAUDE_CODE_SESSION_ID` (seen 2026-12-06, in this subagent's
  shell; its value is also the scratchpad directory's name). So `session start` can read it and put
  `harness_session` in its `session.start` op line with no hook involved. That removes H3 as an open
  call for the CLI path. Through the MCP server the variable may be absent (unverified): the server
  then records none and the report asks for the id.
- **Probes needed before the read path is trusted** (one small spike, like 2026-11-26's): (a) is a
  subagent's hook `session_id` the parent's? (b) does `CLAUDE_CODE_SESSION_ID` in a subagent's Bash equal
  it? (c) both for a Workflow agent; (d) do PostToolUse hooks fire for subagent and Workflow edits?
  (e) the id after resume or compaction. The earlier spike saw `agent_id`/`agent_type` on a subagent's
  PreToolUse (q2a) and a PreToolUse `Read` hook fire for a workflow agent (q4c); it recorded no `session_id`.
- The design does not wait on the answers: the hook logs `session_id`, `agent_id` and
  `transcript_path` raw, and the read path resolves a subagent to its parent by whichever holds
  (the directory layout of `transcript_path` is the fallback). A CE session maps to a *set* of
  harness ids (resume, `--continues`), which the op log accumulates.

### 2.4 Undo: the rule in the brief is nearly right; it needs the chain check

"Current == my last after, so restore my first before" fails on H1: A writes (a0 to a1), B writes
(to b1), A writes again (b1 to a2). Current equals a2, and restoring a0 deletes B's edit. Correct rule,
per file, over my paired writes w1..wn:

- **clean**: every `before(w[i+1]) == after(w[i])` and `current == after(wn)`. Nobody else wrote in
  between or since. Restore `before(w1)`; where that is "absent", I created the file: delete it
  (listed in the plan first; its bytes stay in the store). Note the target is **my first before, not
  HEAD**: if the file already held B's uncommitted hunks when I first touched it, they survive, which
  `git restore --source=HEAD` (step 4 today) does not give.
- **mixed**: any link broken, or `current != after(wn)`. Never restored whole. The report offers a
  reverse 3-way per write, newest first: `git merge-file -p <current> <after(wi)> <before(wi)>` (base
  is my after, theirs is my before: it takes my change out and keeps everything else). Clean merges
  are shown as a diff for the agent or owner to accept; a conflict leaves the file as it is, with the
  three versions written out. This is new: the manifest could only say "mixed, left".
- **gone**: an object the log names has been cleared. Say so; fall back to "left and listed".
- Every restore first stores the current bytes and logs a `restore` line (the engine's write does not
  pass the hook), so an undo is itself undoable, and re-checks the hash immediately before writing.

Against the holes: **H1** chain check. **H2** before `commit <path>`, the engine can list paths where
another session's log holds writes not yet in HEAD, or where the chain from HEAD's content to current
is not wholly mine: a warning in the commit's output, not a refusal (my own Bash formatter would
trip a refusal). After a swept commit, the log still separates B's hunks from mine, so "restored" in
§6.13 can consult it. **H4** the log is on disk, keyed by session: compaction, subagents and a
closed session all read the same. **H5** the window shrinks to check-then-write inside one process,
and a hooked loser's bytes are in the store. **H6** the report is computed from hashes each time, so
a retry after a crash re-derives the truth (restored files show as already at `before(w1)`); the
baton from amendment b is still wanted for the record half. **H9** unchanged: lower bound.

### 2.5 Retention and cost

- One rule: at `hk run start`, delete each agent log whose newest line is older than N days, then
  each object no remaining log names (mark and sweep; the logs are small). N is the owner's call; I
  suggest 14 (JetBrains defaults to 5 working days). A session's log is not dropped at its close:
  §6.13 lets a follow-up session roll a closed one back.
- Disk (unverified estimate): each edit adds at most one new object (its after; the next edit's
  before is the same object), a source file compresses to a few KB: about 5 to 10 MB per thousand
  edits, low hundreds of MB at worst in 14 days of heavy use. `history status` prints the size.
- Latency (measured, above): about 250 ms per hook launch, so about 0.5 s per edit with pre+post,
  serial, in every agent at every depth. That is the real price. A model turn takes seconds, so I
  judge it acceptable; the one-hook variant (2.2) halves it.

### 2.6 Claude Code checkpoints (`/rewind`) do not substitute

Per conversation; it restores by conversation point, not by ownership, so it writes over what other
sessions did to those files since; no Bash coverage; interactive, with no record a later session or the
engine can read. All unverified: no `~/.claude/file-history` exists on this machine (sessions here start
as `sdk-cli`), so there was nothing to inspect. Fine for an owner alone at the keyboard; no base for US-13.

## 3. Effort, and order

| Piece | Size (rough) | When |
|---|---|---|
| Probe spike, 2.3 (a) to (e) and the `tool_response` question | half a session, no code kept | first |
| Hook: `history` module, launcher mode, `hooks.json` matcher, object store, log; tests with sabotage | ~150 lines + ~200 of tests; one task | second |
| `harness_session` in `session.start`; start/close `sweep` lines | ~40 lines + tests; same task or next | second |
| `history show <key>` (clean / mixed / gone / unattributed, restore steps), `history status` | ~200 lines + tests; one task | third |
| Retention in `hk run start` | ~25 lines + tests | third |
| Runbook: § Rollback step 1, 2, 4 read the report; manual-mode fallback (read the JSONL by hand, `python -c` to inflate an object) | prose + `tests/test_rollback_recipe.py` | third |
| Commit-time warning (H2) | ~40 lines | defer |
| Reverse 3-way applied by the engine, `history undo`, Bash sweep, other harnesses' hooks | — | defer, on evidence from the drill |

Three tasks of ordinary size after the probe. Capture ships before the read path on purpose: a log
that exists can be read by hand on the day it is needed; a reader with no log is worth nothing.

## 4. What changes in the earlier ranked tasks

1. **Drill: stays first, grows one arm.** Run it once now for the committed half and amendments a to
   d; re-run its uncommitted arm (shared file interleaved, created file, crash after step 4) once the
   hook exists. DEC-322's un-defer trigger stays "the drill has run".
2. **Amendments a, b, d: unchanged.** **c is reworded:** uncommitted work is undone only where the
   local history shows the file `clean`; `mixed` is offered as a reverse 3-way and otherwise left;
   unattributed is left and listed. Until the hook ships, c stands as written before.
3. **Manifest hook: replaced by this design.** Its reduced pre-image rule ("record only that the file
   equals HEAD") is dropped: always storing the bytes is simpler and is what makes `mixed` mergeable.
   "Start HEAD in `session.start`" stays, beside `harness_session`.
4. **CE-215: still SOMEDAY**, now depending on the history tasks; much of its hard half becomes
   `history show`. H12 is closed by the store's location; H3 by `CLAUDE_CODE_SESSION_ID`, pending probe (b).

## Open calls

1. **Build it at all, or stop at "left and listed"?** Options: build (three tasks, 0.5 s per edit
   for good); or amendment c alone (free, safe, undoes nothing uncommitted). I recommend build.
2. **Retention N days** (I suggest 14) and whether a size cap also applies.
3. **Half a second per edit in every agent**: acceptable, or wait for the one-hook probe before shipping?
4. **Kit or this repo only?** The hook lives in the plugin, so every adopted repo pays the latency
   and the disk; options: on by default, or a `[history]` switch in `context.toml`, off by default.
5. **Deleting a file the session created** during undo: with the bytes kept, may the agent do it on
   the plan's approval, or does each deletion stay a separate owner call (P8)?
6. **Store**: own folder (my call, 2.1) or git's object DB, if the owner prefers free cleanup over
   control of it; the swap is small either way.

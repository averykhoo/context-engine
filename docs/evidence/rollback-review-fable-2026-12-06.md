FROZEN: fable review of rollback and close (ASK-59, DEC-322, DEC-323), session 2026-12-06e. Reasoned from the texts; nothing was run.

# ASK-59: adversarial review of rollback and close (DEC-322, DEC-323)

Reader: claude-fable-5-2, session 2026-12-06e, 2026-12-06. Read-only; nothing run but greps.
Read: FRAMEWORK §6.13; procedures.md § Rollback and close; DEC-322; DEC-323; US-13; CE-215;
ASK-59; tests/test_rollback_recipe.py; plugin/hooks/hooks.json; src/context_engine/hook.py.

## Verdict

- **DEC-323: accept its seven calls, with one amendment** (four additions, below). The git half is
  sound and conservative: no history rewrite, by path, index untouched, overlap is left not forced.
  I found no case where its *committed-work* rules destroy another writer's committed work.
- **DEC-322: amend, do not accept as written.** Deferring the full `session rollback` operation is
  right. Its un-defer trigger ("the first rollback done by hand") is wrong: it makes the first
  real rollback, of real work, the first test of a procedure that discards work. That is P7
  backwards. Replace the trigger with a drill (task 1 below).
- **The real hole is uncommitted work**, as the coordinator saw. The runbook's answer ("from your
  own transcript") does not hold, and steps 2 and 4 can destroy another session's uncommitted
  edits with no undo. Proposals (1) and (2) are the right direction but have three defects as
  stated (H1, H2, H3) and (2) and (4) are partly overbuilt.

## 1. Holes

Severity: HIGH = can lose another writer's work or leave the tree in a state nobody can
attribute; MED = wrong or incoherent result, recoverable; LOW = cosmetic or reported anyway.

| # | Case | Sev | Fix |
|---|---|---|---|
| H1 | **Interleaved writes, one file.** A edits f (S1), B edits f, A edits f again with Edit (S2 contains B's change). Proposal (2)'s test "file still equals what the session wrote" passes, the pre-image is restored, B's edit is gone, uncommitted, nowhere in git. | HIGH | The hook compares the file's hash **before each write** with the hash it recorded after the session's last write. Different: a foreign write intervened; mark the file `mixed` in the manifest, for good. `mixed` is never restored: left and reported. |
| H2 | **Commit by path sweeps B's uncommitted hunks into A's commit.** `commit <path>` takes the whole file, so B's hunks get A's trailer. §6.13 "restored" then sees only A's commits on the file and restores it to `<first>^`: B's hunks removed, by a rule that claims to prove ownership. Today's design, not only the proposal. | HIGH | Same `mixed` flag: a file `mixed` at commit time is "reverted by hunk" at best, never "restored". Until the manifest exists, the runbook should say: a file another live session may have edited is **left**, not restored (see amendment c). |
| H3 | **The hook has no CE session key.** `hook.py` reads the event from stdin and "writes nothing"; `CE_SESSION` is set per Bash command, and a hook is not a Bash command. Proposal (1) "logging path + session key" cannot be built as stated. | HIGH (for the proposal) | Key the manifest on the harness's `session_id` from the hook event, and record the harness id to CE key mapping once (at `session start`, or the rollback plan names the harness ids). Needs a probe: does a subagent's hook event carry the parent's `session_id`? Open call 1. |
| H4 | **"From your own transcript" fails** after compaction, for subagents' edits (their transcripts are separate files), and wholly for a closed session rolled back by a `--follows` session, which has no transcript of it at all (§6.13 Scope allows exactly that). | HIGH | The manifest (1) is the fix; it is the proposal's strongest justification. Until built: a follow-up session rolls back **committed work only**, and says so. |
| H5 | **Check-then-restore race.** Step 2 checks `git diff --quiet HEAD -- <path>`; the owner reads the plan (minutes); step 4 restores. B edits in between; `git restore --worktree` overwrites it. | HIGH | Re-run the per-file check immediately before each restore, and hash-compare. By hand: one line in step 4. In the operation: under the lock (other sessions' hand edits do not take the lock, so the hash check is still needed). |
| H6 | **Crash or red gate mid-rollback.** After step 4 and before step 6 the tree holds uncommitted reversals with no mark at all; step 3's record ops are already logged. A retry re-classifies those files as "has uncommitted change", and re-runs comments and reopens. A gate red for another session's reason (shared tree) blocks step 6 indefinitely in that state. | HIGH | Before the first undo: write the plan to a file with a done-mark per step, and `baton add` "rollback of <key> in progress, plan at <path>" (`baton done` at close). Both exist today. Retry reads the plan, never re-derives it. |
| H7 | **Records are undone before the files are known to go.** Step 3 reopens a task; step 5 then moves its files to **left**. The board says rolled back, the code is all still there. | MED | Order: files (4), gate (5), then records (3) from the final classes. A task whose files were all left is not reopened. |
| H8 | **Path is the unit; a change is not.** One file of a three-file change is left (overlap), two are restored: a half-feature. Step 5's gate catches only what tests cover, and "puts that file back" does not say which of N files broke it. | MED | The unit is the commit: if any file of a session commit is left, the default is to leave the whole commit and put the choice to the owner in the plan. On a red gate, put back everything restored from the failing commit, not one file. |
| H9 | **Bash-made changes** (`sed -i`, redirects, formatters, generators, `git mv`, `rm`, NotebookEdit, MCP writes) never reach a Write/Edit hook. | MED | Do not chase them with a Bash before/after diff: in a shared tree that window attributes B's edits to A. Rule instead: the manifest is a lower bound; anything dirty or untracked that no manifest names is **unattributed**: left, listed in the plan, the owner's call. Add NotebookEdit to the matcher. |
| H10 | **Renames.** The per-path queries do not follow renames. A renames a to b, B then edits b: b's creation patch does not reverse (left), a is restored: both exist. | MED | Plan from `git diff -M --name-status <c>^ <c>`; a rename pair is one unit (H8), left together. |
| H11 | **Pushed work.** "Nothing pushed is rewritten" is right, but the plan does not say which undone commits are pushed, tagged or released, and after step 6 the remote still holds the work until a push the owner must grant. A released version cannot be rolled back at all. | MED | The plan marks each commit `local / pushed / in tag <t>`; the close digest says "remote still carries <shas> until pushed"; a released commit is out of scope: next patch version (release.md). |
| H12 | **Pre-images under `.scratch/`** are what the standing `.scratch/` sweep rule calls DERIVABLE ("copy of a tracked file, .orig backup": delete). Another session's sweep deletes the only undo. | MED | Keep them under `.context/` (ignored, engine-owned: it already holds `gate/` and `engine.lock`), not `.scratch/`. |
| H13 | **Inbound references to an undone record.** B's task has `deps` on A's task, or B's code or decision cites A's decision now REJECTED. | LOW | Tasks already stay open (DEC-323.5). The plan lists inbound references to each record it will reject or retire; no auto-action. |
| H14 | **Outside the tree:** gate results in `.context/gate`, conda envs, containers, CI runs, issues. Never mentioned. | LOW | One sentence in §6.13: rollback covers the repo's tracked files and records; it lists, and does not undo, what the session did outside them. |
| H15 | A file A deleted that was untracked (often B's scratch) cannot be put back. | LOW | The plan reports it; nothing else is possible. |

Checked and found sound: two sessions' **committed** changes to one file (hunk revert, `--check`
first, refused whole on overlap: `tests/test_rollback_recipe.py::test_an_overlapping_hunk_is_refused_and_the_file_is_left_untouched`);
another writer's staged index (`::test_a_restore_by_path_leaves_the_index_as_other_writers_staged_it`);
a commit that only mentions the key (`::test_the_trailer_finds_only_the_sessions_own_commits`);
a record another session edited since ("a field another session wrote since stays theirs").
Not covered by any test: every uncommitted case, and the record half (step 3) end to end.

## 2. Proposals (1) to (4)

1. **Manifest by hook: right, and the one piece worth building.** It is the only source that
   survives compaction, subagents and a closed session (H4). Fix H3 (the key), record a hash
   after each write and compare before the next (H1, H2), match Write, Edit and NotebookEdit, and
   treat it as a lower bound (H9). It must never block a tool call (exit 0 always, as
   `hook.py` already promises) and must cost little: it runs on every edit of every agent.
2. **Pre-image copies: right idea, overbuilt as stated, and it needs a PreToolUse hook**, which
   proposal (1)'s PostToolUse cannot give. Simpler: before the session's first write to a file,
   if the file equals HEAD's blob, record only that fact (git already holds the pre-image); copy
   the bytes only when the file is dirty or untracked, which is the case git cannot restore.
   That is a small fraction of files. Store under `.context/` (H12). "Restore only when the file
   still equals what the session wrote, else leave and report" is the right rule once H1 is fixed.
3. **HEAD at session start: cheap, keep it, rename it.** It bounds the log query and lets the
   plan say "N commits by others since". It is not a "known-good point": the gate may have been
   red there, and in a shared tree nothing may be reset to it. Calling it known-good invites
   exactly the `reset` §6.13 forbids. Per-file `<first>^` stays the restore base. Put it in the
   `session.start` op line (which today carries only `fields: ["kind"]`).
4. **Scratch cleanup: drop it from rollback.** A rollback undoes tracked state; `.scratch/` is
   ignored, harmless to other writers, and holds the evidence of why the work was rolled back.
   Deleting untracked files is the owner's call anyway (P8). Leave `.scratch/` to the existing
   sweep rule; the rollback plan may list the session's scratch files, and removes none.

**Simpler than all four, and already in the spec:** FRAMEWORK §5.5 recommends a worktree for
building, and §6.13 says a worktree session rolls back in its worktree before the merge, which is
"delete the branch". And DEC-22's "commit whenever progress is made" keeps the uncommitted set
small, where the trailer already marks ownership. US-13 asks for the shared directory, so these
do not answer it, but they bound how much the manifest must carry: it protects the gap between
commits, not the whole session.

## 3. Recommendation

**DEC-323: ACCEPT, then amend** (`record amend`; FRAMEWORK §6.13 and the runbook change in place):
- a. Order: files, gate, then records (H7). The unit is the commit; a partly-left commit is left
  whole by default (H8, H10).
- b. Before the first undo, the plan is written to a file and a baton names it (H6); each restore
  re-checks its file first (H5).
- c. Uncommitted work is undone only where ownership is shown (the manifest, once built; until
  then, the session's own live transcript and never for a closed session). Everything else dirty
  is **left** and listed. Replaces step 4's "back to HEAD where the whole difference is yours".
- d. The plan marks pushed, tagged and released commits, and what lies outside the tree (H11, H14).

**DEC-322: AMEND.** Keep: the operation is deferred to CE-215; no `kind: rollback`; no contract
change. Change the un-defer trigger to: the drill below has run and its findings are in the
runbook, or the owner asks. Add: CE-215 depends on the manifest task.

**New tasks, ranked:**
1. **Rollback drill** (small, first): run the runbook end to end in a throwaway clone with two
   sessions, covering a shared file, a created file, a rename, a record of each undone kind, and a
   crash after step 4. Its findings amend the runbook. Nothing else here is believed until then.
2. **Runbook and §6.13 amendments a to d** (prose and `tests/test_rollback_recipe.py`; no engine code).
3. **Edit manifest hook** (proposal 1 with H1, H3, H9 fixed; proposal 2 in its reduced form;
   start HEAD in `session.start`). Engine and plugin code; sabotage each rule.
4. CE-215 stays SOMEDAY, after 1 to 3.

## Open calls

1. **How the hook learns the session** (H3). Options: (a) key the manifest on the harness
   `session_id`, map to the CE key at `session start`: clean, needs a probe of what a subagent's
   hook event carries; (b) parse `CE_SESSION=<key>` out of Bash tool input: no probe, fragile,
   wrong when a session runs another's key; (c) no hook, the agent calls an engine op after each
   edit: relies on every agent remembering, which is the failure the manifest exists to remove.
   I lean (a); the probe decides.
2. **Does the owner want uncommitted undo at all?** Amendment c without the manifest ("left and
   listed") already meets US-13's "won't break other users": it never touches what it cannot
   prove. The manifest buys convenience, at a hook on every edit. The owner's call; the drill
   will show how often the uncommitted set is non-empty at rollback time.

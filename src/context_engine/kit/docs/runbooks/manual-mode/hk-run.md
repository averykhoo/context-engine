LIVING. One part of [manual-mode.md](../manual-mode.md), generated from this directory: edit here, never there. Read [common.md](common.md) and [about-hk.md](about-hk.md) first.

### context-engine hk run

`context-engine hk run start` after `session start`, and `hk run close` before `session close`,
which runs it itself, first, unless given `--no-housekeeping` (MCP `hk_run(phase, check,
anyway)`; `--check` lists the plan and writes nothing; `--anyway` runs a plan bigger than
`[housekeeping] max_writes`, on the owner's word, step 5). By hand, do the rows of
procedures.md § Housekeeping in order:

1. **start:** § context-engine session abandon with `--stale`, § context-engine hk stamp, § context-engine
   hk comment with `--scan`, then list the records added with no op line. `git diff --name-only
   --diff-filter=A <base> <start head> -- <record directories>` gives the files (`<base>` is the start
   head of the session before yours), and `git diff <base> <start head> -- <criteria file>` the rows;
   each id that no `new`, `import` or `criterion.new` line of the op log carries gets its line by hand
   (§ The op log line), with the session that wrote it.
2. **close:** § context-engine baton expire, then § context-engine hk close with `--scan`, then,
   in each directory that `init` made with a `.gitkeep` (§ context-engine init, step 5), delete
   that file when it is empty and committed and `git ls-tree -r --name-only HEAD -- <dir>` names
   another file that is still there.
3. Each write as its own section says: the actor is yours, or `process:housekeep`; every line is
   `"mechanical": true` but an abandon's. When the run abandoned or closed anything (milestones),
   commit all its writes in one commit by path at the end; otherwise they go with your next commit.
4. List every operation you did, one line each, then the rows `hk run` leaves that are owed now,
   which you do next (no line when none is): at start, foreign commits (`hk reconcile`, then
   procedures § Reconciling foreign commits) and, when a pause record is open, resuming one whose
   paths are all committed; at close, `record stamp` for any append-only record with no `body_sha`.
   The other rows of § Housekeeping are not listed: check them yourself where the repo has them.
5. Count them (G-W10): the operations, and the op log lines the run added (`wc -l` on the op log
   before and after). Where `[housekeeping] max_writes` is set and the plan has more operations,
   stop before the first write and ask the owner; go on only on the owner's word.

**Why:** housekeeping that is a row in a table is forgotten; one call per procedure point does every
tier-0 row in order, and its reply is the operation list the digest needs. The SessionStart hook
holds no key, so it only shows what is owed (orient's `Housekeeping owed` part); the session runs
this, and the gate only checks through lint. The plan and the run are one code path, so `--check`
lists what the run then does.

# How the record engine carries out the framework

LIVING. This is the engine's side of the rules in `docs/framework/FRAMEWORK.md`: how the engine
does what the framework requires, where that is more than the framework needs a user to know.
The rule itself is in FRAMEWORK (cited by section here); every step done by hand is
`docs/runbooks/manual-mode.md`; why a rule is as it is lives in its decision or task. Moved here
from FRAMEWORK.md when it was cut to what a user needs (CE-93, DEC-49); the text before that is
`docs/framework/FRAMEWORK-v0.5-2026-10-23.md`.

## Commits (FRAMEWORK §5.5 rule 4)

The code is `src/context_engine/commit.py`; `commit.py::commit` makes every commit, the engine's
own and the session's (`context-engine commit`).

**Why milestones, not every write** (DEC-36, CE-55): a commit per write grew history by a commit
per board edit and cost every write a git process under the engine lock, for writes that cost
little to lose. What a milestone commits is what is costly to lose or must be at HEAD now.

**Why owner words wait** (CE-363, narrowing DEC-36): one commit for each made about a third of all
commits. Their op lines carry `waits` (`store.py::Store.waiting`), and four things take them: the
session's next commit (`commit.py::select`), the plugin's hook at the end of a turn
(`hook.py::turn_end`), any engine write once the oldest is `store.py::WAIT_MAX` old, and `session
start`. The last three are `store.py::Store.flush_waiting`: one commit for each session and lane, under
its own key, so words are never committed under another's name. Lint and the gate check only what a
commit's paths bring, so a waiting record they would fail does not refuse the session's commit of paths; one whose
frontmatter does not parse does, since the commit carries it. A record file deleted by hand is never
deleted at HEAD by a commit nobody told to, a close or a pause included (`commit.py::_choose`): its lines, and what
cannot go in without it, wait, and the reply and orient (`working.py::Engine.gone_lines`) give the remedy. A pause's own record goes in
whatever it cites, since one left uncommitted can be lost. A removal cannot be the remedy, since the op line stands and
G-W7 fails without its file. Nor can a second `record amend`: the first line stands too, and G-D10 wants an entry for each. So
the reply says of each lost line whether to run its operation again (`commit.py::AGAIN`) or to put its change back by hand. A commit also takes the
new records its records cite (`commit.py::_needs`), or a clean checkout of it fails G-D3. The hook commits
in the project and in the linked worktree of it the turn ended in (`hook.py::checkouts`), never in another
repository, which may pin another engine.

**Why the session's own lines, not every uncommitted line** (CE-125, which replaced CE-45's
sweep as the default): the commit is derived from the op log against HEAD, not from what this
process remembers, so every write of this session still uncommitted goes in. Taking every other
session's lines too, as CE-45 did, committed one live session's half-done work under another's
name, and put a dead session's lines into the next session's first commit unasked (the adhoc
trial's feedback). Which other lines still go in, and why:
- a line naming a file the commit carries: that file holds its write, and G-W7 fails at HEAD
  without the line (until CE-185 a stored decision index carried every decision's line too; no
  index is stored now);
- a line that does not parse: it names no session.

The message and reply name whose lines those were (`including op lines that <key> left
uncommitted`); lines left out are named in the reply (`left uncommitted: <n> op lines of
<key>`). `--sweep` takes every line, for a session the owner or housekeeping knows is dead.

**Why a milestone takes only its own call's lines** (CE-343, DEC-460): it used to take every line of
its lane, so one task's close committed another agent's criterion flip or half-made task. It now takes
its call's lines, the session's that wait, and any line on the same files (`commit.py::select`, `only`);
the session's close, a pause and `commit` with no paths still take all of the session's.

**The partial op log** (`commit.py::_commit_partial`): when lines stay out, the op log at HEAD
is HEAD's own lines plus the lines taken, in working order. The commit builds it in a temporary
index (`GIT_INDEX_FILE`: HEAD's tree, the paths as they are in the tree, that op log as a blob),
runs `git commit` on that index, so hooks run, then sets the real index's entries for those paths
to what was committed, as `git commit --only` does. The working op log is never rewritten. The
order on disk and at HEAD can differ while lines stay out; once none does, a commit carries the
working file whole and the two converge. Before the first commit every line goes in: there is no
op log at HEAD to build on.

**Another commit meanwhile** (CE-364): a plain `git commit` does not take the engine lock, so one can
land while a partial commit is being made, its hooks included. Ours was built on the HEAD before it
and would undo it, so the engine refuses (`not committed: another commit landed while ...`; run it
again), taking ours back by compare-and-swap if it had already landed. When yet another commit is on
top by then, ours stays and the reply's WARNING names the paths it undid. A `git merge` begun in the
same moment is ended by ours without its content: ours stays, and a WARNING names the commits git now
counts as merged and the commands that bring the content back. A cherry-pick or revert is looked for
again just before git commits, and refused; one begun later is ended by ours, and a WARNING names the
conflicts it left in the index. It is never restored; one that left no conflict is not seen (CE-372).

**The limit:** the other way round is not closed. Until the real index is reset, just after our commit
lands, it holds our paths as they were; a plain `git commit` (after `git add`) that reads it by then
undoes our commit, and only one that lands before the engine's last look at HEAD is named in a
WARNING. `orient` names one that lands later (`commit.py::undone`). It reads the state, with no lock
and no stored mark: a stale commit never touches the tree, so the tree still holds exactly what it
replaced, while a revert leaves the tree equal to HEAD; so the name goes once the work is committed
again. So in a shared tree commit with `git commit -o <paths>` or `context-engine commit`, never a
plain `git commit`. `git commit --only` needs none of this: git builds it on the
HEAD it lands on. But git lets it end a revert (it refuses in a cherry-pick itself), so the same look is
taken just before it, and a revert begun later is named by the conflicts left in files the commit did not
carry; one whose only conflict is in a file it carried is not seen (CE-383).

**By path, under the lock:** `git commit --only` on those paths leaves what another session
staged or left untracked exactly as it was, and a `git add` of a new file is taken back if the
commit fails. The lock is held from an operation's first write to its commit, so no other write
lands between them and the commit never reads a half-finished operation. A slow hook holds the
lock for as long as it runs, so another session's write can time out on the lock meanwhile; it
refuses before it writes anything.

**Nothing changes unasked** (`commit.py::_unasked`, CE-355): `git commit --only` and the partial commit read each
file again from the working tree, so before anything is staged the engine records the paths in a temporary
index made from HEAD and compares it with the real one, which it only reads. It refuses the whole commit, naming
every path, when a file not edited since it was staged would get another blob or mode (an edited one too, where
git does not read the mode from the disk), or when line-ending
conversion would change a binary (git's own test for one). After a milestone's write that is a
`not committed: ...` reply like any other. When git cannot finish the check it refuses too.

**When it cannot commit**, the write stands and the reply says `not committed: <why>`, naming
the by-hand commit: a merge, rebase, cherry-pick, revert or bisect in progress; a detached HEAD;
`GIT_DIR`, `GIT_INDEX_FILE` or a similar variable set (inside a git hook, where a commit would go
to that repo or index; `commit.py::GIT_ENV` lists them); `context.toml` not tracked by the
enclosing repo (a target inside an unrelated repo, or a new repo before its kit is committed);
the op log gitignored, or missing lines HEAD has; a record it would carry whose frontmatter does
not parse (a hand edit in progress, which it would commit as it stands); a file git would change unasked (above); another commit landing during a partial commit (above); a refusing hook; git
refusing the repo; a `.git` directory present but no git executable. Only a target in no git
work tree at all commits nothing and says nothing (the session's own `commit` refuses there). A
named file that git ignores is left out, and the reply names it.

**A refusal after a write:** a milestone that refuses after a write commits that write too,
since the op log at HEAD must not lag the files it names, and the refusal says what became of
it; a close's `Closes:` is added only once its write is made, so a refused close never claims the
item closed. A write that is not a milestone stays uncommitted until the next commit, refused or
not. An operation that fails with an error other than a refusal can leave a partial change,
which the next commit carries as it stands, named nowhere: lint then reports what is wrong with
it.

**Older config:** `[engine] commit = true` reads as `"milestones"` and `false` as `"off"` (CE-45's
spelling).

**`init`** writes the kit's files, not records: it logs nothing and commits nothing, and the
session commits what it wrote.

## Pre-write lint of the banner and the ledger entry (FRAMEWORK §5.5 rule 2)

`banner.set` runs lint's own G-D1, G-D5 and G-D8 functions on the note as it would be, and
refuses a failure the stored note does not already have, naming the guard's remedy; a session
close or pause checks its ledger entry the same way (CE-63).

## The engine lock (FRAMEWORK §5.5 rule 5)

One file lock per working tree (`lock.py::FileLock`, at `[engine] lockfile`, under the untracked
`.context/`, so a `git worktree` has its own); rule 5 keys locks on the working tree and
results on the tree hash (DEC-382, CE-135).
`[engine] lock_timeout` is how long the lock may stay with one holder before a
waiting write is refused, not how long a caller may wait: each holder writes a fresh token, and a
waiter that sees it change restarts its deadline (CE-87).

**Push checks and detached runs (CE-279, US-29).** `gate.py::PushCheck` (`[gate.push.<name>]`) is a
check of the commit, not the tree: `gate.py::_run_push` resolves `HEAD` once, refuses while the `require`
scope has an uncommitted change (`gate.py::_dirty`), runs the local gate unless a green run covers it
(`_local_covered`; `--fresh`: always), then each check with `{rev}` set to that sha, one lock hold for all.
Its row has `kind: push`, `commit`, and `scopes: {}`, so `covering`, `part_covering` and `check_commit` can
never count it. It also carries `content: {<require>: <id>}`, taken by `gate.py::_head_content` right before the
check and only while HEAD is the sha and the scope is clean (else `{}`), so `push_covering` matches a row on its
commit or on the same `require` content (the newest such row decides): a records-only commit after a passed run is
covered, a code change is not (CE-300, DEC-418). `gate status --require <scope>+push` (`push_covering`) reads it. A parts gate is
not a place for it: parts exclude readers, and a part's row is keyed on tree ids the check never tested.
`gate run --detach` (`gate_detach.py::spawn`) starts the same command as a child (`--run-id`): no console,
own process group, `CREATE_BREAKAWAY_FROM_JOB` where the job allows (spike/ce-279-detach/FINDINGS.md). The
child takes the lock, writes `detached/<id>.json` (`running`, then `finished` with its exit and reply, or
`refused`), and every row it appends carries `run`. `gate_detach.py::classify` calls a `running` file
whose process is gone, or no longer named in the lock's holder line, abandoned. Nothing in coverage reads
those files: green comes only from rows, written only when a command ends, so a killed run reads no green.
`gate_detach.py::alive` never uses `os.kill(pid, 0)` on Windows (it terminates).

**The gate-run lock (G-V3, CE-135).** `gate.py::run` holds `lock.py::RunLock` on `run.lock` in the
run ledger's directory (default `.context/gate/run.lock`: gitignored, and skipped by
`gate.py::listing`, so in no scope id) from the first command to the last row; every part of
`[gate.parts]` runs under the one hold, and `--stale` plans under it. It never waits: a gate run
lasts minutes, far past `lock_timeout`, and a waiting command can be killed by the harness with no
row. A second run in the same working tree is refused at once with the holder's line (session,
actor, pid, start, what runs), and writes no row and no log; `gate status`, `commit`'s check and
orient read and take no lock. It is the OS's byte lock, so a holder that dies frees it with no
staleness rule. The key is the working tree (each checkout has its own ledger directory), as FRAMEWORK §5.5 rule 5
says (DEC-382); the content id keys results. A gate run started outside the engine takes no lock. Background agents:
the engine runs none. `hk run` is one batch under the engine lock (pinned by
`test_housekeeping.py::test_hk_run_holds_the_engine_lock_across_every_step`), and tier-1 agents
write only through locked operations. The background check pass (§6.1) is deferred, and a lock for its agents with it.

## Foreign-commit ranges (FRAMEWORK §6.10 item 2)

`ledger.py::foreign_commits` computes the list. A start head no longer in HEAD's history
(rebased away) is dropped, and a session whose own start head is dropped reconciles up to HEAD.
Two cases can then report a commit twice, though none is skipped: a session's own start head
rebased away (its range and the next one's overlap), and a merged side branch (a start head on
the branch is not on the first-parent line the next baseline is taken from); the `kind: foreign`
entry, once written, keeps a named commit out. Before any earlier entry records a start head,
the baseline is the newest commit touching the ledger that this session did not make; at that
switch-over a foreign commit can be skipped once, the bug the start heads remove (CE-65). A
session that records its start head and dies before reconciling leaves its range unreconciled.

## The MCP server (FRAMEWORK §8.0.2)

Each MCP tool and its CLI subcommand look the operation up in `ops.py::OPS` and call the same
function. Whether a `/clear` leaves the server process running is UNVERIFIED: it cannot be
tested headless (the spike findings record it), so a session begins with `session.start`, never
with the process.

## The run ledger's ids (FRAMEWORK §8.5 G-V1)

`gate.py::scope_id` hashes a scope over the tracked and untracked, not ignored, files its globs
match. A run records each id that did not move while it ran, and counts for nothing only when
every id moved, so a concurrent write voids only the ids it touched. The commit refusal checks the
scope, not its readers: their id moves on every engine write, any session's, and a commit of a
code path does not commit what they re-check. The ledger is gitignored, or it would sit inside
the id it records.

A row's `part` says which run it is: `all` (the whole single command), `readers`, or, with
`[gate.parts]`, the part's name (`all` and `readers` are reserved, so the two never meet). A
part's row holds every scope's id, so a part keyed on every file still counts toward the code
scope. `gate.py::covered` reads a scope as covered when every part's newest PASSED or FAILED row
on its id (`gate.py::part_covering`) passed with that part's command now; `gate.py::stale_parts`
is what `gate run --stale` runs: each part not covering its own scope, or the `require` scope,
here. `gate.py::check_commit` asks only for coverage, as it does of the readers. A part's command
runs with `CE_GATE_PART` set to its name (`gate.py::PART_ENV`), so `scope_guard.py::_install` keys
the guard on that part's scope, not `require`'s: a part is fresh on its own scope's id, so its
tests may read only what that scope holds.

A targeted run (`gate run --tests`, CE-306, DEC-428) appends a row of `kind` and `part` `tests` (reserved
with `all` and `readers`). It holds the ids named in `tests`, the `require` scope's content id in `tested`
(`{}`, and `INCONSISTENT`, when it moved), and in `scopes` only the `+readers` ids that did not move, never a
scope's own name: so `gate.py::covering`, `gate.py::covered`, `gate.py::_local_covered` and `--require <scope>`
never see it, and it can neither close nor push. `gate.py::tests_covering` reads the newest PASSED or FAILED
tests row on the current id with the command now; `gate.py::check_commit` takes it for a code path when its ids
name every changed test file the commit carries (`gate.py::_unnamed`). It is keyed on the whole `require` scope, as a whole run is, so one run serves one commit per task until any
code file changes. The engine checks only that changed test files are named; which tests cover a `src` change
stays the agent's call (the verifier, the close's and the push's whole gate are the backstop).

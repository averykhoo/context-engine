# Framework release notes

LIVING. What changed in the framework, version by version, for a repo that has adopted it: read
the notes from your pinned version on before moving the engine's pin (FRAMEWORK §8.0, upgrade
procedure). Each line says what changed, the FRAMEWORK section that now holds the rule, and the
decision (`DEC-n`) or, where no decision was recorded, the engine task (`CE-n`) that says why;
both are in this repo (`context-engine why <id>`, `context-engine task show <id>`). Newest
first. A heading of the form `<version>-beta, from <date>` names a version whose contract may still
change under it, `<version>, frozen <date>` one that cannot (plain `0.7` before the beta label was
never frozen). A version's notes are added on top; an earlier version's notes are not rewritten, but for
their upgrade stamps. Each upgrade step opens `**Upgrade (at <sha>):**`: `<sha>` is the engine
commit the step is needed from (the newest, where it answers several). A pin that contains it
(`git merge-base --is-ancestor <sha> <pin>` exits 0, in a clone of the engine) is past the step.
Select steps by that, never by a section's date: a section's date is when it opened, and lines
landed in it later. Build status is not here: it is on the board, and `context-engine coverage` prints it for each
component, procedure, guard and operation.

## 0.7-beta, from 2026-12-23: the contract changes

- **Every repo's gate should leave records and prose out (strongly recommended, no guard).** A docs edit, a task or a
  close needs `context-engine lint` alone, never the repo's own typecheck, linter or tests. If `[gate] require` names a
  scope holding every file (`all`), or is empty, set `require = "code"` and a `[gate.scopes.code]` whose `exclude` lists
  the records and the prose neither a test nor the gate command reads (kit README § 4, "Whatever the pin"). Tests
  that do read them go in `readers` and still run. The whole gate before a push is unchanged. FRAMEWORK §8.5; DEC-532, CE-410.
- **The ban on agent amendments to the owner's decisions can start at your upgrade.** G-D10 failed an agent's amendment
  logged from the engine's own cutoff, 2026-12-09, so one an older engine allowed on or after that day was red with
  nothing to clear it. `[guards] agent_amend_from` now gives this repo's later day, by the op line's date; a malformed
  day, or one before that cutoff, is refused, and one after today is red. `record amend` still refuses a new one.
  FRAMEWORK §8.3; CE-405.
  **Upgrade (at 971356eb):** where an older engine allowed such amendments and lint is now red on them, set `[guards]
  agent_amend_from` to the day the new engine takes over there; an older engine refuses the key, so move every machine
  on the repo together. An amendment logged on that day itself stays red; if there is one, set the next day once it has
  come.
- **The starter charter has `## Next milestone` and a `Last rerank:` line.** A new repo can rerank with no section
  made by hand, and orient asks for the milestone's placeholders like the charter's others. **A charter you already
  have is yours: an upgrade does not touch it.** If it lacks them, add by hand a `## Next milestone` section holding
  the one milestone the board is ranked against and its exit criteria (the owner's words), then a line of its own,
  `Last rerank: never`. FRAMEWORK §3.1, §6.14; CE-401.
- **A words record takes a whole message only (no upgrade step).** `record new <words kind> --msg <id>#<n>` is now
  refused, over MCP too; give `--msg <id>`. Decisions, amendments, answers and tasks still take quotes.
  FRAMEWORK §3.2, §6.2; DEC-465, CE-401.
- **A branch is named after its task and deleted when done (strongly recommended, no guard).** `ce-123-short-name`: the task's
  id first; new work never reuses an old branch. A name the harness or CI gives stays, and a branch with commits found nowhere else goes only on the owner's word.
  FRAMEWORK §6.8, the contract's Push rule; DEC-518.
- **Orient says when the current branch is old (no upgrade step).** A `Branch` part calls out a branch whose task is
  closed or not the one the session named, or that is behind the main branch with nothing of its own, with the command;
  it lists merged branches of closed tasks. `session tasks` says the first. It only suggests. FRAMEWORK §6.8; CE-400.
- **The owner's messages are taken by id, screened, and none is missed at a close.** `msg list` lists what the owner said in
  this conversation and no record has, read from Claude Code's transcript with no copy kept. `msg screen` marks private
  details and tags quotes: the session does it when it records, and a new cheap agent, `context-engine:quoter`, can go first
  over a long message or several. `--msg <id>` on `record
  new`, `record amend`, `ask answer` and `task new` takes the words with `[left out: <label>]` where a detail stood. A message nobody
  screened is refused, and so is what looks like a key, a password or a mail address. **`session close` now refuses** while one
  is neither recorded nor named in `--settled <ids>`; where the transcript cannot be read it closes and says so. `--file` works as
  before. The clients seen marking who sent a message are the phone and desktop apps; where a client does not, the close says it found
  none. No upgrade step beyond the kit's runbooks. `[working] session_stats = false` turns this off with the counts.
  FRAMEWORK §6.2, §6.3, §6.6, §8.0.2; DEC-516, CE-397.
- **The text says what is so about a few parts nobody built.** The background check pass at session start is deferred, likely
  never built, and the session-start steps no longer mention it. Models are named by the agent types, never in
  `context.toml`. The session, not the housekeeping agent, reconciles foreign commits and ends finished pause records.
  Test-count floors and mutation testing each have a trigger you can see happen, in place of "the suite is large". A size cap on
  the ledger refuses the close that would cross it; a session start that crosses it is not refused, and from then on lint is red
  while closes still go through, so set one well above today's size and act at the headroom warning.
  Housekeeping no longer lists regenerated indexes: the engine stores none. No upgrade step. FRAMEWORK §6.1,
  §6.11, §7.1, §11.2; DEC-516, CE-395.
- **A rejected decision's link to removed code can be taken out.** `decision unlink <id> <file::symbol>` removes a `code:`
  link of a REJECTED decision once the file or symbol is gone, so a rollback no longer needs a decision to supersede it.
  It refuses a link whose code still stands, and any `code:` link of a decision that is not REJECTED; G-T3 still
  checks both, and its remedy names the command. The rollback runbook also says how a path HEAD lacks (a rename's old
  name) is put back: it is deleted. No upgrade step. FRAMEWORK §6.5, §8.2; CE-393.
- **The scope guard blames no test for Python's own directory listings (no upgrade step).** The import system lists a package's
  directory again when it has changed, and a test that only imported something could fail for it by chance.
- **Lint sees a hand edit that stops owner words counting** (only where `[guards] words` keeps them apart). G-I2 fails a
  `status` other than `stable`, or a `ruled_by`, on a words record (`record new` refuses both too), an id added to a retired story's `words`,
  and a story that kept words counting when another was retired but has since dropped them, been marked `invented` or lost its file, while
  no other standing story cites them. A `retire` op line now carries `words` and `kept`; retirements logged before this are not checked. `record retire --by owner` also names each leading id it
  ignored. No upgrade step, unless a words record carries such a line: take it out. FRAMEWORK §3.2, §8.1; CE-391.
- **A held task can carry a time.** `task set <id> --set not_before=<timestamp with offset>` on a task at HOLD: before that
  instant it neither leaves HOLD nor closes, and once it has come orient lists it until it is moved, closed or given a
  later time. Nothing moves by itself or wakes a session. `task list` and `show` print the time, and G-W5 reads the
  stored field. No upgrade step: a repo whose task kind has HOLD needs no config change. Move the engine on every
  machine of the repo together, since an older one ignores the field. FRAMEWORK §5.2, §8.4; DEC-513, CE-394.
- **A session close needs only its summary and what is owed, and records counts.** The engine writes the entry's `rows`,
  the `guards` receipt where `[gate] require` is set and the CI verdict where `[gate.ci]` is; `read:` and `banner:` leave
  the entry, and `--read` is ignored. The close's op line, and a pause's, gains a `close` object: tasks, gate, CI, commits,
  and token and fan-out counts by model. Counts only, never text, and **public where the repo is**; `[working]
  session_stats = false` turns the counts off. Older entries read as before. FRAMEWORK §6.3, §7.1; CE-392.
  **Upgrade (at 2bf25045):** move the engine on every machine of the repo together, since an older one fails lint (G-W1,
  G-W6) on a new entry; then, before the first close, set `[working] session_stats = false` if the counts must not be
  public (an older engine refuses the key), and replace the runbooks with the kit's.
- **The reader starts without `CLAUDE.md` and the contract.** Its prompt keeps the few rules any reader needs and says when
  to read both files; put any other rule a reading task needs in its brief. It needs Claude Code 2.1.271; an older one
  loads them as before. No upgrade step: the type comes with the plugin, and an upgrade replaces the copy in
  `.claude/agents/`. FRAMEWORK §6.6; DEC-510.
- **A file the engine rewrites keeps its permissions**, `.claude/settings.local.json` under `init --merge-settings`
  included. No upgrade step. DEC-509.
- **Odd commit text no longer confuses the engine.** Signatures shown by `log.showSignature` and control bytes in a
  commit's text are kept apart in foreign commits, housekeeping, closes and `upgrade --dry-run`. No upgrade step. DEC-509.
- **`init` can keep Claude Code's transcripts longer.** Claude Code deletes them after 30 days. `init --keep-transcripts
  month|year|forever` (30, 365 or 9999 days) sets that in your own `~/.claude/settings.json`, for every project on the
  machine, and never shortens it; without the flag `init` only says the setting is absent. In a repo already set up:
  `init --skip-settings --keep-transcripts year`. No upgrade step. FRAMEWORK §6.9; CE-382.
- **A pause and a rollback first stop what is still running.** The agents, workflows and programs the session started are
  stopped and seen to have stopped; a pause may leave a detached job its resume step waits for. No upgrade step.
  FRAMEWORK §6.4, §6.13; CE-379.
- **Engine feedback is posted with `gh api`.** It works in Claude cloud sessions too, where `gh issue` is refused. No
  upgrade step. FRAMEWORK §6.12; CE-274.
- **An owner's answer that is only a question id can be recorded.** Pass it with `ask answer --file`; typed as an argument
  it is still refused as a likely slip. No upgrade step. CE-385.
- **The workflow hook reads templates inside templates.** It no longer refuses a script whose `agent()` calls all name a
  type because of a quote or a parenthesis in a nested template. No upgrade step. FRAMEWORK §6.6.
- **A commit may name the model or not.** The contract says both are fine, since cloud sessions are told both to name it in
  the co-author line and never to; agents keep what the engine writes. No upgrade step. FRAMEWORK §6.10; SAID-48.
- **A cloud session installs the engine by itself.** On a repo with a `context.toml`, the plugin installs the engine at the pin
  the repo's `CLAUDE.md` names, where the machine lacks it, so no cloud environment names a repo or a ref; a setup script
  (kit README § Cloud sessions) only saves time. On a repo without `context.toml` the plugin has the agent ask once whether to
  set it up. No upgrade step; `CLAUDE.md` must hold the install line with its ref. FRAMEWORK §6.9; CE-387.
- **A task's work and its close can be one commit.** `task close <id> --paths <files>` commits them together, after
  every check of that commit has passed and before anything is written. The two-step way works as before. No upgrade
  step. FRAMEWORK §6.10; CE-375.
- **An id is never handed out again, and commits keep what records need.** A deleted record's id stays taken; a commit
  with no paths, a close and a pause also take the new records their records cite, and say which they could not; a
  commit of a record removed or renamed by hand is refused. No upgrade step. FRAMEWORK §5.5; CE-377.
- **A cherry-pick or revert begun during an engine commit is refused or named.** Seen before git commits, the commit is
  refused and the operation left as it is; one that our commit ends is named with the conflicts it left. This
  covers every engine commit. Not named: a revert begun in the instant git starts, whose only conflict is in a file the
  commit carries. No upgrade step. FRAMEWORK §5.5; CE-372, CE-383.
- **Orient names a commit that undid another's work.** When a recent commit put older versions of files back while the
  tree still holds the newer (a plain commit made from a stale index does this), `orient` names the commit, the files
  and the way back. A revert, which leaves the tree matching HEAD, is not named. No upgrade step. FRAMEWORK §5.5; CE-371.
- **The close removes the .gitkeep files `init` wrote.** `hk run close`, which `session close` runs, deletes an empty,
  committed .gitkeep once its directory holds another committed file; a directory with nothing else keeps it. No
  upgrade step. FRAMEWORK §6.11; CE-357.
- **Orient warns about line endings in a clone that converts them.** Where a gate is set and git checks this repo's text
  files out CRLF, `orient` says so and names the per-clone fix (kit README § 2a), not only `init`. Nothing is written. No
  upgrade step. FRAMEWORK §8.5; CE-318.
- **A gate command may name each clone's test interpreter.** `{test-python}` in any command under `[gate]` stands for the
  path on the one line of this clone's gitignored test-python file, beside engine-python; without one the run is refused.
  Every machine on the repo needs this engine before the word is used (an older one fails to start the command, never a
  false green). No upgrade step. FRAMEWORK §8.5; CE-316.
- **`file::symbol` in a board item (no upgrade step).** Lint no longer reads a board item's `## Log` for links or
  `file::symbol`, and skips one marked ` (new)`; `task new` and `task section` refuse one lint would fail, judged only
  by what the write adds, where `[guards] links` lists the board. FRAMEWORK §8.3; CE-307.
- **G-D3 reads every section citation on a line (no contract change).** A second `<id> § <section>` on a line was
  never checked; now it is, when written and in an editable record. An append-only record at rest keeps the first only.
  FRAMEWORK §8.3; CE-248.
  **Upgrade (at 841f2a0a):** run `context-engine lint`, and fix a second citation it now fails on a line of a task, a
  question or another editable record. An engine from 841f2a0a until 469e1aaf also refuses some corrections beside a second
  citation that a stamped record already held: use 469e1aaf or later.
- **Open items that cite a changed decision are named (no upgrade step).** `record amend` on a decision and `decision
  supersede` end with the open board items citing it, and `task show` names a cited decision superseded since. Neither
  refuses. FRAMEWORK §6.5; CE-245.
- **`plan check` closes two gaps in ` (new)` (no upgrade step).** A new path no longer exempts a `file::symbol` cited
  by a bare name the repo already has, and a path differing only in case from an existing one is not new on any
  platform. FRAMEWORK §6.6; CE-236.
- **`hk run start` lists records added with no op line (no contract change, no upgrade step).** A record file or
  criterion row added in the session's commit range that no `new`, `import` or `criterion.new` line creates is listed
  as not done, once, by the session that reconciles that range. It writes nothing. FRAMEWORK §6.11; CE-234.
- **A `manual` criterion needs an open board item (no contract change).** New guard G-T8 fails a `manual` row no open
  item names, and `criterion new` and `criterion set` refuse the status until one does. FRAMEWORK §8.2; CE-206.
  **Upgrade (at ab278d03):** run `context-engine lint`, then file one task naming each `manual` criterion G-T8 fails.
- **Owner words and decisions wait for the next commit, instead of making one each.** Under
  `[engine] commit = "milestones"` a story, a decision or an answered question stays uncommitted, and its reply says so.
  Whichever comes first commits it: any commit of its session and lane, the plugin's hook at the end of the turn,
  `session start`, or an engine write once the oldest has waited 30 minutes, each session's words under its own key. A
  hand `git checkout`, `reset` or `clean` before then loses them. `orient` names what waits. FRAMEWORK §5.5; DEC-481, CE-363.
  **Upgrade (at cda4d290):** replace the contract and runbooks with the kit's; `context.toml` does not change. Without the
  plugin, end a turn that recorded owner words with `context-engine commit -m "<what>"`. Sessions that share a checkout
  should run the same engine. A repo that wants a commit per write sets `commit = "every-write"`.
- **No commit deletes a record nobody named (no upgrade step).** When a record's file was deleted by hand, every
  commit the engine makes, a session's close, a pause and `commit = "every-write"` included, leaves its op lines and what
  needs it waiting and commits the rest. The reply and `orient` name the file and how to bring it back: HEAD's copy, then,
  for each lost line, the operation again or its change typed back by hand. An amendment is typed back, never amended
  twice, or G-D10 stays red. Only a commit given the file's own path takes its removal. FRAMEWORK §5.5; CE-363.
- **The plugin commits waiting owner words when a turn ends.** Its `Stop`, `StopFailure` and `Interrupt` hooks do nothing
  when none waits and never block. When a commit failed, `Stop` tells the user; Claude Code drops what the other two
  say. FRAMEWORK §6.9; DEC-481, CE-363.
  **Upgrade (at a137e4cc):** update the plugin and restart Claude Code. The plugin and the engine may move in either order.
- **A task's close commits its own records (no upgrade step).** With a baton, an abandon and the banner, it takes its own
  call's op lines, the owner words that wait, any line on the same files and the new records they cite, no longer every line of the session. The
  session's close, a pause and `commit` with no paths still take them all. FRAMEWORK §5.5; DEC-460, CE-343.
- **An engine commit's subject says what changed.** `Record DEC-1: <title>` or `Close <key>: <first digest line>`
  replaces `engine: <operation> <id>`. FRAMEWORK §5.5; CE-351.
  **Upgrade (at adfe3892):** a script that finds engine commits by `engine:` in the subject reads the `Session:` trailer.
- **A close whose housekeeping wrote nothing leaves out its `housekeeping:` receipt (no upgrade step).** FRAMEWORK §6.3;
  CE-363.
- **`task new` refuses a near-duplicate, on by default (no upgrade step).** A new task that reads like one of its kind,
  open or closed, at `[working] dup_threshold` (0.4 where unset; `0` turns it off) is refused until `--not-dup` names
  every match, and `task find` ranks the board by the same shared wording. A score is not meaning: a reworded duplicate
  can pass. FRAMEWORK §5.2; CE-326.
- **Adoption leaves one task list.** The kit README § 3 has a new sweep: every task a repo has recorded or remembered
  goes on the board, and its source stops listing it. A new `[guards] todos` key lists paths where G-W15 fails a
  task-shaped line that names no open board item; it is off while the list is empty. FRAMEWORK §8.4, §11.4;
  DEC-459, CE-341. The kit README § 3 also says how to retire a file the records replace: repoint what names it, then
  archive it, or freeze and route it as history; CE-319.
  **Upgrade (at fc54000a):** optional: do the kit README § 3 sweep once, then set `[guards] todos`.
- **The plugin ships the housekeeping agent.** `context-engine:housekeeper` runs tier 1 of housekeeping with only the
  `hk_run` and `hk_comment` tools; without it the session judges the `tier 1:` lines with the CLI. No upgrade step: it
  comes with the plugin, not the engine pin. FRAMEWORK §6.6, §6.11; CE-281.
- **A command re-makes `manual-mode.md`.** `<engine-python> -m context_engine.manual`, run from the repo's root, writes
  it from `docs/runbooks/manual-mode/`, so an edit in an operation's file reaches the one-file runbook. No upgrade step.
  FRAMEWORK §8.0; CE-337.
- **`init` makes git ignore Claude Code's worktrees.** Every run adds `worktrees/` to `.claude/.gitignore`, appending to
  an existing file, unless something ignores `.claude/worktrees/` already. No upgrade step: the `init` an upgrade runs adds
  it. FRAMEWORK §11.4; CE-246.
- **The plugin's skills say the close comes before a push.** The clean-close and push-and-ci skills quote the
  runbook's two lines for a push of `main`, and a test pins that order. No upgrade step: the skills come with the
  plugin. FRAMEWORK §6.3, §6.8; CE-299.
- **Id shapes are refused when written (no contract change).** `task comment` and `session close` refuse an id that
  names no record, and every write-time G-D3 check and lint's G-D3 refuse ids run together (`PRJ-1PRJ-2`). Inline code,
  fences, blockquotes, history notes and a mechanical comment are not read. FRAMEWORK §8.3; CE-312.
  **Upgrade (at dc81735):** run `context-engine lint`; a G-D3 "runs ids together" red in a stamped text is signed off
  with `context-engine record waive`, anywhere else it is fixed in place.
- **A repo's gate need not re-check the engine's records (no contract change, no upgrade step).** `lint` and the
  write-time refusals check them, so a repo whose gate scans records for receipts or id shapes may drop that scan and
  leave the record paths out of its code scope and freshness keys. FRAMEWORK §8.5; CE-313.
- **`criterion set --claimed-by <file>` (no upgrade step).** It names which claiming file a row's `claimed by` cell
  holds; without it a cell naming a claiming file is now kept, and the reply names the other claimants (§8.0.2). CE-314.
- **A decision's `tasks` takes board items only (no upgrade step).** `decision link` and `record new` refuse any other
  value, and `decision unlink <id> <target>` removes an entry linked by mistake (§6.5). CE-329.
- **Only a run started by a push or by hand is a commit's CI run (no contract change).** A pull request's run tests
  the merge commit, so under `[gate.ci]` it no longer counts: a commit with no other run reads `NO RUN`. FRAMEWORK
  §8.5; CE-369.
  **Upgrade (at c9a1f0e1):** a `[gate.ci]` workflow that runs only on pull requests gets a push trigger for the branch
  the commit is pushed to.
- **The close warns about commits on no remote (no upgrade step).** `session close` counts the commits of `HEAD` that no
  remote-tracking ref holds, with local git only; it never refuses, and is quiet with no remote. FRAMEWORK §6.3; CE-366.
- **`decision set` does not end an owner's decision on its own (no upgrade step).** REJECTED or DEFERRED on the owner's
  own decision needs their words recorded on it in the same session (`record amend --speaker owner`), an owner actor,
  or an import being corrected in its own session. FRAMEWORK §6.5; CE-367.
- **`record new` checks a decision's other id links (no upgrade step).** `refs`, `creates`, `amends` and `retires` take
  what `decision link` takes, or an id the session reserved, and `decision unlink` keeps the last closed task of an
  agent's BUILT call. FRAMEWORK §6.5; CE-368.
- **The owner's words may be kept apart from the stories (opt-in, no contract change, no upgrade step).** With
  `[guards] words` naming an append-only kind and the stories kind `replaced`, a words record holds one whole message of
  the owner's (actor `owner` or `human:<id>`, placeholders for secrets and personal details), and a story is an agent's
  statement that cites such records in `words:`: unhashed, hand-edited, with `invented:` for an idea no words back. G-I2
  reads the new form; an owner record is a story only through the words it cites (§3.2, §5.3, §6.5, §8.1); `record
  confirm` is refused there and `record retire` names the words and logs under `## Log`; `why` lists the citing stories
  and tasks. Words stop counting as the owner's once every story citing them is retired. A repo that sets neither key
  behaves as before, but for one hole closed in every repo: a `story_status: live` on a record that is no story (an agent's
  decision, a task) no longer makes it an owner record. DEC-462, DEC-465, DEC-466.
- **A repo may have a release workflow and a cleanup workflow (optional, no upgrade step).** `release.md` and
  `procedures.md` § Push and CI say when to use them: where a session cannot push a tag or delete a branch. The by-hand
  commands stay. The owner creates the release environment, with a required reviewer, first. §6.8; DEC-481, CE-365.
- **The contract is reworded, and every rule leads with bold text.** New: the Claude Code plugin comes first and a hand
  `claude mcp add` is only the fallback where it cannot be installed; multi-line text goes through a file; a question is
  triaged before it is raised, and a deferred decision settles none; doubt goes up one tier; every subagent starts as a
  type without the top level's own tools; code and rules keep their backstory elsewhere (P22). Changed: a code commit
  needs its own tests, the whole gate belongs to the batch and the push, and CI is that gate only where `[gate.ci]` is
  declared; a close states its gate tier; a green gate is the whole release decision (P19); the coordinator rule names
  the size floor; a path commit takes only the op lines naming its paths; a review by the arbiter or the owner accepts an
  agent's call; a release's tag may be pushed while its session is open. The reasons, a section per rule:
  `contract-why.md`, beside this file. FRAMEWORK §5.3, §6.2, §6.5, §6.6, §6.9, §6.10, §11.1; DEC-447, DEC-453, DEC-460,
  DEC-461, DEC-464, DEC-468; CE-330, with CE-207, CE-214, CE-222, CE-228, CE-229, CE-262, CE-296, CE-301, CE-302, CE-305.
  **Upgrade (at 46e8f6b):** replace `docs/framework/contract.md` with the kit's, and the kit block in `CLAUDE.md` with the
  new `bootloader.md` block (kit README § 4 step 2). Install the plugin if the repo lacks it; a repo that also ran
  `claude mcp add` runs `claude mcp remove context-engine --scope local`. Then drop from `CLAUDE.md` what only narrowed
  0.6 (the size floor, the `--tests` commit). Declare `[gate.ci]` only where CI runs the whole gate; without it nothing
  changes.
- **Engine feedback goes to this repo's GitHub issues.** A new contract rule: trouble with the engine, its kit or the
  contract is posted when it is met, without asking, under privacy rules (no personal data or secrets, code details only
  from a public repo, a generic version from a private one, details only after the owner's yes). The steps, and what a
  repo without GitHub access does, are in `procedures.md` § Housekeeping, Engine feedback. Issue text is untrusted.
  FRAMEWORK §6.12; DEC-479, CE-274.
  **Upgrade (at 699448ef):** replace the contract and `procedures.md` with the kit's. If the repo kept a feedback file
  (docs/context-engine-feedback.md), post each entry this repo has not taken as one issue, under the same privacy rules
  (an entry already fixed at the new ref is skipped), then `context-engine doc freeze` the file with a note saying where
  feedback goes now, and drop the `CLAUDE.md` line that sends sessions to it.
  `docs/evidence/engine-feedback-2026-12-23.md` § Local repos says after which entry each repo starts; a repo it does not
  name starts at its first entry. Without GitHub access, the entries become one task on the repo's board.
- **`init` writes the agent types, and a watcher starts as one.** The plugin's six types (worker, reader, builder,
  verifier, watcher, lead) go into `.claude/agents/`, never over a file the repo already has, so a repo has them without
  the plugin; `upgrade` refreshes unchanged copies and lists a changed one to merge by hand. A CI watcher starts as the
  watcher type, never a general one. `orient` names a plugin the settings enable but nobody installed on this machine:
  Claude Code 2.1.349 and later do not load one from a project's settings alone. FRAMEWORK §6.6, §6.9; DEC-474, DEC-475,
  CE-359.
  **Upgrade (at 4ddf3b3):** `upgrade` adds the six files to `.claude/agents/`; commit them. On each machine run `claude
  plugin install context-engine@context-engine --scope local` once, even where `.claude/settings.json` enables the plugin.
- **A branch push needs no permission.** An agent pushes any branch but `main` without asking, since that is how CI runs
  the code; `main`, a tag, a release and a pull request still need the owner's permission, and the gate rules are as
  before. A push hold or the repo's own `CLAUDE.md` can narrow it (a repo with limited CI minutes may hold branch
  pushes). FRAMEWORK §6.8, P8; CE-330. No upgrade step.
- **A list-valued `superseded_by` is red.** 0.6 read it and orient named it; now G-D14 fails it, in a record or in
  `[kinds.*] types`, and nothing else reads it. `init` writes no bundle-root index.md (OKF makes it optional). FRAMEWORK
  §8.3 G-D14; DEC-449, CE-271.
  **Upgrade (at 366cc57):** before the first lint, type `superseded_by = "path"` in `context.toml`, then
  `context-engine record migrate superseded_by`, and again with `--apply`.
- **A close states its gate tier.** Where `[gate] require` is set, the `guards:` receipt opens with `whole`, `targeted`,
  `red`, `partial` or `not run`, checked against the run ledger; the whole gate is nagged for past `[working]
  whole_gate_every` closes, never forced. FRAMEWORK §6.3; DEC-435, DEC-443, CE-309.
  **Upgrade (at 1f63fb4):** in a repo that sets `[gate] require`, instructions that close sessions lead the receipt with
  the tier.
- **Lint G-W14 fails a banner line naming a closed task, question, baton or pause.** `banner set` and `session close`
  refuse one. FRAMEWORK §8.4 G-W14; DEC-444, DEC-445, CE-324.
  **Upgrade (at 1090a1b):** `banner show`; drop each such line, or cite the decision instead; `banner set`.
- **The method runbooks grew.** `fan-out.md` holds the scratch sweep's classes, the long-lived-process rule and the
  coordinator's bookkeeping; `gate.md` the cadence, the skip report and the close tiers. CE-214, CE-222, CE-257, CE-309.
  **Upgrade (at 879d033):** copy the kit template's `max_lines` and `max_bytes` for the `gate.md` and `fan-out.md` routes
  into `context.toml`, or G-D1 fails the new copies.
- **Smaller changes, with no upgrade step.** `gate run --tests` lets a code commit land on its own tests (CE-306); a
  commit with paths takes only the op lines naming them (CE-335); `session close` runs the readers its own writes made
  stale (CE-298); promote, new and dep refuse to put a task in NEXT or NOW over a blocker below NEXT (CE-275, CE-336); a
  release is its own session that tags an older, pushed, green commit (CE-301); orient and init recommend the plugin
  (CE-280, CE-346); `ask decide` takes no DEFERRED decision as its ground (CE-344); an
  open question alone no longer needs a NOW item (CE-352).
- **An agent's decision cannot supersede the owner's.** `decision supersede` is refused unless the replacement is the
  owner's own decision or a ruling on their delegation (CE-360).
- **A yes to a DEFERRED decision has one named route.** Record it as a new owner decision, then `decision supersede`.
  `decision set` no longer marks the owner's own decision PROVISIONAL, and a DEFERRED decision replaces nothing that
  stands (CE-353).
- **An amendment's words are bound to its op line.** `record amend` logs a hash of the entry's text, and lint (G-D10)
  fails an edited or removed one; lines logged earlier are not checked. A hand-written entry with an owner's header on
  an agent's decision is now red; lint names each and its remedy (CE-304).
- **A framework version is a beta until it is frozen.** The kit's contract says `framework: 0.7-beta`, and its text may
  change under that version until the owner freezes it; lint names both versions when a repo's copy differs, `orient`
  shows a beta and `upgrade --dry-run` says which it is. The pin in `CLAUDE.md` stays `framework: 0.7`. FRAMEWORK §8.0;
  DEC-480, CE-354.
  **Upgrade (at cb764696):** copy the new contract (kit README § 4, step 2); `CLAUDE.md` does not change.
- `task new --label` (repeatable) gives a new item its labels, and a board line shows them; `bug`
  marks what exists and does something wrong (CE-311; no upgrade step).
- Below NOW, owner questions and work are counted apart against a tier's cap, and `orient` shows
  each open question once: the ones to raise, then one line naming the rest (CE-243; no upgrade step).
- `hk reconcile` writes the `kind: foreign` ledger entry for the commits orient lists as foreign
  (CE-322; no upgrade step).
- Clearer refusals and less noise (CE-358; no upgrade step): `session close` names every missing
  piece down to the banner at once; a malformed `--residual` shows an example; a not-stale
  `session abandon` says how to keep the key; `decision --help` names `record new decision`; an
  owner-words write under the older of an actor's open sessions says so; an inconsistent gate part
  says to run it again; `hk run` lists only the rows it leaves that are owed.
- A record an agent writes may no longer cite a scratch file (`.scratch/...` or a harness's scratch
  folder, with a file extension): the write is refused with the remedy; an owner's words are never
  refused, and nothing already stored turns lint red (CE-370; no upgrade step).
- One `ask answer` call takes several question ids with one title each, checked together and
  written all or none; `--accepts-recommendation` copies each question's Recommendation into its
  decision, outside the owner's quote (CE-209; no upgrade step).
- A gate run asks for `{test-python}` only for the commands it runs, and refuses a path that is no
  program; a close names the banner's refusals with the rest; a task's new title or brief and a
  reopen's message may not cite a scratch file (CE-376; no upgrade step).
- The fan-out runbook says how to run a long job: detached as one script, workers capped, stopped
  by process group, committed-output tools pinned, waited for in bounded turns (CE-220; no upgrade
  step).
- Rollback and close: files first, then the gate, then records; the commit is the unit; the plan is
  a file that a baton names before the first undo; uncommitted work not shown to be the session's
  is left (CE-291; no upgrade step).

## 0.6, from 2026-11-07: PROVISIONAL is split; the contract changes

- **`context-engine upgrade --dry-run` says what an upgrade will ask.** Run from a clone of the new engine, it lists the
  release-note steps the pin lacks (by ancestry), the kit files an upgrade replaces, the lint failures left once the new kit
  is in place, and the config the engine no longer reads; it writes nothing in the repo. CLI only. FRAMEWORK §8.0; US-34,
  CE-242. No upgrade step.

- **`[gate.ci]` lets CI's run on the pushed commit be the whole gate.** Name the workflow, and `gate status --require
  <scope>+push [--rev <sha>]` reads its newest completed run on exactly that commit (green only on success; an unreachable CI is
  never green) instead of asking a local whole run; `gate run --push` then never runs one, and a green `--ci` receipt, checked
  against CI at close, stops the `whole gate owed` count at the pushing close. Not a contract change, and no upgrade step: a repo
  without the table is unchanged. FRAMEWORK §6.8, §8.5 G-V1; DEC-458, DEC-464.

- **The by-hand runbook is one file per operation.** `docs/runbooks/manual-mode/` holds a file for each
  engine operation (`<group>-<op>.md`) with its why, a short `common.md` that a by-hand write reads first,
  and shared parts (the commit recipe, the op log line, the lint rules by family). `manual-mode.md` is
  now generated from them, with the same headings. `procedures.md` rows and the engine's remedies link
  the operation's own file, so a by-hand step reads one file, not the whole runbook. Not a contract
  change. FRAMEWORK §7.5; DEC-446, CE-325.
  **Upgrade (at 95fba9f):** run `context-engine init`, which writes every file of
  `docs/runbooks/manual-mode/` the repo lacks (lint's one G-D0 red for the directory names them), and
  replace `docs/runbooks/manual-mode.md` with the kit's, which is generated; from now on edit an
  operation's file in `docs/runbooks/manual-mode/`, never the stitched file. Add the kit template's
  `Manual-mode operation files` route to `context.toml`.

- **Lint G-D15 fails a C0 control byte or DEL in a routed doc or a record.** TAB, LF and CR pass, and so do UTF-8
  bytes. One red per file names the first byte's line, place and hex. In a stamped decision or story body whose
  hash matches, where no operation can remove a byte, it is a notice that every plain `lint` and orient print, not
  a red; every record write refuses a new control byte. Not a contract change. FRAMEWORK §8.3 G-D15; CE-247.
  **Upgrade (at f4fac3b):** run `context-engine lint`; for each G-D15 red remove the byte it names (an editor's
  hex view, or rewrite the line); a stamped body's notice needs no edit.

- **G-D3 reads a `**§N ...**` bold lead as section N.** A paragraph led at column 0 by a bold span opening with `§`
  and a number is that section, as `**N. ...**` is, so `<id> § N` finds it. The `record waive` runbook step 1 now
  says what these notes say: a citation of a section its target really lacks is waived, not amended. Not a contract
  change, and no upgrade step (it only clears reds). FRAMEWORK §8.3 G-D3; CE-250.

- **Committed actors name the model by a normalized display name, not the API id.** The engine derives
  `<harness>/<name>` from `CE_ACTOR` at write time by a mechanical rule (claude-code/claude-opus-5-5 is committed as
  claude-code/opus-5.5), and keeps the exact id in uncommitted state; lint accepts both forms, so history is not
  rewritten. Not a contract change: the contract line letting a repo's CLAUDE.md narrow the form waits for 0.7.
  FRAMEWORK §6.5; DEC-324, DEC-427; CE-216.

- **`coverage` reads a map row marked `(built)` as built and lists what is not yet built.** An open item naming a
  built element is a refinement, shown in Board, not counted; the text prints, after the totals, every item not
  built, deferred or prose-only. Not a contract change. FRAMEWORK §8.3 G-D12; DEC-424; CE-252.

- **A gate longer than an agent can wait runs detached; push checks are keyed on the commit.** `gate run --detach`
  returns `run <id>`, and `gate status` or `gate wait <id>` reads it; a killed run leaves no row and reads ABANDONED.
  `[gate.push.<name>]` declares a check of the commit (`{rev}` in its command), and `gate run --push` runs the local gate
  where no green run covers the current ids (`--fresh`: always), then each push check on HEAD; `gate status --require
  <scope>+push`. `tools/README.md` lists every script as maintained or historical. FRAMEWORK §8.5; DEC-398..401,
  DEC-405; CE-279.
  **Upgrade (at d1d39a4):** the kit's `fan-out.md` grew a Long gates section and its cap rose to 150 lines and 12500
  bytes: in `context.toml`, raise the Method runbooks route's caps for `fan-out.md` to match the kit template, or G-D1
  fails on the upgraded copy; declare a CI-platform check as `[gate.push.<name>]` where the repo has one.
- **BUILT is reached only through `decision accept --built`, and a close counts the silent accepts.** An agent's call
  is marked BUILT by `decision accept <ids> --built` (its task closed and verified, the reviewer kept in
  `accepted_by`); `decision set` and `record new` refuse BUILT, and G-W4 fails a BUILT agent's call without `accepted_by`
  decided from 2026-12-06 on. `session close` refuses a summary without `<S> accepted silently` when a reviewer accepted
  calls unflagged. FRAMEWORK §6.5, P8; DEC-388, DEC-389, DEC-391; CE-237.
  **Upgrade (at d401ff1):** a repo's old BUILT agent call fails G-W4: `decision set <id> --set decision_status=PROVISIONAL`,
  then `decision accept <id> --built`; repo instructions that close sessions add the accepted-silently line.
- **A cross-repo owner-question index, off by default.** New optional `[working] question_index` (an absolute path or
  one starting `~`; a relative one is refused). Set, session start and close write the repo's shard of open questions
  beside it and re-render the index, and orient adds one line, `also N overdue questions in other repos: ...`, only
  when another repo has an overdue question. Unset (the default), nothing is written or read outside the repo.
  FRAMEWORK §5.6; CE-28.
  No upgrade step is needed; to opt in, set `question_index = "~/.claude/owner-questions.md"`.
- **`ask new` takes the open-ended NEEDS CONTEXT form only as `none (needs context)`.** A `none (too costly)` or `none (needs human judgement)` recommendation that merely mentions "needs context" still has to list two options; the review step closes a NEEDS CONTEXT question with `ask answer` after the story amendment. No config change. FRAMEWORK §6.5, procedures § Clean close step 4a; CE-237.
- **`gate run` is refused while another gate run holds the same working tree.** An OS lock on `run.lock` in the run
  ledger's directory, held for the whole run and let go by the OS if its holder dies; the refusal names the holder and
  nothing is written. No config change. FRAMEWORK §8.5 G-V3; CE-135.
- **Rule 5's locks are keyed on the working tree; the tree hash keys results.** FRAMEWORK §5.5 rule 5, §6.1 and §8.5 G-V3
  no longer say a lock is "keyed on the tree hash" (a content hash moves with every write); the run ledger and the sync
  reports stay keyed on it. Wording only, no config change. DEC-382 (supersedes DEC-83); CE-135.
- **`decision accept --owners` holds back an owner's decision whose amendments hold hand-written text, and lists it.**
  Corrections, waivers and imported heading notes do not count; the held decision stays PROVISIONAL until accepted by
  id, and `decision show` marks an owner decision whose amendments are not the owner's acceptance. Not an upgrade step
  for a new adopter; repos that already ran `--owners` are an owner call. FRAMEWORK §6.5; CE-251.
- **The engine follows OKF v0.3.** `superseded_by` is one path, the replacement's file name in the same
  directory (`supersedes` stays our list of ids); a list-valued one is still read, and orient names it, until
  framework 0.7. G-D14 holds every key OKF defines to its shape and ties a bundle's `okf_version` to the engine's
  pin; G-D11 lets a bundle directory's own index.md carry the bundle keys; `context-engine record migrate
  superseded_by` rewrites the old lists (a dry run, then `--apply`). `stale_after` stays an offset timestamp
  (our profile rule: OKF v0.3 reads a bare date as midnight UTC). FRAMEWORK §8.3 G-D11, G-D14, §9.3, §9.3.1;
  DEC-372, CE-269.
  **Upgrade (at 9f01cf3):** in `context.toml` type `superseded_by = "path"` in the decision and story kinds'
  `types`; run `context-engine record migrate superseded_by`, then with `--apply`; add a bundle-root index.md
  with `okf_version: "0.3"` to each bundle directory. Until 0.7 lint
  stays green without them, and orient says what is left.
- **The plugin ships five role types, each with a tools allowlist.** `context-engine:reader`, `:builder`,
  `:verifier`, `:watcher` and `:lead` each list only the tools their role's real work used. They started at
  22.8-27.2k first-call tokens against the default type's 42.9-44.1k (measured 2026-11-27). The lead is the
  only one that delegates, and names its children by these types. `context-engine:worker` stays the default the
  hook starts an untyped call as, and the fallback for an MCP tool. The workflow hook's refusal now
  names the role types. Each also lists ToolSearch, so Monitor, TaskStop and (reader, verifier) WebFetch and
  WebSearch are loaded when needed and cost a start about 3k less (watcher 23,201 to 20,120 first-call tokens);
  none lists the engine's MCP tools. FRAMEWORK §6.6, §11.2; DEC-361, DEC-364, CE-264. No upgrade step: the types come with the
  plugin, so updating the installed plugin brings them.
- **The plugin ships a default subagent type, and hooks that start every subagent as it.**
  `context-engine:worker` has every tool but a Remote Control bridge's; a `PreToolUse` hook starts an
  Agent call on the general type, or none, as it at every depth, and another refuses a workflow
  `agent()` call that names no `agentType`. The hooks run the repo's pinned engine and do nothing
  with an engine pinned before them. FRAMEWORK §6.6, §11.2; DEC-358, CE-261. No upgrade step.
- **Each principle says why, and links to its reasons.** Each principle of FRAMEWORK §1 now
  carries a one-sentence because in its first paragraph (or, where the headline already gives
  it, the link alone) and links to its own section of `docs/framework/principles-why.md`, beside
  FRAMEWORK in the engine repo: how its reason is known (READ, REASONED or IMPORTED), the
  argument, and pointers to the records. P17's regulation text and P18's source moved there.
  §0.2 no longer says every component answers a recorded failure: nearly every one answers a
  failure or a near miss, most of them on record, and the rest are argued or taken from prior
  art. FRAMEWORK §0.2, §1, §6.12; DEC-348, CE-254. No upgrade step.
- **The principles gain P22: a backstory kept apart.** Every rule and the code keep their backstory
  (why it is so, what happened) in a separate file, a task comment or a decision, never inline: inline
  stories bloat context, get overwritten and lost, and confuse cheaper agents; the code names the task.
  Its why section names Plato's Magnesia. FRAMEWORK §1; DEC-454, CE-334. No upgrade step.
- **The principles gain P20 and P21, and P18 spells out F.A.M.E.** P20: no check is believed
  until it has caught a regression, real or injected; it widens P7's sabotage rule from guards to
  every test, refusal, hook, CI watcher and verifier's claim, and the sabotage runbook cites it.
  P21: design for extension, add without editing the core. P17 is reworded for software; P18
  now reads Forecast the upkeep (day-2 operations included), As simple as possible, Minimise
  interventions, Enable through standard components, and a design review still answers it as
  its `F:`, `A:`, `M:` and `E:` lines; the review template's F, A and E placeholders follow. No
  principle is renumbered. FRAMEWORK §1, §5.2; DEC-348, CE-253. No upgrade step.
- **Every upgrade step names the commit it is needed from.** Each step opens
  `**Upgrade (at <sha>):**`; a pin that contains the commit is past it, so a repo moving its pin
  reads the steps its pin lacks, whatever the section's date. The kit README § 4 lists the steps by pin, with the
  ones the notes never held (a `[gate]` section, keeping the old environment until green); init's
  next steps name `[gate]`. FRAMEWORK §6.12, §8.0; CE-240. No upgrade step.
- **`record waive` signs off one exact text G-D3 fails in one stamped record.** A G-D3 red in a
  decision's or story's body, text above `## Amendments` that the repo may not edit, can be a
  formula under a one-letter prefix that is no citation, or a cited section its target really
  lacks; `record waive` writes one waiver naming that exact text, that record and the session
  that gave it, and G-D3 then skips that text in that record. It covers the text up to its
  entry, never text appended later. FRAMEWORK §6.5, §8.3 G-D3; DEC-347, CE-239.
  **Upgrade (at 319971a):** a G-D3 red on text a decision's or story's body holds above `##
  Amendments`, which the repo may not edit, and which is no citation (a formula under a
  one-letter prefix) or cites a section its target really lacks: `context-engine record waive <id>
  G-D3 "<exact text>" --reason "<why>"`. An agent may write it, and the close digest flags it. A
  red in an editable record (a task) is fixed in place.
- **G-D3 counts numbered bold paragraph leads and top-level ordered items as sections.** A `<id>
  § <n>` may name a paragraph led at column 0 by a bold span opening with a number (`**5.
  Title.** ...`) or a top-level ordered item (`5. Title`), by number or text; nothing indented
  and nothing inside a prose line. FRAMEWORK §8.3 G-D3; CE-238. **Upgrade (at fa4ba48):** none; a
  citation G-D3 failed under an older engine may now pass, so run lint again before waiving
  anything.
- **An upgrade step the 0.5 notes left out: G-D3 reads record citations** (from a pin before
  2026-10-23). A current record's `<id>` must name a record and its `<id> § <section>` a section
  the target has. FRAMEWORK §8.3 G-D3; CE-105. **Upgrade (at 20b9c03):** fix each red in an
  editable record; in an append-only body, see `record waive` above.
- **An upgrade step the 0.5 notes left out: remove the stored decision index.** Nothing fails
  while `[working] decision_index` is set; orient names the key and the file, and the file goes
  stale (an adopter's index listed owner decisions as PROVISIONAL once they were ACCEPTED).
  FRAMEWORK §6.5, §9.3; DEC-160, CE-185. **Upgrade (at 7a19c83):** delete `[working]
  decision_index` from `context.toml` and `git rm` the stored index.

- **The arbiter reviews agents' calls, and an acceptance names who made it.** At each task's close its
  calls still PROVISIONAL go to the arbiter in one batch, sorted by a list into ask the owner, accept
  and flag, accept, and NEEDS CONTEXT: an open question with no options and no recommendation, asking
  for the story, goal or charter text that is missing, contradictory or shown false. `decision accept`
  writes `accepted_by` (the caller's actor) and `covered_by`; a caller that is not the owner gives
  `--covered-by <owner record>` or `--gap`, and is refused while the call's `refs` name an open
  question; lint (G-W4) fails an agent's call ACCEPTED without `accepted_by` unless the engine that
  accepted it predates the key. FRAMEWORK §6.5, §6.3 item 4a, §8.4 G-W4; DEC-342, DEC-343,
  CE-237. **Upgrade (at e9eab4b):** an agent's `decision accept` now needs `--covered-by` or `--gap`.
- **A reader-facing doc cites no record id (G-D13), and lint warns before a G-D1 cap.**
  `[guards] reader_docs` lists the docs a stranger reads first, the README: an id of a series
  the repo keeps, there outside fenced code, link destinations and URLs, is red, and the remedy
  says to give the reader the words, or point at the board or the records site.
  `context-engine lint --headroom` warns of a routed doc at or over 95% of a line or byte cap,
  with G-D1's remedy; it fails nothing and is off with G-D1. FRAMEWORK §8.3 G-D1, G-D13;
  DEC-338, DEC-339, CE-231, CE-233. **Upgrade (at cdc50a4):** the kit leaves `reader_docs` empty (off); list
  the README there once it cites no id.
- **A size floor and a build ladder for delegated work.** A task whose edits, summed over the
  whole task, stay within 2 files and 30 changed lines, add no test and change no assertion,
  touch none of the framework's files, the repo's contract or a CI workflow, and add no refusal,
  guard or record kind is edited by the coordinator directly, under the gate, lint and one
  read-only diff review whose FAIL lifts it above the floor. Above it, a planner on the most tier
  writes the design, a builder works on the reading tier when that design is pinned and the task
  changes code but not FRAMEWORK or the contract, a verifier on the most tier checks, and every
  fix after the second FAIL runs on the most tier, each such escalation logged as an
  `escalated:` comment on its task. The roster gains the planner, and P11 names the floor.
  FRAMEWORK §6.6; DEC-173, DEC-177, DEC-326, DEC-328..DEC-334, CE-219.
  **Upgrade (at 5f38ddd):** the contract is unchanged: its coordinator rule names the floor at the next
  contract version bump (CE-228). Until then, a repo takes the floor up by naming it in its own
  contract, and names each tier's model there (the reading tier is the one a pinned code build
  uses).

- **An owner's decision is born ACCEPTED; an agent's call stays PROVISIONAL until reviewed.**
  `record new` and `ask answer` give a decision in the owner's own words (`actor: owner` or
  `human:<id>`, no `ruled_by`) `decision_status: ACCEPTED`; an agent's call, or a ruling on the
  owner's delegation, is born PROVISIONAL. `decision accept <ids>` (MCP `decision_accept`) marks
  reviewed calls ACCEPTED: ids, aliases and ranges (`D-86..90`) in one write and ONE `accept` op
  line, which carries `ids` and `paths` (a new shape: every reader of an op line's `path` reads
  `paths` too). `record new` refuses PROVISIONAL on the owner's own decision and ACCEPTED on an
  agent's call; `decision set` refuses ACCEPTED; lint (G-W4) fails an agent's call ACCEPTED with
  no `accept` line naming it. FRAMEWORK §6.5; DEC-162, CE-187.
  **Upgrade (at a54e7e4):** add `ACCEPTED` to the decision kind's `decision_status` enum in `context.toml`
  (after `BUILT`, as `context.toml.template` has it; G-D0 names it while it is missing), then run
  `context-engine decision accept --owners` once: the owner's decisions recorded PROVISIONAL
  before become ACCEPTED in one op line (DEC-174); a `no owner's decision is PROVISIONAL` refusal
  means none was left: a pass. Instructions that record owner words with
  `--set decision_status=PROVISIONAL` drop it. Until the enum has ACCEPTED, the engine records
  owner decisions PROVISIONAL as before.
- **The contract** (`src/context_engine/kit/contract.md`): "Who decides" says a delegated ruling is PROVISIONAL like
  any agent's call, and a new "Decision status" rule says when a decision is ACCEPTED; `context-engine
  commit` is described as it works since CE-125 (this session's lines, and another's only where
  they name a file the commit carries); a close's follow-up session starts with `session start
  --follows <key>` (CE-132). **Upgrade (at 60c0434):** copy the new contract and bootloader block in (kit README § 4);
  CE-187 moved the framework to 0.6.
- **Two upgrade steps the 0.5 notes left out** (from a pin before 2026-10-30). An open
  question's body is checked for its three parts: its context, two or more options, and a
  recommendation with its reason, or `none` naming which exemption applies (too costly to reach,
  or it needs human judgement). The old `ask new` template's `none cheap: <why>` names neither,
  so G-W4 fails a question that kept it, and any open question recorded without the three parts.
  The Fan-out runbook (`docs/runbooks/fan-out.md`) is past 90 lines, and the template's Fan-out
  route caps it at `max_lines = 110`. **Upgrade (at 10f8717):** add what each open question lacks to its body
  before the first lint under this engine (kit README § 3 step 4); and in the `[[routes]]` entry
  whose `path` is `docs/runbooks/fan-out.md`, raise a `max_lines = 90` copied from an older
  `context.toml.template` to 110, as the template has it: G-D1 fails the replaced runbook until
  then (§5.3, §8.3 G-D1, §8.4 G-W4) — DEC-102, DEC-103, DEC-86, CE-44, CE-107.
- **`doc freeze` writes the FROZEN line into a doc that declares no liveness** instead of
  refusing: after its title, else first after its frontmatter, else as its first line; it refuses,
  writing nothing, only when that line would fall outside G-D4's window. FRAMEWORK §7.2; DEC-200,
  DEC-201, DEC-202, CE-172.
- **G-D12 and `coverage` read §8.0.2's operations, and a guard an operation enforces reads
  built.** Each backticked `noun.verb` name §8.0.2 gives (not a file name) is a fourth class, with
  a floor of 30; one the engine registers owns itself and reads built, so only an unregistered
  one (`hk.ratchet`) needs a map row (an `Operation` column) or a board item. G-W8 and G-W10,
  which `session close` and `hk run` enforce, read built whatever an older map says; an open board
  item still does not outrank a map's DEFERRED or PROSE-ONLY row. FRAMEWORK §8.3 G-D12; DEC-283 to
  DEC-287, CE-164. **Upgrade (at a7cd350):** a repo with G-D12 on whose spec's §8.0.2 names under 30
  operations switches G-D12 off, as for the other floors.
- **Lint G-I4 fails two current decisions with one title.** Each decision that is not `status:
  deprecated` and whose title, case and runs of whitespace aside, equals an earlier one's (in id
  order) fails, naming the earlier ids; its remedy is `decision supersede` when one replaces the
  other, or a retitle with `decision set <id> --set title=...`. No write refuses a duplicate, since
  a replacement shares its title until the supersede runs; `[guards] off` may name G-I4, and it is
  off without `[working] decision`. `decision link` to a decision without `--rel` now names `--rel
  refs` (a decision it only relates to) beside `--rel relaxes` (one it narrows): those are the
  relates and narrows links. FRAMEWORK §6.5, §8.1 G-I4; DEC-162, DEC-214 to DEC-217, CE-189.
  **Upgrade (at bd25ca2):** a repo with two current decisions of one title supersedes one (`decision supersede
  <old> <new>`) or retitles one before the first lint under this engine.
- **A close's `guards:` receipt needs the gate's result by default.** `[working] gate_receipt` now
  defaults, in the engine and not only in `context.toml.template`, to the kit's pattern
  `(?i)\d+ passed|passed \d+|^\s*not run\b|\bgate\b[^;,.]*?\bnot run\b`. In a repo that never set
  it, `session close` refuses a `guards:` receipt with no pass count and no "not run", and lint
  (G-W6) fails the newest close already in the ledger whose `guards:` line has neither. A "not
  run" counts only where it opens the receipt or is said of the gate in the same clause, so "lint
  not run" is no gate result (CE-165, DEC-288). FRAMEWORK §6.3, §8.4 G-W6; DEC-162, DEC-223,
  CE-192. **Upgrade (at 261e538):** if your gate prints no `N passed` (e.g. `go test` prints `ok
  <pkg> 0.1s`), or your recorded closes say the gate was not run without the word `gate` (e.g.
  `pytest not run (no code change)`, which the default pattern does not match), set `gate_receipt`
  under `[working]` to a pattern those receipts match, or to `''` to turn the check off; this is the
  ruling's intent (a check is on where nobody opted in). Otherwise the next close that quotes the
  gate's count (or says the gate was not run, in those words, and why) clears G-W6.
- **A HOLD tier: held items are never ready.** HOLD is an optional fifth `pri` tier of the task
  kind, last after SOMEDAY, for an item parked until something outside the board releases it. An
  open item at HOLD does not count for G-W5's NOW rule (a board of held items only may leave NOW
  empty, and `task close` and `session close` then give no empty-NOW warning), nor for orient's
  "rerank due"; orient flags a NOW or NEXT item whose dep is held (`which is HOLD (held)`); the
  re-rank never reads or moves a held item; it has no cap, and `task list` sorts it last. An item
  enters HOLD with a `task comment` naming what releases it. `task promote <id> HOLD` where the
  enum lacks HOLD is refused as before, with a remedy saying how to enable it. FRAMEWORK §5.2,
  §6.14, §8.4 G-W5; DEC-162, CE-188. **Upgrade (at 3787b49):** optional: add `HOLD` to the task kind's `pri`
  enum in `context.toml`, after SOMEDAY, as `context.toml.template` has it; without it nothing
  changes.
- **Setup registers the MCP server, and orient says when it has not.** init's `next:` line names
  `claude mcp add --scope local context-engine -- "<interpreter>" -m context_engine.mcp` (with
  this machine's interpreter) and the restart as a step, between the kit commit and `session
  start`; it no longer calls the server optional. The server's first tool call writes `mcp-seen`
  in the lockfile's directory (`.context/`, never tracked), and until it exists orient shows a
  `MCP server not seen: register it` part. The contract and §11.1 are unchanged: the CLI carries
  every operation. FRAMEWORK §6.9, §8.0.2; DEC-155, DEC-258 to DEC-263, CE-177. **Upgrade (at baf3912):**
  register the server once per machine (kit README § 1); a repo whose lockfile sits at its root
  gets no notice.
- **A gate too long for one command is split into parts.** `[gate.parts.<name>]` gives each part
  a `command` and the `scope` it reads; then `[gate] command` stays empty and no scope names
  `readers`. Each part's run records its own row with every scope's id. A scope is covered when
  every part passed on its files (what `commit` checks); `gate run --stale` re-runs only the
  parts not fresh on their scope or on `require`'s, and `gate run --part NAME` the named ones;
  `gate status --require <scope>+parts` is the scope covered and every part fresh, which the
  close (after `gate run --stale`) and the push require. A close's record writes so re-run only
  the parts keyed on a scope holding them. `gate status`, not orient, reports stale parts.
  FRAMEWORK §8.5 G-V1, §6.3 item 7; DEC-296 to DEC-300, CE-181. **Upgrade (at cb56879):** none; a
  single-command `[gate]` works as before.
- **A new principle, P19: a green gate is the whole release decision.** A check only a human
  runs (a `manual` criterion's hand-run driver, a smoke script run by hand, a playtest) is filed
  as a board item to automate it, never accepted as a residual risk; P7, §3.3 and §7.4 point at
  it. Nothing enforces it yet: CE-206 files the lint, and CE-207 the contract's line at the next
  contract bump. FRAMEWORK §1 P19; US-20, DEC-307 to DEC-310, CE-194. No upgrade step.
- **An unverified hazard is a board row labelled `hazard`, and its close resolves it.** A trap
  lives where its lifetime matches: a task's `## Traps` while one task holds it, a board row
  labelled `hazard` (`task set <id> --set labels=[hazard]`) while it is suspected, a register
  entry once confirmed; the orientation note is no longer a home. `task close` (and so `hk close`)
  refuses to close a row labelled `hazard`, in any case, unless the close states a resolution:
  `--residual <risk line>` (confirmed, filed in the register), `--residual none` (fixed or
  dismissed, the message saying which) or a design review that lists a residual; `hk close --scan`
  lists such a row as not closed. The kit's routes gain an `Unverified hazards` entry. FRAMEWORK
  §7.4, §2, §6.3; DEC-50, DEC-311 to DEC-315, CE-29. **Upgrade (at cb362ca):** nothing required; a hazard kept
  in a banner or HANDOFF moves to such a row; copying the `Unverified hazards` route from
  `context.toml.template` is optional.
- **A question is triaged before it reaches the owner.** Derivable from the goals, stories or the
  owner's decisions: one arbiter opinion, then a PROVISIONAL agent decision citing its sources
  with the opinion quoted under `## Second opinion`. Cheap to undo and leaving the direction
  unchanged: decided anyway. The rest is asked, with the arbiter's opinion where no
  recommendation is clear. FRAMEWORK §5.3, §6.2 item 4, §6.5, §6.6, P8; DEC-325, CE-217. The
  contract's Who-decides line waits for the next contract version bump.

## 0.5, from 2026-10-30: changes since the cut

- **A close is one call, and the banner holds durable lines only.** `session close` (MCP
  `session_close`) runs `hk run close` first (`--no-housekeeping` skips it), writes the entry,
  and replaces the banner only when given one (`--banner-file <banner.md> --seen <hash>`), all
  in one commit; it checks everything it would refuse before its first write. Without a banner
  it keeps the one there and its entry says `banner: kept <key>`, which G-W1 now accepts in
  place of a fresh banner key; a repo with no banner yet is refused until the close writes the
  first. `orient` shows the last close's rows, digest and still-owed lines (`Last close`) and the
  last push (`Upstream`), so the banner stops copying them. `session start --continues <key>`
  (MCP `session_start(continues=)`) links the next turn of a conversation to the closed session
  before it, and orient reads the thread. At orient's cap, `Last close` is served after the
  banner and gives way whole rather than cut it; the `Upstream` part's new last-push line (about
  60 bytes) is served before it. A banner is kept only once a close has written it (`banner:
  set`): until then a close without `--banner-file` is refused, and G-W1 fails a `kept` receipt,
  so a banner from before this change cannot be kept with the lines orient now generates.
  **Upgrade (at 2165e3d):** the repo's first close under this engine cuts the banner to its durable lines
  (the repo's purpose, owner rules, lessons, standing facts) and passes it, `session close ...
  --banner-file <banner.md> --seen <hash>` (or `banner set`, then the close): the close refuses
  otherwise. A banner that filled orient to its cap loses its last item to the push line until it
  is cut (`banner set` says when orient cuts it). Drop `hk run close` and `banner set` from the
  close if the repo's own docs list them (running them still works). **Every machine that works
  on the repo needs this engine or later:** an older engine reads a `banner: kept` close as a
  stale banner and fails G-W1. Old banners, ledgers and configs load unchanged (§5.1, §5.5, §6.1,
  §6.3, §8.4 G-W1) — DEC-163, DEC-164, DEC-165, DEC-166, DEC-167, DEC-168, DEC-169, CE-195.
- **No decision index is stored any more.** No write regenerates the decision index file;
  `context-engine decision index` (MCP `decision_index`, now a read) prints the same listing,
  and `context-engine site build <dir>` (MCP `site_build`) builds the records as a static site
  that CI publishes (the engine's own: `.github/workflows/pages.yml`). `hk run close` has no
  index step, MCP `hk_regen_index` is gone, and G-D6 checks nothing in the engine. A
  `context.toml` that still sets `[working] decision_index` loads as before; orient names the
  key and the stored file to remove (§6.5, §8.3 G-D6, §9.3) — DEC-159, DEC-160, CE-185.
- `context-engine coverage` (MCP `coverage`): each component, procedure and guard FRAMEWORK
  names, with its build status (built, deferred, prose-only, open work, done, map only,
  unowned), generated on demand from what G-D12 reads, the board and the guards lint reports;
  never stored, so it cannot go stale (§8.0.2, §8.3 G-D12) — CE-141.
- `doc archive` also archives a doc with frontmatter (the ARCHIVED line first after it, a
  `liveness:` key there turned FROZEN) and other material (moved unchanged), prunes a passage
  with `--lines`, and names each pointer G-D3 newly reports, rewriting none (§7.3) — CE-96.
- G-D3 also checks the backticked file names and repo paths in the docs a new `[guards] paths`
  list names (the kit ships it empty: off), and fails a bare file name that matches several
  files whose texts differ (§8.3) — DEC-113, DEC-114.
- The roster: every role the session delegates, with what it runs as, its model tier, what it
  writes and what it returns, the arbiter on `fable` where the owner asked for it; the kit
  ships the roster as text, not as named agents (§6.6) — DEC-18, CE-39.
- A replaced reconstruction is confirmed by asking the owner again, never by quoting their
  earlier confirmation; `record confirm` refuses the words that confirmed a story the successor
  replaces (§3.2) — DEC-66, CE-102.

## 0.5, 2026-10-23: FRAMEWORK.md cut to what a user needs (CE-93)

**No existing rule changed; one was added** (these release notes, the last line below). The
text was cut to what is needed to understand and use the framework (DEC-49); the text before the
cut is `FRAMEWORK-v0.5-2026-10-23.md`, beside FRAMEWORK.md.
- Every *Not built yet* and *Built so far* marker, and every `(CE-n)`, is gone: build status is
  on the engine's board. A part that a repo adds when it needs it says so through §11.2's
  trigger instead (the deviation register, G-T4, the G-V2 raw-total floors).
- How the engine carries out a rule moved to `docs/engine.md`: how a commit is built when other
  sessions' op lines stay out, the cases where the engine cannot commit, the foreign-commit
  ranges under a rebase, the run ledger's ids, the lock's timeout. `manual-mode.md` already held
  the by-hand form of each.
- Operation detail the runbook already holds was cut to a pointer: what `record retire`,
  `record confirm`, `decision set` and `decision import` check and refuse, case by case.
- Dated incidents, probe notes and regulation clause numbers were cut; the archived copy holds
  them until incidents are records of their own (DEC-47, CE-94).
- §8.3 G-D3 now says what lint does since CE-41: a bare file name resolves to a file git does not
  ignore (CE-89 item 1).
- §6.12 and §8.0 add these release notes, and the upgrade procedure now starts by reading them.

## 0.5, 2026-10-11 to 2026-10-23: rules changed since `FRAMEWORK-v0.5.md` (2026-10-10)

**Who decides and how sessions work**
- Who decides is set by reversibility first: a call cheap to undo is the agent's, recorded
  PROVISIONAL and flagged in the digest (P8, §5.3) — DEC-48.
- The top-level session coordinates: every task, even one, goes to a subagent; checks and
  verification go to agents (§6.6, P11, the contract) — DEC-44, DEC-60, CE-83.
- Ultracode needs no per-request opt-in when it keeps the session's context down; the grant
  lives in the contract (§6.6) — DEC-30.
- A session closes eagerly when its requested work is done (§6.3, the contract) — DEC-31, CE-82.
- Every owner question carries a recommendation when one is cheap to reach (§5.3) — DEC-34.
- "Rituals" are called procedures everywhere (§6) — DEC-39, CE-68.

**Session start, close and the board**
- Session start shows the owner the other open sessions, each with when it last did anything
  (§6.1 item 3) — CE-37, CE-104.
- Clean close step 7 runs lint and `gate status` instead of a second full gate run, and re-runs
  only the scope's readers (§6.3 item 7) — DEC-49 (dedupe-1), CE-92.
- Ranking runs at two cadences: a light reorder at every close, and the full re-rank (§6.14)
  when NEXT holds no task; every open task names its charter goals (§5.2, G-I1) — DEC-64,
  DEC-68, CE-99.
- Closing the NOW item while others stay open says G-W5 is red and asks the owner which item to
  promote (§5.2) — CE-36.
- An owner question closes only through `ask answer`, and an answered question never reopens
  (§5.3) — CE-20, CE-31.
- A delegated ruling ("you decide") is recorded as `actor: owner asked` with `ruled_by` and a
  `## Ruling` section, never as the owner's words; lint G-I3 (§6.5, §8.1) — CE-113.
- A stale session stub is abandoned by `session abandon --stale`, run by start-of-session
  housekeeping after 3 later sessions counted from its last activity (§7.1, G-W11) — DEC-29,
  DEC-69, CE-124.
- Foreign commits are reconciled from the previous session's start head, not the newest ledger
  commit (§6.10 item 2) — CE-65.

**Commits**
- The engine commits its own writes by path, at milestones; every other write goes into the next
  commit (§5.5 rule 4) — DEC-36, CE-45, CE-55.
- A commit takes only the committing session's op lines, plus a line naming a file it carries;
  `--sweep` takes every line (§5.5 rule 4) — CE-125.
- The session's own commits go through `context-engine commit`, which lints what it carries and
  refuses a code path no green gate run covers (§5.5 rule 4, §8.5 G-V1) — CE-55, CE-63, CE-78.
- Agent commits end in one trailer paragraph holding `Session:` and every other trailer (§6.10
  item 1) — DEC-22, CE-64.
- Prose writes (`banner set`, the ledger entry) refuse what lint would fail (§5.5 rule 2) — CE-63.

**Intent records**
- One id form for every id a repo mints, `[A-Z]+-[1-9][0-9]*`; goals are `G-n` (P3) — DEC-33,
  DEC-38.
- Criteria are rows; a criterion's actor is its source's; the chain's guards G-I1, G-I2, G-T1,
  G-T2, G-T6 read the sources `[guards]` names (§3.3, §8.1) — DEC-33, CE-25.
- A story is retired only by `record retire`, and a reconstruction is confirmed only by `record
  confirm` with the owner's words; a replaced reconstruction is confirmed by asking again (§3.2,
  G-I2) — CE-49, CE-58, DEC-66.
- `decision set` and `decision relink` own a decision's own keys and its code links (§6.5) —
  CE-32, CE-35.
- `decision import` keeps every number, renames an id in another prefix keeping the old one as an
  alias, and never loses text silently; an entry with no recorded actor imports as `unrecorded`
  (§6.5, §11.4) — DEC-37, DEC-40, DEC-57, CE-74, CE-98.

**Docs, guards and the gate**
- Docs declare their liveness (G-D4) and typed counts are red outside P5's forms (G-D5) — CE-33.
- Every component, procedure and G-id FRAMEWORK names is owned by a coverage map or a board item
  (G-D12) — CE-30.
- `doc freeze` and `doc archive`; a close refuses while an ACTIVE-PLAN doc it ends is unfrozen
  (§6.7, §7.2, §7.3) — CE-27.
- The scoped gate: each run is recorded against its scopes' content ids, and the code gate runs
  only when the code changed (§8.5 G-V1, §11.1) — CE-78.
- The design review above a threshold, and the residual-risk register with `INV-n` ids (P17,
  P18, §5.2, §7.4, G-W12, G-W13) — DEC-27, CE-23.
- Where CI runs on another platform, its job is also run locally before a push (§6.8) — CE-67.

**Adoption**
- `CLAUDE.md` carries only the kit block, which imports the framework's own contract; a
  `SessionStart` hook in the machine-local settings runs `orient`, merged into an existing file
  only with the owner's yes (§6.9) — DEC-32, CE-38.
- The engine is a pinned, non-editable install in `.context-engine/env/` inside the target repo,
  gitignored (§6.9 step 2) — DEC-41, CE-81.
- The method runbooks (`gate.md`, `sabotage.md`, `fan-out.md`, `release.md`) ship in the kit
  with `procedures.md` and `manual-mode.md` (§7.5) — CE-24, CE-26.
- The engine's Claude Code plugin: a skill per procedure that points at its runbook section
  (§7.5, §11.2) — CE-77.

# The contract's reasons

LIVING, engine repo only: it is not in the kit and no adopter receives it. Why each rule of
[contract.md](contract.md) exists, and how that is known: one section per rule, in the contract's
order. The rules are in the contract, which is loaded every session and kept terse (P1); nothing
here restates one. The site shows each rule with its section under it (CE-331, DEC-436).

Each section opens with its `rule:` line, the rule's first words as the contract has them; a rule
that leads with bold text takes it as the heading, and `tests/test_contract_why.py` keeps the two
in step. A rule with no bold lead has a heading derived here, marked by a `lead:` line (the 0.7
text gives such rules real leads, CE-330). A rule added or reworded changes its section in the same
commit.

- **known:** as in `docs/framework/principles-why.md`: READ, a failure or near miss found in a
  record and read first-hand; REASONED, an argument where no record was found; IMPORTED, prior art.
- **record:** where the story is: a decision, story or task by id, or a file by path. Ids and
  paths are the engine repo's (`context-engine why <id>`).

## The engine runs from its own environment and is never installed into this repo's

- **rule:** The engine runs from its own environment and is never installed into this repo's.
- **known:** READ

An engine installed into a repo's own environment shares that repo's dependency pins, so an
upgrade of one can break the other, and a repo that adopts the framework would have to carry the
engine's dependencies. Run from its own environment and pointed at the repo, the engine is
replaced without touching the repo, and the repo needs nothing but files.

- **record:** DEC-1, own repo, own environment.

## The MCP server is optional

- **rule:** The MCP server is optional (FRAMEWORK §11.1: not in the minimum set until the §8.0.3
- **known:** READ; that the CLI loses nothing: REASONED

A rule that needs a server registered per machine cannot be the minimum set: a fresh machine, a
CI runner and a harness with no MCP all run the framework. The CLI carries every operation, so a
missing server costs a convenience, never a capability. The server remembers the key and actor
after `session_start`, which is why that call comes first.

- **record:** DEC-25, an unset-up server is set up by the agent; DEC-155 and DEC-258, how setup and
  orient name it; CE-77, the plugin that now carries it.

## To register it, once per machine

- **rule:** To register it, once per machine: `claude mcp add --scope local context-engine --
- **known:** READ

The registration holds this machine's interpreter path, so committing it would break every other
checkout; it is stored in the user's own settings, local scope. A running harness reads its
servers at start, which is why the owner is asked to restart. Where the plugin is installed it
brings the server and this step is not needed (CLAUDE.md names the plugin).

- **record:** DEC-263, the mark is machine state; DEC-360, the plugin enabled here; CE-261.

## Gate

- **lead:** derived; the paragraph has no bold lead (the 0.7 text adds one)
- **rule:** This repo's own test command, as `CLAUDE.md` § Gate names it, then
- **known:** READ; that the readers list is enough: REASONED

Code that is committed unrun is how a red tree reaches the next session. The gate is named in
`CLAUDE.md`, not the contract, because the command is the repo's. Running it only when its scope's
content changed is what keeps a records-only commit cheap, and the receipt against the scope's
content id is what lets `commit` refuse an unproven code path. Files the scope leaves out are the
cost of that saving: a test that reads one is a reader and re-runs on its own, or a hand edit
slips past. The commit step runs no gate itself so that a commit stays an act of recording.

- **record:** CE-78, the scoped gate; DEC-11, the sabotage mandate the closing sentence cites;
  CE-306 and DEC-430, the targeted `--tests` commit route; CE-10, CI as the same gate on a clean
  checkout; `docs/runbooks/gate.md`.

## Session start

- **rule:** **Session start:** a `SessionStart` hook (`context-engine init` writes it to
- **known:** READ

Agents lose context at startup, resume, `/clear` and compaction, so orient is printed by a hook,
not remembered. A key is kept after any of those: starting a second session shows the owner a
phantom open session and splits the op log. A hook that fails prints nothing, so the rule says to
tell the owner when it is missing. Housekeeping comes first because its results change what orient
shows; the owner sees the other open sessions before work begins so they can stop one that
collides; batons and pause records are work already promised.

- **record:** DEC-163, close eagerly with no long-lived session; US-16, open sessions shown to the
  owner at session start; `docs/runbooks/procedures.md`.

## Close eagerly

- **rule:** **Close eagerly.** As soon as every task the owner asked for is done, run the
- **known:** READ

Conversations are ephemeral: a session that waits to be told to close may never be, and its
state, summary and open questions are lost with it. Closing in the same turn, before the final
reply, puts what is left for the owner (an answer, a check, a push) in the digest where they will
see it. A follow-up after a close is a new session, linked with `--follows` where it fixes what
the close left.

- **record:** DEC-31, a session closes by default when its requested work is done; DEC-163;
  US-21, close eagerly fits ephemeral conversations; US-25, close before push.

## Other procedures

- **lead:** derived; the paragraph has no bold lead (the 0.7 text adds one)
- **rule:** Every other procedure (intake, clean close, pause, resume, push and CI, reconciling
- **known:** READ

Every procedure's steps live in one runbook and every operation's by-hand form in another, so the
contract holds a pointer, not a second copy (P1). The by-hand form exists because the engine is
software and will refuse or fail: the step is then done from the runbook and the engine fixed.
A refusal with a sensible remedy is the engine working, so the remedy is followed.

- **record:** DEC-7, dogfood manual mode; DEC-20, every programmatic process has a by-hand
  fallback; US-11, rituals without Python; `docs/runbooks/manual-mode.md`.

## Ultracode

- **rule:** **Ultracode** (the `Workflow` tool, multi-agent orchestration) needs no per-request
- **known:** READ

Asking the owner to opt in each time spends their scarcest attention (P8) on a call that is cheap
to undo. The standing approval is bounded by its purpose: it is for keeping the session's own
context and tokens down, so work that is coupled, or a single check, is not split up to look
parallel. What decides the split is the work's shape.

- **record:** DEC-17, ultracode has standing approval when used to keep the session's context
  down; DEC-16.

## The coordinator

- **rule:** **The coordinator:** the top-level session coordinates and does not do the work itself.
- **known:** READ; the tier of each agent: READ

A session that does the work fills its context with it and cannot then hold the owner's thread.
So the top level coordinates, each task goes to an agent that can persist, and a different agent
verifies: the agent that did the work is the worst judge of it. Persisting as it goes means a
session that dies loses nothing. Owner words are recorded by the coordinator because only it
holds the transcript; the final call on a verdict is its, read from the report. Tasks that touch
the same files go to one agent, since two writers on one file lose edits.

- **record:** DEC-16, DEC-44, DEC-60, the coordinator runs every task through a subagent; DEC-173
  and DEC-326, sonnet builders under an opus verifier; DEC-369, the tiers; CE-210 and CE-221, what
  `docs/runbooks/fan-out.md` says of refused writes and running agents.

## Who decides

- **rule:** **Who decides** (FRAMEWORK P8): a call that is cheap to undo, in time and tokens, is the
- **known:** READ

The owner's attention is the scarcest resource (P8), so a call the agent can undo cheaply is the
agent's: recorded PROVISIONAL under its own actor and flagged in the digest, not asked. What
cannot be undone, a push, a release, a published tag, deleting untracked files, is the owner's.
A delegated call is still its maker's: recording it as the owner's would put words in the owner's
mouth, which the record's whole worth rests on not doing.

- **record:** DEC-22, commits and pushes ask before every push; DEC-394, an agent's call is
  reviewed by the arbiter or the owner and the acceptance recorded as such; US-24, questions carry
  a recommendation.

## Decision status

- **rule:** **Decision status** (FRAMEWORK §6.5): a decision in the owner's own words is born
- **known:** READ

A decision made in the owner's words awaits nothing, so it is born ACCEPTED. An agent's call stays
PROVISIONAL until reviewed, so a reader can tell which of the decisions in the log the owner has
seen. `decision accept` is the only door to ACCEPTED, because accepting by hand or by `decision
set` would leave no record of who reviewed it. BUILT is for what a task carried out.

- **record:** DEC-187; DEC-394; DEC-436, an owner decision born ACCEPTED.

## Do not use `fable` subagents unless the owner asks for them or they are really necessary

- **rule:** **Do not use `fable` subagents unless the owner asks for them or they are really
- **known:** READ

The fable tier costs the most per token, and fanned out it multiplies that cost for work the
cheaper tiers do. It is kept for a decision the cheaper tiers cannot make (an arbiter's call), and
then in one capped reader.

- **record:** DEC-18, avoid fable subagents unless requested or necessary; DEC-369.

## Commit by path

- **lead:** derived; the bullet has no bold lead (the 0.7 text adds one)
- **rule:** Commit by path, through `context-engine commit <paths> -m "<message>"`, which takes this
- **known:** READ

Several sessions share one working tree. `git add -A` and `git stash` take or hide another
session's work. A path-scoped commit takes only what the committing session owns, and the op lines
the engine keeps for each session ride in the same commit, so the log and the files agree
(CE-45). The engine says which lines it left behind so a skipped one is seen.

- **record:** CE-45, commit the op log with every commit; DEC-22.

## Agent commit trailers

- **lead:** derived; the bullet has no bold lead (the 0.7 text adds one)
- **rule:** An agent commit's message ends in one trailer paragraph: `Session: <key>` with every
- **known:** READ

Git reads trailers only from a commit message's last paragraph, so a `Session:` line anywhere else
leaves the commit foreign to the tools that group commits by session. One paragraph, no blank line
among the trailers, nothing after. The engine adds them itself on every commit it makes, so the
rule matters for the by-hand path.

- **record:** CE-64, agent commit messages put `Session:` outside git's trailer paragraph, fixed;
  DEC-170, DEC-171 and DEC-172, the engine's trailers.

## Push

- **lead:** derived; the bullet has no bold lead (the 0.7 text adds one)
- **rule:** Push (§6.8): gate before every push; push only with permission; a push the owner asks
- **known:** READ

A push cannot be taken back and publishes to others, so it is the owner's (DEC-22). A red gate
pushed is a red CI run for everyone. The push comes after the clean close so the pushed history
carries the close. A CI watcher keyed on the commit hash is what turns "pushed" into "known good":
a push is not done until a run on that commit has reported, and the watcher only watches so that
it cannot change what it reports on.

- **record:** DEC-22; US-25; US-18, CI divergence replicated locally; DEC-405, `gate run --push`
  skips a covered local gate; `docs/runbooks/release.md`.

## Delegating, persisting, watching and building in rounds

- **lead:** derived; the bullet has no bold lead (the 0.7 text adds one)
- **rule:** How to delegate, persist, watch and build in rounds (§6.6): `docs/runbooks/fan-out.md`.
- **known:** READ

The mechanics of delegation are long and change with the harness, so the contract points at the
runbook that holds them (P1) and carries only the rules that must be loaded: who coordinates, who
verifies.

- **record:** DEC-60; CE-210; CE-221; CE-279, a gate longer than an agent can wait still runs.

## Never hand-edit what an operation owns

- **lead:** derived; the bullet has no bold lead (the 0.7 text adds one)
- **rule:** Never hand-edit what an operation owns: `body_sha`, `type`, `id`, a board item's
- **known:** READ

A field an operation owns is kept consistent by that operation: the hash seals a body, the state
is moved with the board, an append-only text is never rewritten (P2). A hand edit passes silently
until lint or a later reader meets two disagreeing copies. Lint catches most of it; the rule
covers the rest, and the by-hand runbook says how each field is changed when the engine is
unavailable.

- **record:** DEC-187, a board item whose status contradicts its state;
  `docs/runbooks/manual-mode.md`.

## Never reuse or renumber an id

- **lead:** derived; the bullet has no bold lead (the 0.7 text adds one)
- **rule:** Never reuse or renumber an id.
- **known:** READ

An id is cited from other records, commits and the owner's memory. Reusing one makes every old
citation point at a different thing without any failure to show it; renumbering breaks every link.
Stable ids are principle P3.

- **record:** DEC-7, the id prefixes, as CLAUDE.md cites it; P3 in `docs/framework/FRAMEWORK.md`.

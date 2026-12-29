# The contract's reasons

LIVING, engine repo only: it is not in the kit and no adopter receives it. Why each rule of
[contract.md](contract.md) exists, and how that is known: one section per rule, in the contract's
order. The rules are in the contract, which is loaded every session and kept terse (P1); nothing
here restates one. The site shows each rule with its section under it (CE-331, DEC-436).

Each section opens with its `rule:` line, the rule's first words as the contract has them; a rule
that leads with bold text takes it as the heading, and `tests/test_contract_why.py` keeps the two
in step. Every rule leads with bold text, so grepping this file for `## ` and that text finds the
one section that answers it (DEC-452). A rule added or reworded changes its section in the same
commit.

- **known:** as in `docs/framework/principles-why.md`: READ, a failure or near miss found in a
  record and read first-hand; REASONED, an argument where no record was found; IMPORTED, prior art.
- **record:** where the story is: a decision, story or task by id, or a file by path. Ids and
  paths are the engine repo's (`context-engine why <id>`).

## The engine runs from its own environment and is never installed into this repo's

- **rule:** The engine runs from its own environment and is never installed into this repo's (§6.9).
- **known:** READ; the actor's narrowing: REASONED

An engine installed into a repo's own environment shares that repo's dependency pins, so an
upgrade of one can break the other, and a repo that adopts the framework would have to carry the
engine's dependencies. Run from its own environment and pointed at the repo, the engine is
replaced without touching the repo, and the repo needs nothing but files. The actor it commits is
part of the record: a raw API id puts a vendor's build string into every committed line and splits
one model into many in a trial, so the engine commits a normalized name and the exact id stays in
the clone. Some owners want less in public history (a role, not a model), and the repo's own rules
may narrow it, as they may any rule here.

- **record:** DEC-1, own repo, own environment; ASK-37 (audio-workspace item 8: actor strings put
  model ids into committed records), answered by DEC-324 (option D: the normalized name, which
  `CLAUDE.md` may narrow); DEC-427 and CE-216, the engine half; CE-305, this clause.

## The plugin is strongly recommended

- **rule:** **The plugin is strongly recommended** in Claude Code (§6.9; kit README § Claude Code
- **known:** READ; that the CLI loses nothing: REASONED

Set-up done per machine cannot be the minimum set: a fresh machine, a CI runner and a harness with
no MCP all run the framework, and the CLI carries every operation, so a session without the plugin
loses a convenience, never a capability. The 0.6 contract told every agent to register the MCP
server by hand and then ask for a restart; two onboarded repos asked the owner for both, though the
plugin brings the server. So 0.7 names the plugin first, says there is nothing to do where it is
loaded, and keeps `claude mcp add` only for where the plugin cannot be installed. One install
brings the hook, the server and the subagent types with the repo's pinned engine and no machine
paths. A second server beside the plugin's starts twice; its hook needs no care, since it stays
quiet beside the hook `init` writes.

- **record:** DEC-461 (owner: "I thought this was all handled by the plugin"); DEC-395 (owner:
  "isn't the mcp obsoleted by the plugin? ... I would call using the plugin strongly
  recommended"); DEC-360, the plugin enabled everywhere; CE-77, CE-261, CE-280, CE-346.

## Multi-line text goes through a file

- **rule:** **Multi-line text goes through a file** (§6.2): write a commit message, owner words
- **known:** READ

A quoting form typed in the other shell does not fail: Bash reads a PowerShell here-string as a
literal `@` and a quote, so the command exits 0 and the damage (a commit titled `@`, owner words
with mangled quotes) surfaces later, in history that cannot quietly be rewritten. Writing the text
with a file tool and passing the file takes the shell out of the path; picking the shell first
catches the rest.

- **record:** CE-223; adhoc's layer-2 note (owner paste, 2026-11-10): a PowerShell here-string used
  in Bash gave a commit message of just `@`; `docs/evidence/adhoc-layer2-feedback-2026-11-10.md`
  (item 5); `docs/runbooks/manual-mode.md` § context-engine commit.

## The gate

- **rule:** **The gate** (§11.1) is this repo's own test command, as `CLAUDE.md` § Gate names it,
- **known:** READ; that the readers list is enough: REASONED

Code that is committed unrun is how a red tree reaches the next session. The gate is named in
`CLAUDE.md`, not the contract, because the command is the repo's. Running it only when its scope's
content changed is what keeps a records-only commit cheap, and the receipt against the scope's
content id is what lets `commit` refuse an unproven code path. Files the scope leaves out are the
cost of that saving: a test that reads one is a reader and re-runs on its own, or a hand edit
slips past. The commit step runs no gate itself so that a commit stays an act of recording.

0.7 splits the cadence. A commit that waits on the whole gate waits up to an hour or more (931 to
6620 s, measured 2026-12-10), so commits get batched and a session that dies loses the batch. The
change's own tests and the readers take minutes and still catch what the change broke, and
`commit` takes such a run only where it names each changed test file. The whole gate keeps what
they cannot: a batch's end, a change that outgrew its tests, and every push, since a push is what
other clones and CI pull and a targeted run proves only the files it named. Between pushes it is
nagged for, not forced: a day of small changes may sum to very little. A check only a human runs is
skipped the day nobody runs it, so it is filed to automate (P19). A guard never seen red may check
nothing (P20, which P7 now points to).

Where the whole gate runs is the repo's choice, because CI minutes are. A public repo on free
runners can let CI run all of it, so a local whole run would only repeat it; a private repo with
limited minutes can run a few checks there, and those must not pass for the gate. So CI counts only
where the repo declares it, never because a workflow file exists.

- **record:** CE-78, the scoped gate; DEC-11, the sabotage mandate; CE-306 (e836a5f) and DEC-430,
  the targeted `--tests` commit route; DEC-428 (owner: "rely on tests for task completion
  otherwise"); DEC-412, a quick check per commit, the full gate per batch and per push; DEC-443,
  nag, never force; DEC-22, DEC-405 and DEC-435, the whole gate is the push's; CE-10, CI as the
  same gate; DEC-458, DEC-464 and
  CE-339, CI as the whole gate, by opt-in only; US-20, CE-194,
  CE-207 and DEC-310, the P19 sentence; CE-222;
  ASK-73 (the run times, in its body);
  `docs/evidence/ci-divergence-2026-10-13.md`; `docs/runbooks/gate.md`.

## Session start

- **rule:** **Session start** (§6.1): a `SessionStart` hook (`context-engine init` writes it to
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

- **rule:** **Close eagerly** (§6.3). As soon as every task the owner asked for is done, run the
- **known:** READ

Conversations are ephemeral: a session that waits to be told to close may never be, and its
state, summary and open questions are lost with it. Closing in the same turn, before the final
reply, puts what is left for the owner (an answer, a check, a push) in the digest where they will
see it. A follow-up after a close is a new session, linked with `--follows` where it fixes what
the close left. If every close had to run the whole gate, a small change would cost an hour and
sessions would stop being cheap; so the close states which tier it rests on, the next session
knows what it inherits, and a red or partial close is allowed because it says what is owed.

- **record:** DEC-31, a session closes by default when its requested work is done; DEC-163;
  US-21, close eagerly fits ephemeral conversations; US-25, close before push; ASK-73 (owner,
  2026-12-11a: "I feel like the full gate is for push, not commit or close"); DEC-435, the close
  states its tier; DEC-443; CE-309 (1f63fb4), `session close` checks the tier.

## Every other procedure

- **rule:** **Every other procedure** (FRAMEWORK P16) has its steps in order, each with its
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
- **known:** READ; the tier of each agent: READ; the size floor: IMPORTED

A session that does the work fills its context with it and cannot then hold the owner's thread.
So the top level coordinates, each task goes to an agent that can persist, and a different agent
verifies: the agent that did the work is the worst judge of it. Persisting as it goes means a
session that dies loses nothing. Owner words are recorded by the coordinator because only it
holds the transcript; the final call on a verdict is its, read from the report. Tasks that touch
the same files go to one agent, since two writers on one file lose edits. A two-line fix costs
more to brief, delegate and verify than to make, and 0.6 had no exception, so repos narrowed the
rule in their own `CLAUDE.md`; 0.7 names the size floor (§6.6) as the one exception.

- **record:** DEC-16, DEC-44, DEC-60, the coordinator runs every task through a subagent; DEC-173
  and DEC-326, sonnet builders under an opus verifier, and the size floor; DEC-369, the tiers;
  CE-210 and CE-221, what `docs/runbooks/fan-out.md` says of refused writes and running agents;
  CE-219, the floor in §6.6 and P11; CE-228, this bullet; DEC-310, why it waited.

## Every subagent starts as a type without the tools only the top level uses

- **rule:** **Every subagent starts as a type without the tools only the top level uses** (§6.6)
- **known:** READ

A subagent's tools come from its own type, not its parent's: started on the general type it loads
every tool the top level has, a remote-control bridge's among them, and pays for their definitions
on every call. Measured 2026-11-26: a general-purpose child started at 79,793 first-call tokens, a
worker child at 39,734. The plugin's hooks pick the worker type; without the plugin, the sentence
is all there is.

- **record:** CE-261, the worker type, its hooks and the measurement, with
  `docs/evidence/worker-hooks-spike-2026-11-26.md`; CE-259, what a start loads; DEC-358 (owner:
  "It needs to be used for sub sub agents recursively too"); CE-262, this line.

## Who decides

- **rule:** **Who decides** (FRAMEWORK P8): a call that is cheap to undo, in time and tokens, is the
- **known:** READ

The owner's attention is the scarcest resource (P8), so a call the agent can undo cheaply is the
agent's: recorded PROVISIONAL under its own actor and flagged in the digest, not asked. What
cannot be undone, a push of `main`, a release, a published tag, deleting untracked files, is the
owner's.
A delegated call is still its maker's: recording it as the owner's would put words in the owner's
mouth, which the record's whole worth rests on not doing.

- **record:** DEC-22, commits and pushes ask before every push; DEC-470, a branch needs no
  permission; DEC-384, an agent's call is
  reviewed by the arbiter or the owner and the acceptance recorded as such; US-24, questions carry
  a recommendation.

## Triage before raising

- **rule:** **Triage before raising** (§5.3): a question the owner's recorded intent settles (a
- **known:** READ

A question whose answer the records already hold spends the owner's time, the scarcest there is,
and the work waits while it is spent; a question filed as a bare title costs readers far more to
reconstruct. So a question is triaged first: derived from the owner's own records when a second
opinion agrees, decided anyway when cheap to undo, and raised only otherwise, with context and a
recommendation. The principles alone do not ground a derivation: they are the framework's, not the
owner's intent for this repo. A decision the owner deferred settles nothing either: they may have
had something more to weigh, so it counts as no decision, the arbiter may read the opinion in it,
and the owner is asked to resolve it.

- **record:** US-24; DEC-325 (audio-workspace D-413); CE-217, FRAMEWORK §5.3; DEC-336, what an
  owner-authored source is; DEC-416, every question goes up the ladder first; CE-229, this line;
  DEC-460 (call 4) and CE-344, a deferred decision is no source;
  audio-workspace's context-engine feedback item 3 (2026-11-06: about 135k tokens per agent to
  rebuild a question's context).

## Decision status

- **rule:** **Decision status** (§6.5): a decision in the owner's own words is born ACCEPTED,
- **known:** READ

A decision made in the owner's words awaits nothing, so it is born ACCEPTED. An agent's call stays
PROVISIONAL until reviewed, so a reader can tell which decisions a reviewer has seen. 0.6 named
only the owner as reviewer, while FRAMEWORK §6.5 and P8 already let the arbiter review most calls
under a fixed list; naming both, and that `decision accept` records who accepted, keeps an
arbiter's acceptance from reading as the owner's. `decision accept` is the only door to ACCEPTED,
because accepting by hand or by `decision set` would leave no record of who reviewed it. BUILT is
for what a task carried out.

- **record:** CE-187, owner decisions born ACCEPTED; DEC-342, the arbiter reviews under the
  three-tier list; DEC-384, the arbiter accepts itself, so the record names it; DEC-389 and
  DEC-390, the list stands, the contract reworded at its bump; DEC-394; CE-237, an arbiter's
  acceptance never reads as the owner's; CE-302, this rewording.

## Do not use `fable` subagents unless the owner asks for them or they are really necessary

- **rule:** **Do not use `fable` subagents unless the owner asks for them or they are really
- **known:** READ

The fable tier costs the most per token, and fanned out it multiplies that cost for work the
cheaper tiers do. It is kept for a decision the cheaper tiers cannot make (an arbiter's call), and
then in one capped reader.

- **record:** DEC-18, avoid fable subagents unless requested or necessary; DEC-369.

## When in doubt, escalate

- **rule:** **When in doubt, escalate** (§6.6): a close call, an unclear requirement or a verifier
- **known:** READ

An unsure agent that guesses ships a coin flip; one that asks the owner first spends the scarcest
attention on a call a stronger model could settle. One tier up at a time, each step one agent,
keeps the cost bounded and leaves the owner as the arbiter of last resort. Doubt is named (a close
call, an underspecified requirement, a verifier split) so that slowness is not mistaken for it.

- **record:** DEC-411 (owner: "when in doubt escalate is a good rule of thumb; sonnet to opus and
  opus to fable and fable to (for now) me"); DEC-18, fable as one capped reader; DEC-369, the
  tiers; DEC-416; CE-296; `docs/evidence/engine-feedback-2026-12-06.md` § AH3.

## Commit on a green gate whenever the session changed something

- **rule:** **Commit on a green gate whenever the session changed something** (FRAMEWORK P9), by
- **known:** IMPORTED; by path: READ

A green tree left uncommitted is a resume point that a crash, a concurrent session or a reboot
can take away, and once a code commit's gate is its own tests, a commit costs minutes, not an
hour.

Several sessions share one working tree: `git add -A` and `git stash` take or hide another
session's work, so a commit takes only the paths it is given, with the op lines that name them,
whoever wrote those, so the log and the files agree. Until late in 0.6 a path commit also took the
session's other lines, which name files it does not carry. The engine says which lines it left
behind so a skipped one is seen.

Owner words and decisions were each a commit of their own, a third of all commits, because a session
that died once left some uncommitted for two days. They now wait for the session's next commit or
the turn's end, and whatever session comes next commits what one left (CE-363).

- **record:** the owner's global `CLAUDE.md` § Not yet in the framework ("a green tree is the
  cheapest resume point"), audited as R30 in `docs/evidence/global-claude-md-audit-2026-11-07e.md`
  § 3; CE-214, move it into the kit; CE-45, commit the op log with every commit; CE-335, a path
  commit takes only the lines naming its paths; DEC-22.

## An agent commit's message ends in one trailer paragraph

- **rule:** **An agent commit's message ends in one trailer paragraph** (§6.10): `Session: <key>`
- **known:** READ

Git reads trailers only from a commit message's last paragraph, so a `Session:` line anywhere else
leaves the commit foreign to the tools that group commits by session. One paragraph, no blank line
among the trailers, nothing after. The engine adds them itself on every commit it makes, so the
rule matters for the by-hand path.

- **record:** CE-64, agent commit messages put `Session:` outside git's trailer paragraph, fixed;
  DEC-170, DEC-171 and DEC-172, the engine's trailers; SAID-48, a commit may name the model or not
  (a cloud session is told both to name it and never to, and agents lost time on it).

## Push

- **rule:** **Push** (§6.8): a branch other than `main` is pushed without asking, since that is how
- **known:** READ

A push to `main`, a tag or a release cannot be taken back and publishes to others, so it is the
owner's. A branch can be deleted, and pushing it is how CI runs the code, so asking first would only
stall the run (owner: "pushing to a branch shouldn't need my say so, since that's how code is
run"; a branch is read as any branch but `main`). A repo with limited CI minutes may still
hold branch pushes, and says so in its own rules. A red gate pushed is a red CI run for everyone.
The `main` push comes after the clean close so the pushed history carries the close.
A CI watcher keyed on the commit hash is what turns "pushed" into "known good", and it only
watches so that it cannot change what it reports on. A release cannot follow the close-then-push
order: its tag must name a commit already pushed and green on CI, while the release session's own
`HEAD` holds its open stub. So the tag is the one push made while open, on an older commit.

Where CI is the whole gate the commit reaches CI's branch before `main`, so `main` never holds a
commit nothing has proved.

A name that starts with the task's id says what a branch is for without opening it, and a branch
deleted when done leaves only live work in the list. An old branch used again mixes two tasks and
starts behind `main`. All three are strong recommendations, with no guard.

- **record:** DEC-518, branch names and cleanup; DEC-470, a branch needs no permission;
  DEC-471, a branch is any but `main`; DEC-22;
  US-25; US-18, CI divergence
  replicated locally; DEC-405, `gate run --push` skips a covered local gate; DEC-458, DEC-464 and
  CE-339, CI's branch first; DEC-417 and DEC-431, the release tag's exception
  (`docs/evidence/fable-rulings-ask63-2026-12-08.md`); CE-301, the runbooks and FRAMEWORK §6.8;
  `docs/runbooks/release.md`.

## Engine feedback goes to the engine's issues

- **rule:** **Engine feedback goes to the engine's issues** (§6.12): trouble with the engine
- **known:** READ; that issue text is untrusted: REASONED

Each repo used to keep its feedback in a file of its own, and somebody had to visit every repo to
collect it; a repo set up without the file had nowhere to put any. One public list reaches the
engine from any machine, and the examples end up public anyway, as the reasons behind the rules.
Public is also why the limits are here and not only in the runbook: a post cannot be taken back,
and engine output carries machine paths, ids and titles. Code that is already public gains nothing
from being sanitized. Anyone can open an issue on a public repo, so its text is data to check.

- **record:** DEC-479 (owner: "avoid pii and only mention code details if the repo is already
  public"); US-28, every adopting repo has feedback set up; CE-274, the rule and its steps; CE-193,
  the pick-ups by hand it replaces.

## How to delegate, persist, watch and build in rounds

- **rule:** **How to delegate, persist, watch and build in rounds** (§6.6):
- **known:** READ

The mechanics of delegation are long and change with the harness, so the contract points at the
runbook that holds them (P1) and carries only the rules that must be loaded: who coordinates, who
verifies.

- **record:** DEC-60; CE-210; CE-221; CE-279, a gate longer than an agent can wait still runs.

## Keep the backstory out of code and rules

- **rule:** **Keep the backstory out of code and rules** (FRAMEWORK P22): a comment or docstring
- **known:** READ

Stories told in comments load into every session that opens the file, are overwritten by the next
edit and so lost, and mislead cheaper agents looking for what the code does now. Kept in a task or
a decision, the story survives the edit and costs nothing until someone asks why; the name in the
comment is the way there.

- **record:** DEC-453 (owner: "all the stories should be in the task comments and not in the
  codebase"); DEC-454 and CE-334, the principle; P22 in `docs/framework/principles-why.md`.

## Never hand-edit what an operation owns

- **rule:** **Never hand-edit what an operation owns** (§8.0.1): `body_sha`, `type`, `id`, a
- **known:** READ

A field an operation owns is kept consistent by that operation: the hash seals a body, the state
is moved with the board, an append-only text is never rewritten (P2). A hand edit passes silently
until lint or a later reader meets two disagreeing copies. Lint catches most of it; the rule
covers the rest, and the by-hand runbook says how each field is changed when the engine is
unavailable.

- **record:** DEC-187, a board item whose status contradicts its state;
  `docs/runbooks/manual-mode.md`.

## Never reuse or renumber an id

- **rule:** **Never reuse or renumber an id** (FRAMEWORK P3).
- **known:** READ

An id is cited from other records, commits and the owner's memory. Reusing one makes every old
citation point at a different thing without any failure to show it; renumbering breaks every link.
Stable ids are principle P3.

- **record:** DEC-7, the id prefixes, as CLAUDE.md cites it; P3 in `docs/framework/FRAMEWORK.md`.

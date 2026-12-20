# The principles' reasons

LIVING. Why each principle of FRAMEWORK §1 exists, and how that is known: one section per
principle, in number order. The principles themselves are in
[FRAMEWORK.md](FRAMEWORK.md#1-principles), which links each one to its section here; nothing here
restates a rule (P1).

The owner asked for "motivating stories behind them, like the laws in platos magnesia"
(DEC-348). In Plato's *Laws* (Book IV) a law opens with a preamble: persuasion set before the
command, mostly argument, addressed to a free citizen who is to be convinced rather than only
ordered. Each section here is such a preamble, saying what goes wrong without the principle and
for whom, followed by where its story is told:

- **known:** how the reason is known, in P4's words. READ: a failure or a near miss found in a
  record and read first-hand. REASONED: an argument, where no record of the failure was found.
  IMPORTED: prior art taken on deliberately. A clause on a different footing from the rest is
  named after a semicolon.
- **record:** where the story is. The narrative stays in its own record (P1): a decision, story
  or task here (by id), an evidence doc or the ledger (by path), or a file or commit in another
  of the owner's repos, cited by repo, path and date. Those repos are zanzibar
  (graph-reachability-zanzibar-index), audio-workspace, and adhoc (adhoc-microphone-array). What
  the owner recalls and no record holds is cited as "owner recalls (DEC-348)", UNVERIFIED.

The owner, on how much is recorded: "It's likely true that many failures were not recorded, but
as far as I recall just about everything has a motivating incident or near miss" (DEC-348). A
principle added or reworded changes its section here in the same commit (FRAMEWORK §6.12), and
`tests/test_principles.py` keeps the two in step. Ids and paths are the engine repo's
(`context-engine why <id>`).

## P1. One home per statement

- **known:** READ

When a statement lives in two places, each copy is edited on its own day, and soon they disagree.
The reader who finds one cannot tell whether it is the live one, and the writer who fixes one does
not know the other exists. A pointer cannot rot that way: it is right or visibly broken, and a
link guard can tell which.

- **record:** zanzibar docs/gate-runbook.md, its counts table as found on 2026-08-11: "it still
  said `MIN_CONF_ALL` 465 and `MIN_TESTS_ALL` 762 while the tree was at 494 and 857".
- **record:** zanzibar docs/README.md § 1, One home per statement (commit df824b8, 2026-08-16):
  "Duplication is not redundancy — the copies rot independently, and the reader cannot tell
  which one is live."

## P2. Change mode and liveness

- **known:** READ; whether it is kept current: REASONED

A reader acts on what a page says, so it must be able to tell a page kept true from one that
records a day: a dated note read as current leads it wrong. A writer must know what an edit may
do: a page that should be replaced but is added to instead grows a layer at every update, until
the same fact stands in it at several ages. Saying how a file changes tells the writer; saying
whether it is kept current tells the reader.

- **record:** zanzibar docs/history/handoff-redesign-2026-08.md § 1, Diagnosis (measured
  2026-08-16): "The growth mechanism is append-layering: updates arrive as new dated layers
  instead of edits in place, so the same fact is stated 3–4 times at different ages".
- **record:** zanzibar docs/README.md § 2, Freeze at landing (undated), the liveness rule's
  argument: a design doc that still says "nothing in the repo was modified" months after the leg
  landed "is the failure this rule prevents".
- **record:** owner recalls (DEC-348), UNVERIFIED: docs that recorded the gate's status, test
  counts included, and task progress; and, long ago, a single handoff doc.
- **record:** CE-255: reading liveness from git history instead, now that the engine writes the
  records, is a later redesign.

## P3. Stable ids

- **known:** REASONED; cited only once it exists or is reserved: READ

An id is a promise to every record that cites it. Append-only ledgers, frozen copies, test
docstrings and commit messages cannot be edited to follow it, so reuse or renumber one and each of
those citations quietly names something else, with nothing to show the change. The same promise is
why an id is written only once it is real: a guessed next number holds only until someone else
takes it. This is the practice issue trackers such as Jira already follow, carried to every kind
of record.

- **record:** zanzibar docs/history/handoff-redesign-2026-08.md § 2, item 5 (2026-08-16), the
  argument: "Ids are carried forward forever and never reused".
- **record:** zanzibar docs/history/session-log.md, 2026-08-31, a near miss the rule caught: "I
  first filed the new row as `P16`, which already exists".
- **record:** `docs/evidence/adhoc-feedback-2026-10-21.md` items 31 and 32 (adhoc): linked tasks
  cited each other's ids before the ids existed, and an append-only log entry guessed the next
  decision's number; CE-105 and CE-119 followed.
- **record:** the owner (DEC-348): standard practice inherited from Jira-like trackers.

## P4. Provenance

- **known:** READ

A claim with no author, no date and no word on how it is known cannot be weighed. The next reader
either trusts it as if it were checked or pays again to find out, and when two agents disagree
there is nothing to reconcile them by but a vote. Saying who, when and how costs a few words at
writing time and saves the reader the whole inquiry.

- **record:** zanzibar CLAUDE.md, SCOUTING IS A DELIVERABLE (user instruction 2026-09-13g):
  "Label every claim by provenance: first-hand READ, REASONED, or UNVERIFIED".
- **record:** zanzibar docs/history/session-log.md, 2026-09-18: two finder agents and four
  skeptics disagreed; "all four skeptics said false. Reconciled, not averaged".
- **record:** `docs/evidence/adhoc-feedback-2026-10-21.md` items 24 and 35 (adhoc): a decision
  taken on the owner's delegation was stamped as the owner's, and a free-text actor let one agent
  sign under several names.

## P5. Generated numbers, dated measurements

- **known:** READ

A count typed into prose is true on the day it is typed, and nothing on the page says which day
that was. The tree moves on and the number does not, and a later reader, finding it in a doc that
looks careful, takes it as current. What the tree can count, a tool counts; what was measured
carries its date, so the reader can tell how old it is.

- **record:** audio-workspace docs/decisions/D-42 (2026-07-30): a runbook "asserting 974 node
  tests against a tree measuring 1020" that another doc called the most reliable; "Undated
  staleness had been promoted to an instruction to trust it."
- **record:** zanzibar docs/gate-runbook.md, 2026-08-11: the counts table of P1's record.

## P6. Cap what grows

- **known:** READ

Every file meant to be read in one sitting grows a line at a time, each line justified, until
nobody reads it and what it says stops being followed. A cap on the wrong dimension only moves the
growth to one nothing measures. So the cap goes on what actually grows, the guard aims at how it
grows, and every component has somewhere for its old entries to go.

- **record:** zanzibar docs/history/handoff-redesign-2026-08.md § 1 (measured 2026-08-16): its
  HANDOFF.md "is 979 lines and still growing".
- **record:** audio-workspace docs/decisions/D-157 (2026-09-03): its HANDOFF.md "was 4463 lines",
  with "830 lines of finished rounds" before the list its board heading pointed at.
- **record:** audio-workspace docs/decisions/D-221 (2026-09-20): its CLAUDE.md "at 39,961 of the
  40,000-unit ceiling", the growth moved into prose "which nothing caps"; "a guard bounds what it
  measures, and the growth moves to what it does not".

## P7. A guard for every rule that matters

- **known:** READ

A rule kept only as prose holds while every reader remembers it, which is not long. A guard holds
it mechanically, but a guard is code too, and it can pass by checking nothing: a corpus deleted,
a suite left outside the gate, a count where a proof was meant. So every rule that matters gets a
guard, every guard is seen to catch a regression, and the guards are guarded.

- **record:** zanzibar docs/history/tasktool-proof-2026-08.md (FROZEN 2026-08-29):
  "`rm -rf tasks/closed` destroyed 58% of the corpus while lint printed
  `clean (10 checks, 42 task file(s) parsed)`, exit 0."
- **record:** zanzibar docs/sabotage-procedure.md (2026-07-29), its table of hollow checks: a
  fuzz sweep of "six seeds" that "ran the same seed six times".

## P8. Owner attention

- **known:** READ; who decides: REASONED

The owner is the one reader whose time no session can buy back: the agents run many at once, and
the owner reads alone. Every question raised that the records already settle, and every call
handed back that was cheap to undo, spends that time, and the work waits while it is spent. So
agents decide what they may, say so where the owner will see it, and bring the owner only what is
theirs, with the context to answer it in one reading.

An agent's call stays PROVISIONAL until it is reviewed, by the arbiter under FRAMEWORK §6.5's list
or by the owner. The arbiter's acceptance is recorded as `accepted_by`, never as the owner's
agreement, so the owner still sees which calls were theirs.

- **record:** zanzibar CLAUDE.md, Who decides (user instruction, 2026-09-12b): "The user does
  not read or write Lean proofs and is not going to."
- **record:** audio-workspace docs/context-engine-feedback.md item 3 (2026-11-06): questions
  filed as one title line each, so "session 2026-11-06a/b sent read-only subagents to rebuild the
  context from the tasks and the code, about 135k tokens per agent"; US-24 followed.
- **record:** `docs/evidence/adhoc-feedback-2026-10-21.md` item 24 (adhoc): a ruling made on the
  owner's delegation read as the owner's own words, which the `ruled_by` field now separates.

## P9. Never skip what would be lost

- **known:** REASONED

A session can end at any moment: a closed lid, a dead laptop, a context run out. What it skipped
costs the next session a little time if that session can rebuild it, and costs the work itself if
it cannot. So the cheap steps may be shortened at an awkward stop, and what nothing can rebuild
(P9's list) is never skipped.

- **record:** owner recalls (DEC-348), UNVERIFIED: having to repeat stories and ideas before this
  rule existed.
- **record:** after the rule, `docs/evidence/adhoc-feedback-2026-10-21.md` items 19, 21 and 22
  (adhoc): sessions that died unclosed, and "The owner's delegation words existed only in the
  working tree from 2026-10-17 19:07 to 2026-10-19 10:33."

## P10. Evidence the same hour

- **known:** READ

A measurement made in scratch is lost when the scratch goes, and scratch always goes: a sweep, a
restart, a new machine. The session that made it remembers; the next finds only the verdict, or
nothing, and pays to measure again. Moving it into a tracked file the same hour costs a minute.

- **record:** zanzibar docs/history/scratch-salvage-2026-10-05.md (FROZEN 2026-10-05): "The
  per-mutation table and its two GREEN results existed only in `.scratch/`."
- **record:** zanzibar CLAUDE.md, SCOUTING IS A DELIVERABLE (user instruction 2026-09-13g): "The
  measurement lands in a TRACKED file the same hour it is made".

## P11. Delegate reading, keep judgement

- **known:** READ

A session that reads everything itself spends its context on reading and has little left to
decide with. Builders that share files undo each other's work, and a report nobody reconciles is
an opinion with a file name. So reading goes out to agents and comes back as verdicts, building
goes out only where ownership is disjoint, every agent writes down what it found as it goes, and
the session keeps the judgement.

- **record:** zanzibar docs/subagent-fanout-runbook.md (written 2026-08-10): "Outcome: 32 of 278
  agents completed. The verify and synthesis phases never ran at all."
- **record:** zanzibar docs/history/session-log.md, 2026-09-18: finders and skeptics disagreed,
  and the session "Reconciled, not averaged".
- **record:** `docs/ledger/session-log.md`, 2026-10-23a: "worktree builders' gates were partly
  false greens".

## P12. Concurrency

- **known:** READ; never `git stash`: REASONED

Several sessions share one checkout and none can see what the others hold uncommitted, so whatever
moves every uncommitted change at once moves another session's work too. `git stash` is the plain
case: it takes every uncommitted change in the tree, not only this session's. Even a tree per
session would not make it safe: worktrees share the repository's stash list, so a pop from one
tree can take another's entry; and here most sessions share one checkout (FRAMEWORK §5.5, §6.13).
A commit by path or a branch keeps the same work with no shared state.

- **record:** zanzibar docs/history/session-log.md, 2026-10-07c (commits 578d5f4 at 17:12:05 and
  e8b340b at 17:14:36): "A concurrent session committed `e8b340b` (context-framework audit,
  `HANDOFF.md` + one doc) on top of `578d5f4`, unpushed."
- **record:** `docs/evidence/adhoc-feedback-2026-10-21.md` item 22 (adhoc): a dead session's
  uncommitted op lines went into the next session's first commit; "That worked here, because the
  other session was dead."
- **record:** never `git stash`: the owner kept it (DEC-348: "Okay we'll keep the never stash
  rule"). The one stash trap on record is another: zanzibar docs/history/session-log.md,
  2026-09-19d, `core.autocrlf` rewriting line endings on the way back.

## P13. Check the code, not the log

- **known:** READ

A decision says what was meant on the day it was made; the code says what is. A requirement
rewritten from the decision log inherits every claim the log has outlived, and once it is written
down as current, nothing in the docs will contradict it. Only reading the code tells the two
apart.

- **record:** audio-workspace docs/decisions/D-174 (2026-09-06): a requirement rewritten with a
  warning of a defect, and "None of that was true on the day it was written."; its rule:
  "rewriting a requirement against the decision log is not the same as checking it against the
  code."

## P14. Honesty norm

- **known:** REASONED

A test is a second statement of what the code must do, made before the code could argue back.
When the two disagree and the test is the one edited, the disagreement vanishes and so does the
check: the gate goes green on code nobody has shown to be right, and the next reader trusts it. A
test that is itself wrong is corrected, but as a decision someone signs, never as a quiet edit on
the way to green.

- **record:** zanzibar formal/HANDOFF.md, House rules (user-adjudicated), rule 1, Honesty norm:
  "Never edit a golden/oracle/snapshot to make something pass."
- **record:** zanzibar CLAUDE.md, Who decides (user instruction, 2026-09-12b): "the default
  assumption is that the Python is wrong and should be fixed".
- **record:** owner recalls (DEC-348), UNVERIFIED: anecdotes, left out here at the owner's word.

## P15. An agent with no context

- **known:** REASONED; stamped with what it is true for: READ

Every session, subagent and handoff begins with nothing but the files. Whatever they do not hold
has to be gathered again, by reading code and docs or by trial and error, and a reader that
starts in the wrong place pays for it before it does any work. A note that does not say what it
is true for is worse than none: the reader trusts it past its day, or re-derives it anyway.

- **record:** DEC-12 (owner, 2026-10-08): the principle named, which the design already followed.
- **record:** zanzibar commit dbf51eb (2026-08-16): "verify.sh left no trace of having run", so
  whether its phases had run on the code in front of a session "was carried across sessions by
  memory".
- **record:** zanzibar docs/history/session-log.md, 2026-09-22: a note "Seven days stale when
  read: a session trusting the note over the row would have re-derived a settled blocker."
- **record:** owner recalls (DEC-348), UNVERIFIED: sonnet and haiku, before the 5.5 release,
  occasionally began looking in the wrong place, which cost tokens and did no lasting harm.

## P16. A by-hand fallback

- **known:** REASONED

A program is a convenience over steps someone could take by hand, and on any given day it can be
missing, broken, or running yesterday's code. A session that knows only the program stops there,
or improvises. A session that has the steps written down does the work by hand, at the price of
tokens and a verifier, and then fixes the program.

- **record:** US-11 (owner, 2026-10-08): "in case the place we want to use this context framework
  doesn't have python".
- **record:** DEC-20 (owner, 2026-10-09): "think of it as a sort of business continuity"; DEC-25:
  if the MCP server is not set up, fall back to the CLI and ask the owner to restart.
- **record:** owner recalls (DEC-348), UNVERIFIED: after an engine upgrade, with Claude Code not
  yet restarted, sessions ran the engine's commands by hand rather than the stale MCP server's,
  and one read the engine's source and did the steps itself; none was blocked. The orientation
  note (`HANDOFF.md` banner) has warned of it since 2026-10-16 (4e6143a), when the server
  "refused writes on 2026-10-16a after CE-27 added `[working] archive`"; since 2026-11-07
  (a885bde) it reads: "The MCP server runs stale code after an engine change: use the CLI, and
  ask the owner to restart Claude Code."
- **record:** after the rule, `docs/evidence/ce167-zanzibar-cutover-2026-11-03.md`: "I wrote the
  FROZEN line by hand per manual-mode. Fix: let freeze write that line itself."

## P17. Design for safety

- **known:** IMPORTED

Whoever designs a structure decides most of the harm it can do, long before anyone uses it, and
the people it can hurt are rarely in the room: the next session, the owner, a human with plain
git, every repo it is deployed to. A rule each of them must remember is the weakest control there
is, so the design carries the safety wherever it can, and only what it cannot carry is written
down, with the reason.

Adapted from Singapore's Workplace Safety and Health (Design for Safety) Regulations 2015. What it
takes from them, so the intent can be re-derived if a process here breaks:
- eliminate every foreseeable design risk, as far as reasonably practicable;
- reduce a risk that cannot be eliminated as low as reasonably practicable, **at its source**,
  with **collective protection before individual**;
- find risks in design reviews with everyone who designs and builds the work;
- keep a **register** of the reviews and of every **residual risk** (one not reasonably
  practicable to eliminate), up to date, open to everyone working on it, and **handed to
  whoever next takes the structure over**;
- whoever builds and notices a foreseeable risk reports it, and the designer passes on what is
  needed to build and maintain the work.

- **record:** US-14 (owner, 2026-10-10): "design for safety is an actual law".
- **record:** `docs/framework/FRAMEWORK-v0.5.md` § 1, the ladder's worked example: the
  `Session:` commit trailer, "as a written rule, held on 2 of 25 commits (counted 2026-10-09)";
  CE-22 moved it to the top rung.

## P18. Design for maintainability

- **known:** IMPORTED

Most of what a component costs is paid after it is built, by whoever upgrades it, adopts it into
another repo, migrates its records or rolls it back, and by then the cheap provisions are gone.
So the upkeep is forecast at design time, the path kept as short as it can be, the forms chosen
so there is less to fix, and the parts kept standard, so that what one repo learns every repo can
use.

Adapted from the Singapore Building and Construction Authority's Design for Maintainability, which
builds maintenance experience into design so that maintenance is easy, safe and economical over
the whole life of the work. Its F.A.M.E. principles, as the owner quoted them, and how A and E
were re-read for software (as simple as possible; standard components), are in DEC-348.

- **record:** US-14 (owner, 2026-10-10): "dfm is a bca thing", with the link to its source.
- **record:** DEC-348 (owner, 2026-11-26): the original F.A.M.E. text and the letters' meanings
  here; DEC-349 holds the wording.

## P19. A green gate decides a release

- **known:** READ

If a change may ship only after a human has looked at it, it waits whenever the human is away,
and the look is skipped on the day it matters. If it may ship on a green gate, everything that
matters has to be in the gate, run by a machine on every push. A check a human runs by hand is
not something a release can rest on; it is a gap, and the board shows it until it is closed.

- **record:** audio-workspace docs/decisions/D-407 (owner, 2026-11-06): "any change made blindly,
  with no human playtest, can be pushed to prod ... as long as the gate passes"; here US-20 and
  AC-184.
- **record:** audio-workspace docs/context-engine-feedback.md item 2 (2026-11-06): "the offline
  cold-reload smoke driver is run only by hand, and nothing re-runs it on a push".
- **record:** zanzibar commit 49b97a5 (2026-07-27): "tests/ (762 tests -- the 4-way matrix, the
  lookup oracle gate, the hypothesis campaign) was OUTSIDE verify.sh entirely".

## P20. Sabotage

- **known:** READ

A check is written to go red when something breaks, and until it has, nobody knows that it can.
The ones that never could look exactly like the ones that work: green on every run, for their
whole life. The only way to tell them apart is to inject the regression each one protects
against, on purpose, and watch it go red for the right reason.

- **record:** zanzibar commit 49b97a5 (2026-07-27): "Three arcs, one theme: assurance steps that
  failed by PASSING."
- **record:** zanzibar docs/sabotage-procedure.md (commit 7fce0f1, 2026-07-29): "If step 3 does
  not produce red, you have not added a check. You have added a comment that costs CI time." The
  owner remembered it as "a test that cannot fail is a comment that costs ci time" (DEC-348);
  P20's because-sentence adapts it (DEC-349).
- **record:** DEC-11 (owner, 2026-10-08), the mandate here; `docs/ledger/session-log.md`,
  2026-10-08d: "Sabotage caught its own harness: a same-length edit ran stale bytecode and passed
  green."

## P21. Design for extension

- **known:** REASONED

A framework every repo must edit to fit is a framework each repo forks, and the forks drift: the
next upgrade either overwrites a repo's own rules or cannot be taken. So what a repo needs to vary
is config, the rest is replaced whole at a pinned version, and what only the engine can add is
added there, once, for every repo. Each seam is a moving part, though, so one is cut only when a
second real use needs it.

- **record:** DEC-348 (owner, 2026-11-26): "aside from maintainability there's also
  extensibility"; the owner then asked whether it "deserves a different point", and approved P21.
- **record:** `docs/charter.md`, the engine's ranks: less context per procedure over more
  features; DEC-1, the engine runs from its own environment and is never installed into a repo.

## P22. A backstory kept apart

- **known:** REASONED

The owner asked for this in the owner's own words (DEC-454): the codebase should keep
backstories as the principles and rules do, "similar to how we have backstories for every
principle and rule", in the manner of the preambles to the laws in Plato's Magnesia (the
*Laws*), where persuasion stands before the command. The owner gave four reasons for keeping
them separate, never inline: it "(1) bloats context when not needed, (2) gets overwritten and
lost, (3) confuses the cheaper agents trying to navigate the code, and (4) we should always
store the backstory separately." The point is token efficiency: the reader who needs only the
rule or the code is not made to carry the story, and the story is not lost with the text it was
written into.

- **record:** DEC-454 (owner, 2026-12-19), the principle and its four reasons; DEC-348, the
  Magnesia preambles of this file; DEC-453, stories in task comments with the code naming the
  task; DEC-452 and DEC-371, the why-files this one follows.

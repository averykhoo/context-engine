# A context-engineering framework for agent-built repos

**LIVING. Framework 0.7-beta. Status: DRAFT.** This is the framework: what it is for, its rules,
components, procedures and guards, written for whoever uses it, owner or agent. It is the source
of truth for what the `context-engine` repo builds.

**What is not here,** and where it is, all in the engine repo:
- why a rule exists: its decision or story (`docs/decisions/`, `docs/stories/`); why each
  principle exists, and how that is known: [the principles' reasons](principles-why.md), beside
  this file;
- what changed from one version to the next, for a repo that has adopted the framework:
  `RELEASE-NOTES.md`, beside this file;
- how the engine carries out a rule: `docs/engine.md`; every operation done by hand:
  `docs/runbooks/manual-mode.md`;
- what the engine has built so far: its board (`context-engine task list --state all`), and
  each component, procedure and guard of this text with its build status, generated from the
  board and the coverage map (`context-engine coverage`, G-D12). This text says what must hold,
  not how far the build has got;
- earlier texts, frozen, beside this file: `FRAMEWORK-v0.1.md`, `FRAMEWORK-v0.4.md`,
  `FRAMEWORK-v0.5.md` (prior art, the owner's answers round by round, the change log from v0.1)
  and `FRAMEWORK-v0.5-2026-10-23.md` (the text before it was cut to what a user needs, with the
  dated incidents and build status it carried).

**Section numbers are stable** (P3): other records cite them. A missing number (§11.3, §12, §13)
is a section that now lives only in `FRAMEWORK-v0.5.md`.

---

## Summary

The owner of a repo does not write code. The owner gives **intent**: stories, goals, decisions.
Agents do everything else, across many sessions, often several at once, with no memory between
them. The framework is what keeps that working. It has four jobs: make the owner's intent
**durable**, make correctness **checkable**, make continuity **cheap** for a session that starts
with no context, and spend the owner's attention **only where it is irreplaceable**.

It does this with plain files in git, organised in layers:

- **Intent:** a charter, the owner's words and the stories that rest on them, criteria that define correct
  behaviour, and decisions. Every link from goal to story to criterion to test is guarded.
- **Rules:** a short contract, a routing map of where everything lives, a residual-risk register
  and runbooks.
- **Working state:** an orientation note with a one-session banner, a board of tasks and owner
  questions, and session-stamped batons and pause records for work a session skipped or left
  mid-flight.
- **Record:** a session ledger with receipts, evidence docs, and an archive.
- **Verification:** tests, plus guards that fail the gate when a component drifts, bloats or
  loses its links.

Anything that is a set of id'd records (tasks, questions, batons, pauses, decisions, stories, the owner's words where
kept apart, deviations) is written through **one tool, the record engine** (`context-engine`), which stores
records as OKF files, refuses bad writes and names the remedy, and is reachable as a library, a
CLI and a per-session MCP server. Prose is written by hand. **Procedures** (session start, intake,
clean close, pause) are engine operations, and every one has a by-hand fallback in a runbook.

## What each section covers

| § | Section | What it covers |
|---|---|---|
| 0 | What this framework is for | Who does what (owner intent, agents the rest), the four jobs, and the stance: plain files, records through a tool, mechanical refusal over warnings |
| 1 | Principles | P1 to P22: one home per statement, change modes, stable ids, provenance, caps, a guard for every rule that matters, owner attention, concurrency, design for a context-free agent, fallbacks, design for safety and maintainability, a green gate as the whole release decision, no check believed until it has caught a regression, design for extension, a backstory kept apart |
| 2 | The components at a glance | The components by layer, how each changes and who writes it; terms; which separations are load-bearing |
| 3 | The intent layer and the correctness chain | Charter, stories, criteria (including research repos), the chain from goal to test and its guards, the deviation register |
| 4 | Drift: kinds and guards | Each way records drift from reality, and the guard (or the absence of one) for it |
| 5 | Working state | The orientation note, the board, owner questions as board rows, batons and pause records, rules for several writers, the owner digest |
| 6 | Procedures | Session start, intake, clean close, pause, decision recording, delegation, promotion, push, bootstrap, humans outside the procedures, housekeeping, keeping this document current, rollback, the re-rank |
| 7 | Record layer details | Ledger, evidence docs, archive, the residual-risk register, runbooks |
| 8 | Tooling and verification | The record engine (config, record kinds, CLI / MCP / housekeeping entry points, trial before adoption) and the guard catalogue |
| 9 | Storage, persistence and OKF | What persists, storage tiers, how OKF is used and its constraints, what comes later |
| 10 | Layout for a new repo | The directory tree |
| 11 | Adoption | The minimum set, what to add when, and migrating an existing repo |

---

## 0. What this framework is for

### 0.1 Who does what

The **owner does not write code**. The owner gives **intent**:
- user stories, use cases and interactions;
- the spec;
- goals, principles and non-goals;
- architecture or algorithm direction now and then;
- the decisions only the owner can make.

**Agents do everything else:**
- turn intent into precise criteria, criteria into tests, and tests into code;
- keep the docs, guards and procedures that make the work continuous across sessions.

Agent autonomy is expected to keep rising. The less the owner supervises, the more the repo
itself must carry intent, correctness and continuity.

Four jobs:
1. **Make intent durable.** The owner's words survive sessions, context resets, concurrent
   sessions and model changes: verbatim, attributed to the owner, and dated.
2. **Make correctness checkable.** Every piece of intent traces to something executable that
   has been seen to go red when the behaviour breaks (P20).
3. **Make continuity cheap.** A cold session, even a new model with no memory, can orient in
   minutes from a single query, resume mid-flight, and leave the repo easier for the next session
   to orient in. This is
   *measured*, not assumed: each close counts the context its session started with (§7.1).
4. **Spend owner attention only where it is irreplaceable.** Agents decide what they may
   decide, record it, and ration what they raise.

### 0.2 Stance

- **Plain files and git now.** Markdown with small frontmatter schemas, plus lint that runs
  inside each repo's gate. Vector search, source graphs and memory services come later (§9.4),
  as derived indexes, never as the source of truth. SQLite is allowed only on the same terms: a
  disposable index, because it is not friendly to human readers, hand editors, or git.
- **Records are written through a tool; prose is written by hand.** Anything that is a set of
  id'd records with a lifecycle is changed by typed operations of the record engine (§8.0), so
  an agent never reads a file in order to change part of it. Hand edits stay legal, for humans
  and agents alike; the gate's lints catch what they break (P7).
- **Mechanical refusal beats a written warning.** Rules kept only as prose drift; rules backed
  by a guard hold.
- **Mechanise a step people keep forgetting.** A note asking for a step does not cause it; a
  tool that has just created the file can do it itself.
- **One versioned implementation.** The engine and its guards ship as one versioned package,
  with a per-repo config and a `framework: <version>` pin in each contract (§8.0). Prose rules
  copied between repos diverge.
- **Not too simple.** Nearly every component is here because something went wrong without it, or
  nearly did, and most of those failures are on record; the rest are argued, or taken from prior
  art, and say so. Each principle's reason, and how it is known, is in
  [the principles' reasons](principles-why.md) beside this file; the archived copies hold the
  dated incidents behind other components. "Simple" means no infrastructure, not few concepts.
- **Adopting it in an existing repo: map, don't move.** Existing repos keep their paths, ids
  and check numbers. The routing map records how each framework component maps onto the repo's
  own files (§11.4), because moving heavily cited files breaks every citation.

---

## 1. Principles

**P1. One home per statement; everywhere else points to it.** A table of where things live is
a pointer and nothing more. Because: copies are edited on different days and drift apart, and a
reader cannot tell which one is live ([why](principles-why.md#p1-one-home-per-statement)).

**P2. Every artifact declares how it changes and whether it is kept current (its liveness).**
These are two separate properties. Because: a reader who cannot tell a page kept current from a
dated record trusts whichever it finds first, and a writer who does not know how a page changes
adds a layer where an edit was meant ([why](principles-why.md#p2-change-mode-and-liveness)).

How it changes:
- **replaced:** rewritten in place; git holds the history;
- **append-only:** entries are never edited; corrections are dated additions;
- **generated:** produced by a tool, and checked against a regeneration **and** for content;
- **session-stamped** (`mode = "stamped"` in config): an entry carries a session key and
  expires (batons, pause records).

Whether it is kept current (its liveness):
- **LIVING:** maintained, true today;
- **ACTIVE-PLAN:** being executed; the body is provenance, dated corrections are added at the
  top;
- **FROZEN:** provenance only, with a visible banner.

**For records, the change mode is per-kind config that the engine enforces** (§8.0.1):
append-only kinds carry a body hash and accept only `amend`; session-stamped kinds expire mechanically;
replaced kinds have tool-owned frontmatter and hand-written bodies.

**P3. Stable ids, never reused, and never renumbered.** Because: records that cannot be edited
cite ids for good, and a reused or renumbered id points each of them at something else without a
trace ([why](principles-why.md#p3-stable-ids)).
- Applies to stories, criteria, decisions, tasks and questions, and also to rule numbers,
  procedure step numbers, guard check numbers and the section numbers of this document.
- Cite stable keys, never line numbers.
- **An id is cited only once it exists or is reserved.** Records that cite each other, written in
  one batch or by an agent that cannot learn the id, reserve their ids first (`id.reserve`) and are
  written with them; never a guessed next number, never a placeholder such as `DEC-<NEW>`.
- Code is cited as `file::symbol`.
- **One standard id form** for every id a repo mints (goals, stories, criteria, decisions, tasks,
  questions, register entries): `[A-Z]+-[1-9][0-9]*`, a prefix of capitals, a dash, and a number
  with no leading zero (`GOAL-3`, `STORY-12`). **The standard prefixes**, one per kind and the
  kit's defaults: `DEC` (decisions), `STORY` (stories), `AC` (criteria), `ASK` (questions),
  `RISK` (register entries), `GOAL` (goals), `BATON` (batons) and `PAUSE` (pause records). `EXP`
  (experiments and measured runs) and `HAZ` (unverified hazards) are reserved for kinds not built
  yet. Tasks take a per-repo prefix naming the board, 2 to 5 capitals that are none of those:
  `init` asks for it, and lint (G-D2) reds a task prefix that is a standard or reserved one. A
  prefix `init` takes is 2 to 5 capitals. The prefixes of record kinds are per-repo config
  (`[kinds.*].prefix`); the form is not, and a repo that kept its own prefixes at adoption keeps
  them (§11.4). Goals are not a record kind: the charter's rows say which goal prefix a repo
  uses, `GOAL` in a new one. Register entries are not a record kind either: the register's
  entries say which prefix it uses, `RISK` in a new one. Guard and drift names (`G-D3`, `DR1`)
  belong to this document, not to a repo. A record stamped before a repo took up the form keeps
  its old ids verbatim (owner words are never rewritten), and the guards read `GOAL-3`, `G-3`
  and the legacy `G3` as one goal, by number; a new write spells it as the charter does.

**P4. Provenance on anything that can go stale.** Because: a claim with no author, date or source
cannot be weighed, so the next reader either trusts it blindly or pays to find it out again
([why](principles-why.md#p4-provenance)). Each such claim carries:
- **who:** the actor vocabulary in §6.5, with the model's normalized name for agents;
- **when:** a date or session key;
- **how it is known:** READ / REASONED / UNVERIFIED. Finding out how a claim is known is part of
  the work, not overhead.

**P5. Numbers that can be derived from the tree are generated. Measurements may be typed with
a date.** Because: a typed number is true on the day it is typed, and nothing on the page says
which day that was ([why](principles-why.md#p5-generated-numbers-dated-measurements)).
- Derivable counts (scenario totals, task counts) live in generated blocks.
- A measured value from a run may be typed **with its date on the line**, ideally in a
  single-baseline slot (one dated baseline per suite).
- A number in prose takes one of four forms: a fenced block; a backticked or quoted span; a
  `YYYY-MM-DD` key on the line; or a file whose banner declares its body is provenance. A bound
  (`at most 2 entries`) is a rule's value, not a count, and needs none of them.
- Re-measure; never difference against a recorded number.

**P6. Cap the dimension that actually grows, target the mechanism of growth, and give every
component a way out.** Because: a file meant to be read in one sitting grows until nobody reads
it, and what nobody reads stops being followed ([why](principles-why.md#p6-cap-what-grows)).
- A guard bounds what it measures, and the growth moves to what it does not.
- A note meant to be replaced, not added to, grows back by **stacking**: each session stacks
  its update on top. So the targeted guard is a stacking check (the banner carries exactly one
  session key), and a byte cap is only the backstop.
- A component with no exit path bloats: session logs kept inside the orientation note, a
  single-file decision log, an uncapped contract.

**P7. Every tracked text component has a schema and a cap; every rule that matters has a guard;
every guard has caught a regression, real or injected (P20 widens this to every check).**
Because: a rule kept only as prose holds only while every reader remembers it, and a guard can
pass by checking nothing ([why](principles-why.md#p7-a-guard-for-every-rule-that-matters)).
- **Every component needs room, and checks on what is inside it:**
  - **room:** a schema, a cap, and a way out (archive or promotion), so it never has to bloat;
  - **a write-time check:** the engine refuses a bad write when it is made, and names the
    remedy;
  - **a check on the stored files:** a lint in the gate. Both are needed, because humans and hand edits
    bypass the tool (§6.10).
- Sabotage what a guard protects and watch it go red before believing it (P20).
- Guard the guards:
  - **floors are raw totals with zero headroom, plus an automatic ratchet**, so deleting a
    corpus cannot lint clean;
  - **floors that check what a guard's own extractor finds (G-D12's, for one) keep declared
    headroom;**
  - **the doc tools are themselves pinned by tests inside the gate.**
- **Each guard's docstring says what it deliberately does NOT check.**
- **The gate these guards make up is the whole release decision** (P19): a check that runs
  outside it is a gap to automate.

**P8. Owner attention is the scarcest resource.** Because: the owner reads alone while the agents
run many at once, and every question the records already settle spends time no session can buy
back ([why](principles-why.md#p8-owner-attention)).
- **The "who decides" test**, in this order:
  - **reversibility first:** a call that is cheap to undo, in time and tokens, is the agent's,
    whatever kind of call it is. A local commit or a record write is cheap to undo: git reverts
    it. A push of the main branch, a release, a published tag, deleting untracked files, owner words and anything
    outside the repo are not, and stay the owner's (a branch can be deleted, so its push is the agent's, §6.8; an
    issue with engine feedback is the agent's too, under §6.12's limits);
  - then the kind of call: agents make engineering and architecture calls and record their
    reasoning; goals, priorities and genuine preferences that are not cheap to undo go to the
    owner;
  - an agent's call where the owner would otherwise decide is recorded PROVISIONAL and flagged
    in the close digest, so the owner can push back (§5.3, §5.6); it stays PROVISIONAL until it is
    reviewed: the arbiter reviews most calls under §6.5's list and the owner is asked only when the
    arbiter is unsure or context is missing; `decision.accept` then marks it ACCEPTED and records who
    accepted it, so an arbiter's acceptance never reads as the owner's agreement, while a decision in
    the owner's own words is born ACCEPTED (§6.5);
  - a consultation with another model is a recommendation, not an order.
- **Ration what is raised:** a question is triaged before it is raised, so what follows from the
  owner's recorded intent or is cheap to undo never reaches them (§5.3), and standing owner
  questions are bounded by the NEXT cap (§5.3).

**P9. Skip what can be recovered; never skip what would be lost.** Because: a session can end at
any moment, and what it skipped costs the next session a little time if it can be rebuilt and
the work itself if it cannot ([why](principles-why.md#p9-never-skip-what-would-be-lost)).
- Procedures may be shortened at an awkward stopping point (§6.4).
- What may never be skipped:
  - unrecorded owner words;
  - evidence still in scratch;
  - uncommitted changes that nobody has described;
  - the session's ledger entry.

**P10. Evidence goes into a tracked file the same hour.** `.scratch/` is throwaway space: anything
recorded only there is already lost ([why](principles-why.md#p10-evidence-the-same-hour)). The
engine refuses, as it is written, a record that cites a scratch file (a path with a file extension
under `.scratch/` or a harness's scratch folder); an owner's words are never refused, nor
a pause record's notes on work in flight, which describe this machine's own files.

**P11. Delegate reading to save context; parallelise building only when file ownership is
disjoint. Judgement stays with the session.** Because: a session that reads everything itself
has little context left to decide with, and builders sharing files undo each other's work
([why](principles-why.md#p11-delegate-reading-keep-judgement)).
- Reading and auditing go to subagents, which return verdicts, not file dumps (§6.6).
- The top-level session coordinates: every task above the size floor, even a lone one, goes to a
  subagent, checks and verification go to agents, and the top level only reports (§6.6).
- Building: parallel builders work under disjoint file ownership, with no fan-out on a
  dependency chain (§6.6).
- Agents audit, and the session decides.
- **Exception: housekeeping writes.** A housekeeping agent may write, but only through typed,
  logged, revertible engine operations (§8.0.2, the `hk_` set), and only to **carry out intent
  that is already recorded** (a commit trailer, a ledger line, an expiry rule). It never forms
  new intent: no ranking, no answering, no judging that work is done. The audit-only rule stands
  for anything that cannot be undone, such as deleting from `.scratch/`.

**P12. Concurrency is normal, and running sessions in parallel is a goal to build toward.**
Because: in a shared tree, anything that moves every uncommitted change at once moves another
session's work too ([why](principles-why.md#p12-concurrency)).
- Several sessions share one tree; **working-state files must be safe with several writers**
  (§5.5).
- Commit by path; never `git stash` in a shared tree; re-check `git status` right before
  committing. Another session's commit can absorb uncommitted files, or land minutes before
  yours.

**P13. Behaviour claims are checked against the code, never against the decision log.**
Restating a requirement from the decision log is not the same as checking it against the
code. Decisions say what was *meant*; only the code says what *is*
([why](principles-why.md#p13-check-the-code-not-the-log)).

**P14. Honesty norm: criteria, goldens and oracles are never edited to make a test pass.**
Because: a test edited to agree with the code no longer checks it, and still looks like
assurance ([why](principles-why.md#p14-honesty-norm)).
- When a test and a criterion disagree, the default assumption is that the code is wrong.
- Changing a criterion is a decision, with an actor.

**P15. Design for an agent that starts with no context.** Because: every session and subagent
starts from the files alone, and whatever they do not hold, stamped with what it is true for, is
gathered again from scratch, by reading or by trial and error
([why](principles-why.md#p15-an-agent-with-no-context)).
- A context clear, a handoff to the next session, a parallel session and a fresh subagent are
  the same case: the reader has none of the current session's memory. Design every record for
  that reader.
- **Anything a later agent needs lives in the repo, stamped with what it is true for** (a
  content hash, a date, a session key), so the agent can trust it without re-deriving it and can
  tell when it has gone stale. "Tests passed" is worth recording only with the hash it passed on.
- The test for any record: **could an agent with no context act on this correctly, or at least
  tell that it cannot?**
- This principle is the reason for P4 (provenance), P5 (generate what is derivable), P9 and P10
  (never lose what cannot be recovered), and P12 (other sessions are such readers too). The
  mechanisms that serve it: `orient()` (§6.1), batons and pause records (§5.4), ledger receipts
  (§7.1), and the run ledger, with parts keyed on their inputs' hash (G-V1, §8.5).

**P16. Every programmatic process has a by-hand fallback,** as a business keeps a
continuity plan for a system it normally runs by machine. Because: a program can be missing,
stale or wrong on the day it is needed, and a session that has the steps can still do the work
and then fix the program ([why](principles-why.md#p16-a-by-hand-fallback)).
- The engine, its guards, the housekeeping run and the MCP server are conveniences over steps a
  session can do by hand, not replacements for them: for each one, a runbook gives the by-hand
  steps for when the program is missing, broken, or wrong.
- **The fallback is a section of a runbook, named after the process:**
  `docs/runbooks/manual-mode.md` has one per engine operation, and `docs/runbooks/procedures.md`
  one per procedure, the housekeeping run included. A new engine operation is not done until its
  fallback section exists. Both ship in the adoption kit (§6.9), with the method runbooks (§7.5).
- **Using a fallback is something to act on, not a quiet workaround:** do the step by hand, then fix the process
  (runbook § When the engine and this runbook disagree), and note it in the session's review
  (§6.12).
- A refusal with a sensible remedy is not a failure of the process (§8.0); the fallback is for
  an error, or for a refusal the process should not have made.

**P17. Design for safety: foresee whom a change can hurt, and remove the harm by design rather
than by asking anyone to remember a rule.** Because: a rule each reader must remember is the
control that fails first, and the harm lands on someone who was not there when the change was
made ([why](principles-why.md#p17-design-for-safety)).
- **Here:** the *structure* is the engine, a record kind, a guard, a procedure or a repo layout.
  The *affected persons* are the session building it, the next session with no context (P15),
  the owner, a human using plain git (§6.10), and every repo the engine is deployed to.
  *Harm* is lost work in a shared checkout, a false green, owner words lost or altered, a git
  operation that destroys work, or a rule that silently stops applying. The *life* of the
  structure is build, operate, maintain, and roll back or remove (§6.13).
- **Hierarchy of controls**, strongest first:
  1. **eliminate:** the design cannot produce the harm (no operation that can do it, a format
     that cannot express it);
  2. **reduce at source:** the operation refuses the harmful write as it is made (P7);
  3. **collective:** a guard in the gate or the lint, which protects every session and every
     human at once;
  4. **individual:** a rule in a contract or runbook that each reader must remember. This is
     the last resort, and choosing it puts an entry in the register saying why the stronger
     controls were not practicable.

  "Prefer a mechanical refusal over a doc warning" is this ladder. Example: a commit-trailer
  rule written only in the contract is individual and often forgotten; the engine writing the
  trailer itself moves it to the top rung.
- **Residual risks go to the register** (§7.4), which travels with the work: from a closed task
  into the repo, and from the engine into every repo it is deployed to (§11).
- **Where it happens:** the design review of a task (§5.2) and a project's architectural design
  stage (§10). The review has a threshold (§5.2), so small work needs no design review (P8).

**P18. Design for maintainability: build the upkeep in (F.A.M.E.).** Because: most of what a
component costs is paid after it is built, by whoever upgrades, adopts, migrates or rolls it
back, and the cheap provisions are the ones made at design time
([why](principles-why.md#p18-design-for-maintainability)). Here maintenance includes day-2
operations: upgrades, adoption into other repos, migrations and rollback. For every new
component:
- **F, Forecast the upkeep:** say what will need doing to it later (an upgrade, adoption into
  another repo, a migration, a rollback, §6.13), who does it (a session, housekeeping, the
  owner), how often, and what makes it stale; make the provision now (a housekeeping operation,
  a guard, a `stale_after`, an upgrade step in the release notes, §6.12).
- **A, As simple as possible:** the fewest steps, one command for an operation, and a by-hand
  path short enough to follow. That a by-hand path exists at all is P16 and §6.10; this line
  asks that the path, and the program, stay short.
- **M, Minimise interventions:** choose the forms that do not drift, so there is less to fix:
  one home per statement (P1), derived numbers generated (P5), schemas and write-time refusals
  (P7), owner words append-only with a hash (§3).
- **E, Enable through standard components:** one engine and one record format across every
  repo (§0.2), one name per operation across library, CLI and MCP, and one runbook section per
  process.

A design review (§5.2) answers them as its `F:`, `A:`, `M:` and `E:` lines, in this order.

**Use:** go through P17 and P18's F, A, M and E as a checklist at a project's architectural
design stage (a new repo, §10, or a new engine subsystem) and in a task's design review (§5.2).
**When a process here breaks or a rule is unclear, re-derive the intent from P17 and P18**, and
from what each was adapted from ([P17's](principles-why.md#p17-design-for-safety) and
[P18's](principles-why.md#p18-design-for-maintainability) reasons), and fix the process from
them, not from the broken process.

**P19. A green gate is the whole release decision, so every check that matters runs in it.**
Because: a check that only a human runs is skipped on the day nobody runs it, and a change that
waits on one cannot ship while the owner is away
([why](principles-why.md#p19-a-green-gate-decides-a-release)).
- A change the gate passes may ship without a human checking it: no playtest, no hand-run smoke
  driver, no look over it before a push. So the gate's tests are as comprehensive as they can be,
  and each one runs automatically.
- **A check only a human runs is a gap in the gate,** filed as a board item to automate it as
  soon as it is found: a `manual` criterion's hand-run driver (§3.3), a smoke script run by hand
  before a release, a manual playtest. It is never accepted as a residual risk (§7.4, P17) or
  left as the check's settled form; while the item is open, the board shows the gap.
- A check that cannot be automated yet keeps its item open, saying what automating it needs; it
  is not closed by accepting it.
- The owner's permission to move the main branch, tag or release (§6.8) and their sign-off on criteria (§3.3) are decisions,
  not checks: they stay the owner's (P8), and a green gate does not stand in for them.

**P20. No check is believed until it has caught a regression, real or injected.** A check that
has never gone red is not a check; it is a comment that costs CI time
([why](principles-why.md#p20-sabotage)).
- **Every kind of check:** a test, a guard, a refusal, a hook, a CI watcher, and a verifier's
  claim.
- **Before believing one:** inject exactly the regression it protects against (edit the code it
  guards, corrupt the fixture, drop the check, or plant the bad input), run it and read the
  failure, not only the exit code, so that it is red for the right reason; then restore it and
  see it green again.
- **Record it beside the work,** in the commit message:
  `Sabotage: <what was broken> -> <check> red`.
- **A check that cannot be made to go red is a finding:** fix it or remove it, never keep it as
  assurance.
- The framework's word for the practice is *sabotage*. Its procedure and traps (a stale bytecode
  cache, a shared tree, a guard that passes by finding nothing) are `docs/runbooks/sabotage.md`.
  G-T5 (mutation per criterion, §8.2) mechanises it, and the runbook stays its fallback (P16).

**P21. Design for extension: add without editing the core.** Because: a repo that edits the
engine's own files to add what it needs loses the edits at the next upgrade, and drifts from
every other repo ([why](principles-why.md#p21-design-for-extension)).
- **A repo extends the framework through config:** a record kind is a schema in `[kinds.*]`
  (§8.0.1), a component one entry in `[[routes]]`, and what each doc guard reads a list in
  `[guards]` (§8.0); the engine round-trips frontmatter keys it does not know (§8.0.1).
- **An adopting repo maps the framework onto its own files** and keeps its paths, ids and check
  numbers (§0.2, §11.4).
- **The kit is replaced whole at a pinned version** (§8.0, the upgrade procedure), so a repo's
  own rules live outside it: in its contract outside the kit block's markers, and in its config.
- What only the engine can add (a guard, an operation, a change mode) is added once, in the
  engine, for every repo (§0.2, one versioned implementation), never copied into one repo.
- **It pulls against P18:** P18's A wants the fewest moving parts, and an extension point is a
  deliberate one. Where they pull apart, less context per procedure wins over more features (the
  engine's charter, its fourth rank): a seam is added when a real second use needs it, not ahead
  of one.

**P22. Every rule and the code keep a backstory, stored apart from them, never inline.**
Because: a story set inline is read on every visit by agents that do not need it, and is lost when the
text around it is rewritten ([why](principles-why.md#p22-a-backstory-kept-apart)).
- **A rule, a principle or a piece of code carries its reason as a pointer,** not as prose: the
  story lives in one separate place (a why-file, a task comment, a decision), and the code names
  the task whose comments tell it (P1).
- **Store it separately, for token efficiency:** an agent that needs only the rule or the code
  reads only that, and fetches the story when it wants the reason.

---

## 2. The components at a glance

| # | Layer | Component | Question it answers | Changes by (P2) | Who supplies the content |
|---|---|---|---|---|---|
| 1 | Intent | **Charter** | What are we building, why, what is out of scope, which principle wins a tradeoff? | replaced (rarely), LIVING | owner; the agent proposes |
| 2 | Intent | **Stories** (incl. use cases, interactions) | What does the owner want to happen, in the owner's words? | **record**, append-only (amendments are dated additions; a body hash pins the owner's words); where the repo keeps the owner's words apart (§3.2), each message is a words record, append-only and hashed, and the story is an agent's statement citing it, replaced in place | owner |
| 3 | Intent | **Criteria (the spec)** | Exactly what behaviour counts as correct? | replaced, with ids and statuses | agent drafts; owner may veto |
| 4 | Intent | **Non-functional requirements (NFRs)** (optional) | Cross-cutting invariants: data model, performance, security | replaced, LIVING, with its own invariant → test map | agent, from owner intent |
| 5 | Intent | **Deviation register** | Where the system deliberately differs from the spec | **record**, append-only | agent; owner approves material ones |
| 6 | Rules | **Contract** | How do I work here? Gate, mandates, traps | replaced, capped | promotion only |
| 7 | Rules | **Routing map** | Where does each kind of statement live, and how do framework components map onto this repo? | replaced, small | agent |
| 8 | Rules | **Residual-risk register** | What is load-bearing, and must not be rediscovered the hard way? | replaced; changes only when the code does | agent |
| 9 | Rules | **Runbooks** (method) | How do we run the gate, sabotage, fan-out, release, and every engine operation by hand? | replaced. Archive the status, keep the method | agent |
| 10 | Working state | **Orientation note** | What is true now; what must the next session not miss? | its banner holds durable lines only, replaced at a clean close only when one of them changes (`orient` generates the rest from the records, §5.1); one session key, stamped by the engine, written only if unchanged since read (§5.5) | agent |
| 11 | Working state + Record | **Tasks and the board** (tasks **and** owner questions) | What is next, in what order, what is waiting on the owner, and what happened on each item? | each task is a **durable record** (body, comments, op log, links to decisions; it stays when closed, **in place**, with `state: closed`). Only the ranking fields and the board *view* are volatile | agent ranks; owner assignment overrides |
| 12 | Working state | **Batons and pause records** | What did a session skip, or leave mid-flight? | **record**, session-stamped, one file each; closed by `baton done` with evidence (a pause by `pause resume`), or expired after two sessions by housekeeping | agent |
| 13 | Working state | **Unverified hazards** | What is suspected to be dangerous right now, and must not be fixed without checking first? | a board row labelled `hazard`, resolved by its close (§7.4) | agent |
| 14 | Record | **Decisions** (with negative results) | Why is it this way, and what was rejected? | **record**, one file per decision, append-only (§6.5) | stamped with actor |
| 15 | Record | **Session ledger** | What happened in each session, with receipts? | append-only, one entry per session, written by `session.*` operations (one file under the engine lock, not a record kind, §8.0.1) | agent |
| 16 | Record | **Evidence and plan docs** | What did we measure; what is the plan for item X? | ACTIVE-PLAN → FROZEN | agent |
| 17 | Record | **Archive** | Where did X go? | moved verbatim; redirect table | agent |
| 18 | Verification | **Tests and proofs** | Does the behaviour hold? | code | agent |
| 19 | Verification | **Trace and existence guards** | Is intent ↔ criteria ↔ tests complete, and does the prose still name live code? | code | agent |
| 20 | Verification | **Doc and working-state guards** | Is every component within its schema and caps? | code (versioned package) | agent |
| 21 | Verification | **Verification state** | What has been proven on *this* tree? | generated | tooling |
| 22 | Ephemeral | **Scratch** | Somewhere to put things before they are judged | throwaway | — |
| 23 | Ephemeral | **Memory** | What has the owner taught agents that isn't a rule yet? | accretes; promoted or pruned | agent records the owner's feedback |

**Terms:**
- A **baton** is a session-stamped note of a step a session skipped.
- A **pause record** is a session-stamped note of work left mid-flight (§6.4).
- A **session key** is `YYYY-MM-DD` plus a letter, minted by `session.start` under a lock
  (§5.5).
- A **record** is one OKF file of a **record kind** the engine owns (§8.0.1). The engine owns
  its frontmatter and lifecycle; its body is prose. Components marked **record** in the table
  above are record kinds; the rest are hand-written documents checked by the doc guards.
- **Housekeeping** is the repair pass the engine runs at session start and before close
  (§6.11): first a script that calls no model, then small agents with restricted tools only
  where something must be read.

### 2.1 Separations that are load-bearing

| Kept apart | Why |
|---|---|
| Orientation note vs session ledger | Otherwise the banner becomes a second log, stacked session on session (P6). |
| Owner-question **row** vs free-floating **badge** | A marker with no limit on where it may appear drifts into meaning "see also". Each owner question is a **board row** in its own id series (`ASK-n`), ranked under the same caps. A separate question queue would be a second list beside the board. |
| Board vs baton | Batons that never expire become a second backlog: a baton that survives two sessions is not a baton, it is backlog. |
| Contract vs decision log | A contract that indexes the decision log grows without bound; the contract holds rules, decisions hold reasons. |
| Contract vs residual-risk register | The register holds residual risks, the traps a session must know, not a second contract. |
| Residual-risk register (durable) vs unverified hazards (volatile) | Merged, a durable lesson would be deleted whenever a hazard is "fixed". |
| Status vs method | Runbooks survive when the status around them is archived. |
| Stories vs criteria | The owner speaks in stories, not test-grade prose; criteria must be precise. The gap between the two is accepted, guarded (G-T1, G-T6) and kept in step (§6.2 item 6). A repo may also keep the owner's words in a kind of their own, which its stories cite (§3.2). |
| Ledger vs archive | The ledger records events; the archive receives pruned material verbatim and never repairs it. |

---

## 3. The intent layer and the correctness chain

### 3.1 Charter

**Contents:**
- goals, each with how it is measured;
- non-goals, and anti-goals (what must never happen);
- the next milestone with its exit criteria, and the `Last rerank:` line (§6.14);
- ranked principles, so tradeoffs have a known answer;
- owner mandates;
- the humans who give intent, and their roles (§6.5).

**Rule:** one charter per repo, signed off by the owner. Agents change it only through an owner question, then a
decision, then the edit, except the `Last rerank:` value, which a rerank writes (§6.14). Every goal is served by at
least one story (G-I1).

**Goal ids:** each goal leads a row of the charter's goal table with its id, `GOAL-n` (P3; a
charter that uses `G-n` keeps it), so the guards can read it: `| GOAL-1 | <goal> | <how it is
measured> |`.

**Bootstrapping cost to the owner:** about one page, given in chat (§6.9).

### 3.2 Stories: the owner's voice

**The owner's input is always free prose,** or simply a feature or a goal stated outright. No
template is ever imposed on the owner, and the agent never rewrites the owner's prose into one.
**Templates belong to criteria:** BDD scenarios follow the Gherkin template (§3.3). A stated
**goal** goes into the charter; a stated **feature** becomes a story.

**Where stories live.** Either is fine, and a repo may use both:
- one story per file (`STORY-n`; id prefixes are per-repo config, `[kinds.*].prefix` in
  `context.toml`, with the defaults in §10); or
- numbered sections of a per-feature **PRD** (`docs/issues/<slug>/PRD.md § N`), each carrying
  the owner's words with a date, e.g. `(OWNER: "make Ctrl click include the cursors row")`. The engine does not read
  this form: its stories are checked by hand.

**Each story carries:**
- an id or section ref;
- a date;
- `actor:` **who gave it, recorded explicitly**: `owner` in a single-owner repo, `human:<id>`
  when the charter names several humans (§6.5), or `agent (reconstructed from …)` when
  back-filled (§11.4). **Git blame is not enough:**
  - the agent writes and commits the text, so the git author is whoever's credentials the
    session runs under, not who spoke;
  - two humans using one remote-control setup look identical in blame;
  - blame breaks when text is moved, reformatted or archived.
- `via:` (optional) the channel, e.g. `remote-control session <key>`, `issue #n`, `commit <sha>`,
  `direct edit`;
- a status, `story_status: live | unspecified | unconfirmed | retired` (OKF reserves `status`,
  §9.3.1);
- `goals:` the charter goal(s) it serves, by id (`[GOAL-1, GOAL-3]`; G-I1).

**Owner words are verbatim.** Agent text inside a story is labelled `AGENT:` and becomes owner
intent only once accepted.

**Amendments** are dated additions, never silent rewrites.

**As records:** a story file is an append-only record (§8.0.1). `record.new` (CLI
`record new story`) writes the owner's words with `actor`, and `via` where it is given; `record.amend` appends an
entry under `## Amendments`, keyed by session and actor; `record.stamp` freezes `body_sha` once.
The body hash (G-D10) makes "verbatim" mechanical: rewriting the owner's words goes red, and
`record.new` refuses words holding a `## Amendments` line, whose text below it the hash would
leave out (§6.5).

**Retiring a story** is owner intent too, so it is an operation that records who and why:
`record.retire(id, why, by, superseded_by)` (CLI `record retire`).
- **Whose call:** `by: owner` (or `human:<id>`), with their words verbatim as `why`; or `by:
  agent`, only to replace a broken record (the wrong goal, actor or status when it was created)
  with a new story named in `superseded_by`, which carries the story's words as typed. An agent
  never withdraws owner intent on its own.
- **What it records:** `story_status: retired` (with the derived `status: deprecated`, §9.3),
  `superseded_by` on the story and `supersedes` on its successor, and the reason as an amendment
  (`retired (by <who>): <why>`), so the why lives with the story.
- **A retirement is final.** No operation undoes it, and a hand edit that undoes it is red: to
  bring the intent back, record a new story. Nothing retires a story on its own: one retired by
  hand (no logged `retire`) is red (G-I2) until `record.retire` is run on it, on the call of
  whoever may make it (above), so who and why are recorded. The stories an adopting repo retired
  before it adopted the engine go through it the same way, with the owner's words from the one
  batched answer of §11.4. A story is never created retired: only `record.retire` writes a
  retirement or a story link.

**Confirming a story** an agent reconstructed is owner intent too, so it is an operation that
records whose words: `record.confirm(id, words, by, status)` (CLI `record confirm`).
- **Whose call:** `by: owner` (the default) or `human:<id>`, with their words verbatim. An agent
  never confirms a story.
- **What it records:** `story_status: live`, or `unspecified` while no criterion comes from the
  story yet (G-T1), and the words as an amendment (`confirmed (by <who>): <words>`). The `actor`
  stays the agent's: the text above `## Amendments` is still the reconstruction.
- **A reconstruction starts `unconfirmed`,** and only a logged `confirm` moves it on; a
  confirmation is never undone. Nothing confirms a story on its own: a reconstruction made `live`
  or `unspecified` by hand (no logged `confirm`) is red (G-I2) until `record.confirm` is run on
  it with the owner's words, so whose words confirmed it are recorded. A successor that replaces
  a confirmed reconstruction starts `unconfirmed` again and is confirmed by asking the owner
  again, in the words of that new answer: their earlier confirmation is never quoted for it, and
  `record.confirm` refuses words that confirmed a story the successor replaces, directly or down
  its `supersedes` chain.

What each operation checks and writes, step by step: `manual-mode.md` § context-engine record
retire and § context-engine record confirm. Lint (G-I2) re-checks the stored files: a
retirement or confirmation no logged operation made, or one a hand edit has undone, is red. A
retired story is history: G-I1, G-I2's provenance checks and G-T1 do not read it.

PRD sections are not separate files, and the engine does not read them: no `context.toml` key maps them, and G-I1,
G-I2, G-T1 and G-D10 cover story records only.

**Words kept apart from stories (opt-in).** A repo may keep the owner's words in a kind of their own, apart from the
stories, by naming that kind in `[guards] words` and making its stories kind `replaced` (§8.0.1). Anything else behaves
as above, and a repo that sets neither changes nothing on upgrade.
- **A words record is one whole message** of the owner's (or of a `human:<id>`), verbatim, with `actor: owner` or
  `human:<id>` and nothing else (`record.new`, and G-I2 at rest). It is append-only and hashed like any append-only
  record; `record.amend` is refused, because a later message is a new record. What the owner was answering goes below
  their words on lines that start `AGENT:`.
- **Placeholders.** Records may be published and a stamped one cannot be trimmed, so secrets, personal details and
  other people's names are replaced, before the record is written, by a mark that says what stood there:
  `[left out: name]`, as `--msg` writes it (§6.2); older records have `{person name}`. Reread the text as a stranger
  would. No guard can judge this.
- **A story is then an agent's statement** of what the words ask for, written and edited by hand like a task body: its
  `actor` is `agent (<who wrote it>)`, it has no `body_sha` and no amendments, and git is its history. Its `words:` list
  the records it rests on: words records, and decisions. Where the statement and the words disagree, the words win.
- **A story that is `live` or `unspecified` cites at least one record holding the owner's words** (a words record, or a
  decision whose actor is the owner's), and every id in `words` is a words record or a decision: refused at `record.new`,
  red in G-I2 at rest. Whether a cited decision was superseded later is not read at rest, since no edit would be to blame.
- **An invented story** states in `invented:` the idea it illustrates, may cite nothing, needs no criterion (G-T1), and
  never proves owner intent. `invented` is a sentence, not a flag.
- **Owner authority: when the owner's words count.** Words that count are ones an agent may rest its own decision on
  without asking the owner again; words the owner withdrew stop counting. In detail (`ask.decide` sources,
  `decision.accept` `covered_by`): a story counts only when it is `live`, not
  invented, and at least one record in its `words` counts, a words record or an owner's decision that stands. A statement
  never counts by itself. A words record counts when its actor is the owner's and its `status` is unset or `stable`,
  until a story citing it is retired and no other story, neither retired nor invented, cites it. So withdrawn words stop
  counting; so do the words that withdrew them, which the retired story cites too, unless another story cites them for
  something else they ask. A words record is never given another `status`, nor a `ruled_by` (it would be the ruler's
  call, not the owner's): `record.new` refuses both, and G-I2 fails them at rest. `record.new` refuses a story citing words that no longer count: the owner's new message brings
  an intent back. At rest that citation is not read (a retirement would turn another story red with no edit to blame), so an id
  added to a standing story's `words` by hand makes those words count again, and git shows who added it.
- **Retiring** (`record.retire`): by the owner, `why` must open with the id of a record that holds their withdrawing
  words, then a colon (`SAID-n: ...`; several ids may stand before it). Only those ids are taken, and the reply names
  them, and each leading id it ignored because it names no such record: an id after the colon may be words that still
  hold. At least one must be new to the story, and they are added to
  its `words`; one message may withdraw several stories. By an agent, the successor must not be invented and its `words`
  must include every id in the old story's, so no owner words stop counting on an agent's call. The reason goes on a dated line under `## Log`. **`record.confirm` is refused:** record the owner's words, add the id to
  `words:` and set `story_status: live` by hand; G-I2 checks it.
- **Lint catches most hand edits that would silently cancel the owner's words, not all;** the cases it misses are
  listed last. A `retire` op line keeps the `words` the story ended with
  and which standing stories still cited each. G-I2 then fails an id of a words record added to a retired story's `words`,
  and a standing story (an agent's successor, say) that kept words counting but has since dropped them, been marked
  `invented` or lost its file, while no other standing story cites them. A later retirement of the last story citing them is a withdrawal,
  so an edit that stopped nothing when it was made is never blamed. Not seen: a retirement whose line lacks those keys (an
  older engine's), an id added just before a retirement, an edit older than the latest retirement to list the words (its
  red clears then), words brought back by hand after it and dropped again, and a deleted
  words record that no standing story cites. Words no retired story cites count whatever stories drop them.
- **A message that withdraws one thing and asks for another:** record the new story first, citing the message, then
  retire the old one. If the retire already ran, or the new instruction became only a task, add the message's id by hand
  to `words` of a standing story that asks for it: the message counts again, and a new story may then cite it.
- **`why(id)`** on a words record or a decision also lists the stories whose `words` hold it and the tasks whose
  `source:` names it.

**Intake classification (§6.2):**
- **behaviour-shaped intent** ("the user can…", "when X then Y") becomes a story;
- **choice-shaped intent** ("do it with X", "don't pursue Y", a priority) becomes a
  **decision** with `actor: owner`, or a charter edit if it is a goal or non-goal.

Owner intent therefore has exactly one home per kind (P1). G-T1 applies to stories only.

**PRD lifecycle:** a PRD is archived only when the PRD **and every issue under it** are done,
in the same change. An issue left listed as ready after it shipped makes a later session
believe it is still open.

### 3.3 Criteria: the definition of correct

Each criterion has:
- an id, or a scenario tag;
- the story section or decision it derives from (its `from`). **Its actor is its source's:**
  no actor column is kept, and G-T6 checks that the source resolves;
- a status:

| status | meaning | requirement |
|---|---|---|
| `tested` | a test checks it | the claiming test exists (G-T2) |
| `planned` | no test yet | none: the status itself marks the gap, and nothing counts it |
| `manual` | checked by a hand-run driver | the **driver** declares which criterion or decision it checks (`@scenario`, `@decision: D-N`, or `@ties: none - <reason>`) |
| `deviates` | deliberately not met | references a deviation-register entry (G-T7) |
| `retired` | no longer intended | references the decision that retired it |

A `manual` criterion whose driver is re-run by date carries that date in an optional
`stale_after` column of its table, as an absolute instant; G-D4 is red once it passes (§9.3).

A `manual` criterion is a gap in the gate (P19): a board item to automate its driver stays open
while the criterion is `manual` (G-T8, §8.2).

**Owner sign-off** is separate from test status:
- `verified:` in OKF terms, naming `human:owner` and when (its shape is not settled, §9.3);
- **inform and proceed:** agent-drafted criteria are live as soon as they are created. The
  owner is informed through the digest and pushes back if something is wrong;
- a story the owner tags `sign-off: required` holds its criteria at `planned` until the owner
  signs them off. This is opt-in.

So the owner's silence never blocks work, and the owner can still require approval where they
want it.
**"Inform" must actually reach the owner:** see the digest in §5.6.

**The form depends on the kind of project.** The chain's shape does not:

| Kind of project | Criterion | Its test |
|---|---|---|
| Product / app | BDD scenario | e2e, component or unit test |
| Library / algorithm | property or invariant | property-based or fuzz test |
| Port | parity with a reference | oracle or parity test |
| Numerical / perf change | moves only within the declared tolerance | frozen baseline plus comparison |
| Research | **a direction plus measures** (§3.3.1); thresholds only where real | scored runs that move the frontier on held-out data without regressing guard measures, results in tracked docs |
| Formal | theorem | proof plus model ↔ code correspondence pin |

#### 3.3.1 Research repos

Bringing the repo closer to the goal is the entire point. The goal still needs a definition of
success, which is usually the end goal of the research (e.g. make speech more intelligible), but
it may have no threshold, only a direction. So a research repo replaces pass/fail criteria with a
**direction, measures and a frontier**:

| Part | What it is | Who | Example (speech separation) |
|---|---|---|---|
| **Direction** | the end goal, as a direction, not a threshold | human (charter) | "separate each talker from everything else"; output serves speech-to-text **and** human listening |
| **Measures** | proxies for progress, agent-proposed, human-confirmable, each with **its known blind spots** | agent proposes; human may veto | SI-SDR, PESQ, ESTOI, DNSMOS; "DNSMOS cannot see a dropped turn, so never judge on it alone" |
| **Ground truth** | the human judgement the proxies stand in for, sampled now and then | human | the owner listens to a fixed set of outputs |
| **Frontier** | best-so-far on each measure, dated, on fixed scene sets | generated from results docs | a table of the best median SI-SDR per method |
| **Targets** (optional) | a threshold, only where one genuinely exists | human | a DNSMOS target |

**What counts as progress** (the research equivalent of a passing test):
- a change **moves the frontier** on the primary measure;
- on **held-out** data. Score any change to a selection rule on a fresh set, because a set that
  has been looked at is no longer held out;
- **without regressing the guard measures**. A gain on one proxy that the others contradict
  is a suspected proxy failure, not progress;
- and is periodically **checked against ground truth**, because the proxies can drift from the
  direction (Goodhart). When the human's judgement and the proxies disagree, the human wins,
  and the measure set is revised by a decision.

**Success** is not reached; it is approached. A line of work stops when the frontier stops
moving (diminishing returns, recorded as a negative result) or when a human says it is good
enough, which is a decision.

- **All the work is tasks that move the repo toward the direction:** testing new algorithms;
  literature review and collating references; downloading datasets; building the methods to be
  compared. These are not criteria, and need no criterion each. Each task names the goal it
  serves, and its outcome is evidence (a results doc, a reference note, a dataset card), or a
  negative result in the decision log.
- **Progress is the ledger of measurements:** dated results docs, each method scored the same
  way on the same evaluation sets, with held-out sets kept fresh.
- **The harness still gets ordinary tests:** metrics, data loaders, scorers and vendored
  libraries. A wrong metric silently moves you *away* from the goal while looking like
  progress. Vet research code against its paper.

**No prose-requirements layer by default.** Prose criteria that name implementation symbols rot
silently: they keep describing deleted code, and criteria still tagged `planned` keep
describing behaviour that has shipped, with every guard green. The cause is prose naming symbols, not the number of layers.
Hence:
- no separate prose-requirements (FR) layer between stories and criteria;
- an **existence guard against the code** at every prose layer (G-T3);
- **behaviour verified against the code** (P13).

NFRs and data-model law go in the charter, or in an NFR doc with its own invariant → test map.

**Unspecified semantics: pin first, then specify.** When existing behaviour nobody specified
must be preserved, write tests that pin it empirically, then write the criterion from the pins.

### 3.4 The chain

```
charter goal ─► story (owner) ─► criterion (agent) ─► test (agent) ─ ─ ─► code (derived)
                     ▲  ▲                                  ▲
   choice-shaped     │  └── criteria census on design change (KEEP / rewrite / retire)
   intent → decision ┘                                     │
                         tests and drivers may also tie to a decision (@decision: D-N)
```

| Link | Written by | Guard |
|---|---|---|
| goal → story | hand (intake) | G-I1 |
| story → criterion | hand (agent) | G-T1: every `live` story has at least one criterion, or is `unspecified` **with a board task to specify it** (an owner question only if the agent cannot tell what the story means). G-T6: every criterion's story ref resolves |
| criterion → test | hand: an annotation in the test or driver | G-T2: every `tested` or `manual` criterion is claimed by a test or driver, and every annotation resolves. The guard sees annotations, not coverage. **Not required:** that every test name a criterion. Tests may be internal |
| test → code | **derived** from coverage or imports | **proven, not declared:** G-T5 mutation per criterion |
| design change → criteria | census (§6.2 step 6) | the census output is an evidence doc. Retirements carry the decision id |

**Rules:**
1. **Stop hand-written links at the test.** A test-to-code map, used for impact analysis, is
   generated and disposable.
2. **A link proves existence, not truth.** Being traced by a scenario is not the same as being
   true. Hence G-T3 (prose names live code) and G-T5 (mutation).
3. **Structural claims get hash pins.** A claim about *structure* (model ↔ code correspondence,
   "implemented as a sparse bitmap") may cite `file::symbol`. The citation is resolved, and
   pinned by a body hash. **Calibrate the pin:** pin only what the claim is about (e.g. the
   *shell* of a class), because a pin that trips on every edit gets re-pinned without anyone
   reading the change. The pins and their guard, G-T4 (§8.2), are added when the spec first
   makes a structural claim (§11.2).

### 3.5 Deviation register

- **Append-only:** one record per deviation, each naming the criterion it affects, the reason,
  and who decided.
- **A companion view of what is open today** is allowed, as a generated query over the records.
- **The enforceable check (G-T7):** a `deviates` criterion must reference a register entry.
  No tool detects an *undeclared* deviation in general. A failing test is just a failing test,
  and P14 says the code is presumed wrong.

A repo adds the register, as a record kind with its own id prefix, when its code first
deliberately departs from the spec (§11.2); this half of G-T7 comes with it.

---

## 4. Drift: kinds and guards

Drift ids are `DR`, to avoid colliding with decision ids.

| # | Drift | Guard |
|---|---|---|
| DR1 | A story with no criterion; a criterion with no test | G-T1, G-T2, G-T6 |
| DR2 | Prose names a file, symbol or route that no longer exists | **G-T3: existence check against the code** |
| DR3 | Prose is semantically false while naming only live symbols | **no guard catches this.** Mitigations: the criteria census on every design change; G-T5 mutation; a reviewer's judgement |
| DR4 | Code changed under a structural claim | G-T4 hash pin |
| DR5 | A doc cites a deleted file or symbol | G-D3 |
| DR6 | A hand-typed number that could be derived goes stale | G-D5 |
| DR7 | A test passes without checking the behaviour | G-T5 mutation; sabotage |
| DR8 | The suite or corpus silently shrinks | G-V2 floors |
| DR9 | Working docs drift from reality | G-W rows, G-D8 |
| DR10 | A generated index that is wrong but byte-identical to its regeneration | generate listings from record frontmatter, not from parsed prose, so the misparse cannot happen, and print or publish them on demand rather than store them (§6.5); G-D6 content assertions from a cutoff id onward for a repo's own indexes still built by parsing prose |
| DR11 | A guard bounds one dimension and growth moves to another | target the growth mechanism (stacking check) plus a byte backstop |

---

## 5. Working state

### 5.1 Orientation note (`HANDOFF.md`)

**Contents:**
- a **banner** with exactly **one session key** (the stacking check, G-D8), holding the
  **durable** hand-written lines: what stays true across sessions (the repo's purpose, owner
  rules, lessons, standing facts not derivable from the records);
- **next session**: the start sequence.

Open batons and pause records are not kept here: `orient` lists them from the records (§5.4).

**No session history.** In small repos an inline board is allowed (§5.2).

**What the banner does not hold:** anything `orient()` generates from the
records, because a hand-written copy goes stale the moment a record moves: the board's NOW and
NEXT, the questions to raise, the open sessions, the upstream and push state (`Upstream`), a CI verdict owed on the last push, and
the last close's rows, digest and still-owed lines (`Last close`, read from the ledger). A
banner line that restates one of them is a second copy to rewrite at every close. Nor does it hold any board
item's state: a line naming a task, question, baton or pause record that is closed fails G-W14
(§8.4); cite the decision that holds the rule instead.

**Read on demand.** `orient()` prints the banner (§6.1), so a cold session often needs nothing
else. A close counts the context the session started with (§7.1), so a banner or a rule that
grows shows there.

**Replaced only when a durable line changes**, safely for several writers (§5.5). Batons and
pause records are records of their own (§5.4), so the replaced part is only the banner and
"next session". A clean close that changed no durable line leaves the banner as it is, and its
op line says so (`kept <key>`, which G-W1 reads); one that did passes the new
banner to `session.close(banner=..., seen=...)`, or writes it with `banner.set(text, seen)`.
Either refuses if the banner changed since this session last saw it. A banner is kept only once
a close has written it (`set`): one from before this rule may still copy what orient
generates, so a repo's first close under it cuts the banner, and both the close and G-W1 refuse
`kept` until then. Not checked, beyond G-W14's closed items: that a kept
line is still true (the closer's judgement; fewer hand-written lines make it a small one).

**Caps:** the stacking check first; then lines, bytes and line width as backstops. A line cap
alone does not hold: the bytes grow back as sessions stack updates.

**Subtree notes are allowed** for a large subsystem. A subtree note does not rank anything.

### 5.2 Board: tasks and owner questions together

**Three sizes:**
1. **Inline table** in the orientation note (`HANDOFF.md`): `# | id | what | status / blocker | spec`. Only for a
   single-session repo with few items.
2. **One file per item, no CLI.** The cheap step up; it removes most concurrent-edit
   collisions.
3. **Task tree plus CLI**, where the board is a query and nothing is committed as a board.

**When to move up a size:**
- the first trigger is **more than one session working the board** (P12);
- then: the orientation note shows stacked updates, or sessions still read it for item detail.

**Adopt the next size by trial:** run it in parallel first, with a pre-registered rubric and
a single revertible cutover commit.

**Item schema** (files or CLI):
- frontmatter: `type: Task` (OKF), `id, title, brief, pri, deps, state, created, moved,
  updated, closed, source, labels`; a question also carries `last_asked`, `blocks` and, once
  answered, `answered`;
- `goals`: the charter goals (`GOAL-n`) a task serves, at least one, set at `task new --goals` and
  changed by `task set`; G-I1 checks every open task's goals against the charter where
  `[guards] task_goals` names the kind, and the write refuses a goal the charter lacks. Closed
  tasks are history and are not read. The re-rank (§6.14) cites them;
- `labels`: one word each, lowercase, given at `task new --label` (repeatable) or by `task set`,
  and shown on the board line: `bug` (what exists does something wrong; it changes no cap, tier or
  close check), `hazard` (§7.4), `epic` (its job is to do other tasks, so it may wait on a blocker
  below NEXT);
- `brief`: ≤120 characters, **a constraint, not a summary**;
- body: summary, `## Traps`, and `## Read first`, whose relative links and `file::symbol`
  pointers G-D3 resolves on an open item when the board directory is among the docs `[guards]
  links` lists (Not checked: how many links there are, so an empty list passes); and `## Log`,
  which `comment` and `close` append to and which is never replaced.
  Sessions keep reading the orientation note for item detail until items carry these sections.
- **Near-duplicates:** `task new` scores the new item against every item of its kind, open and
  closed (TF-IDF cosine similarity over title, brief and body). At `[working] dup_threshold` (0 is
  off) or above it refuses, writing nothing, until `not_dup` names every match, which the item's
  `## Log` records; below it, the reply names near matches. `task find` ranks the board by the same
  score and finds more than the refusal does. An item that does not parse blocks neither: both
  replies name it as not compared. Not checked: meaning (a reworded duplicate can score
  low), other kinds, questions, imports, and items filed in another worktree at the same time.
- **`## Design review`** (P17, P18), required before a task above the threshold is promoted to
  NOW. It names the affected persons; lists each foreseeable risk as *eliminated*, *reduced (how,
  at which rung of the P17 ladder)* or *residual*; and answers P18's F, A, M and E in one line each.
  **Threshold:** the task adds a record kind, a guard, an operation that writes or commits, a git
  operation that can lose work, a long-lived process, or anything shipped to other repos. Other
  tasks skip it (P8).
  - **The threshold is declared, not computed:** the task's author sets `review: [<trigger>, ...]`
    (`task set`), each value from `[working] review_triggers`, one per clause above:
    `record-kind`, `guard`, `write-op`, `git-loss`, `long-lived`, `shipped`. Any other value is
    refused. No `review` field means below the threshold.
  - **Line format**, one line each: `affects: <who>`; one or more risk lines
    `- <class>: <risk> | rung: <rung> | why: <why> | control: <guard or rule>`, class
    `eliminated`, `reduced` or `residual`, rung from the P17 ladder (`eliminate`, `reduce`,
    `collective`, `individual`); `reduced` needs a rung, `residual` a rung, `why` and `control`; a
    risk controlled only at `individual` is a `residual`, so it reaches the register (P17);
    then `F:`, `A:`, `M:` and `E:` lines. The template is in the runbook (§ task promote); a
    template line left unchanged counts as missing.
  - **The refusal:** an item carrying `review` is not promoted to NOW, nor edited while at NOW,
    until the section passes; `review` is not removed while the section lists a residual. Lower
    tiers are not checked. G-W12 re-checks the stored files.
  - **What close does:** `task close` appends each `residual` line to the register (§7.4) as the
    register's next id, once per task and risk however often the task is reopened and closed. A close
    refuses an unready review, and residuals with no register configured. G-W13 re-checks the
    stored files.
- **`## Kill bar`**, when a task's fate rests on a run: the bar written down before the run (the
  measure, the threshold, what fires it), so the bar is on record before the result is known. Its close must
  give a verdict against it, `task.close` with `verdict`: `KILL` (the bar fired), `PASS` (it did
  not) or `VOID` (the run cannot judge it, e.g. an invalid measurement), then a colon and the
  evidence. The close refuses a bar with no verdict and a verdict with no bar, and writes the
  verdict into the item's `## Log` and the close's commit message, so the bar and the verdict are
  linked where an audit reads them; a closed item's bar is not rewritten, and a heading that
  differs from `## Kill bar` only in case or spacing is refused, not passed by. While the item is
  open its bar can still be rewritten or emptied (a bar is corrected before its run); only the
  op log's `section` lines show when, so whether the bar predates the run, and whether the
  verdict follows from the evidence, stay the reviewer's call.

**Edit rules (task tree):**
- frontmatter changes only through operations carrying the session key;
- `moved`, which drives staleness warnings, is never hand-edited;
- bodies are rewritten whole by hand, or one section at a time
  (`task.section`).

**Ranking:** NOW (exactly 1), NEXT (≤5), LATER, SOMEDAY, HOLD. HOLD, the optional last tier of the
task kind, is held: parked until something outside the board releases it, so it is never ready.
No NOW rule and no rerank counts it, it has no cap, and it enters with a comment naming what
releases it. Where the clock is what releases it, the item carries `not_before`, a timestamp with its offset
(`task set`, which refuses a time still to come on anything but an open task at HOLD): before that
instant it neither leaves HOLD nor closes, housekeeping's close included, and the way to do it early or
drop it is to unset the field. Once the time has come orient lists it, at every session start, until it
is moved, closed or given a later time; nothing moves it by itself, and it starts and closes like any held
task. `task list` and `task show` print the time. With G-W5 off, nothing is refused. Below NOW, owner questions and other items are counted apart, each against the tier's
cap; NOW holds its one item whatever the kind. An owner assignment overrides the ranking. A task that waits on an open
item below NEXT does not enter NEXT or NOW, and an item is not moved below NEXT while a task there waits on it; the
engine refuses both, except for a task labelled `epic`. Do not re-rank at session start. Ranking runs at two cadences:
- **the standup, at every clean close** (§6.3 item 4): a light reorder of what the session
  touched, with no full read of the board;
- **the sprint, the full re-rank** (§6.14): every open item read against the charter's goals and
  its next milestone, when NEXT holds no task while tasks not at HOLD are open (orient says "rerank due";
  NOW does not count), or when the owner asks. Orient flags it; it never runs it. Re-ranking every
  session, or every time NOW empties or owner direction lands, would spend that read when the
  order is unlikely to have changed.

**Cross-repo work:** the task lives in the repo where the outcome is needed; other repos carry
a pointer row.

**Closing:** a closed item leaves the board, with a `closed:` line in its own `## Log` and its id
in the session's ledger `rows:`. Nothing is open and done at once. Taking the NOW item off NOW
(closing it, answering it if it is an owner question, or demoting it) while tasks not at HOLD stay
open leaves G-W5 red: the operation still succeeds, and its reply says so and asks the owner which item
to promote (the engine picks none). When NEXT holds no task, the sprint is over: the re-rank
(§6.14) proposes what comes next.

**Closing does not move the file.** Close sets `state: closed`, and the engine derives OKF
`status: deprecated` from it (§9.3). `list --state closed` shows closed items apart, and a path
that never changes is a stable OKF concept id. A repo with a `closed/` directory may migrate it
into the flat directory once the schema carries `state` (§11.4).

### 5.3 Owner questions are board rows

- **Own id series** (`ASK-n`), ranked in the same tiers as tasks.
- **Each question states:**
  - the question, answerable in one line;
  - its **context**: what led to the question, so the owner need not reconstruct it;
  - why it is owner-only (the "who decides" test, P8);
  - **two or more options**, with the agent's **recommendation** and its reasoning: one the
    agent holds with reasonable confidence, and the why in a line. Spend only cheap effort on
    reaching it: reading, a quick probe, a short subagent. Not a long `fable` session (the
    triage's one arbiter call, below, is the most a question gets), and not building and testing
    a feature to find out. Where a recommendation would cost too much to reach, or genuinely
    needs human judgement, the question says which, and why, in place of one. A NEEDS CONTEXT question
    (§6.5) states no options and no recommendation: its recommendation reads `none (needs context)`,
    then what is missing;
  - what it blocks: the blocked tasks declare `deps: [ASK-n]`, and closing the question
    unblocks them.
- **Rationing:**
  - promoting a question to NEXT obliges the session to **raise it in chat**, one line each,
    in that session;
  - an `asked:` receipt in the ledger proves it, and a missing receipt is red; a receipt names the
    questions whose ids it opens with, so one that opens with any other word (`none raised: ASK-30 ...`)
    proves none;
  - questions have their own count, up to the NEXT cap, which bounds how many are being pressed at
    once without taking a place from the work.
- **The board is the owner's only tracker for questions,** so the agent must ask, and keep reminding:
  - every open question carries `last_asked: <session key>`;
  - **at session start**, the session raises, in chat, one line each, every NEXT-tier
    question plus any question that is **overdue**: not asked in the last 5 sessions or 7
    days, whichever comes first;
  - if the owner says "later", that is recorded and `last_asked` is re-stamped. The question
    stays open, and **"later" is never treated as an answer**;
  - **G-W8** refuses a close while an overdue question has not been raised this session;
  - only humans on the remote-control channel are reminded in chat; questions for anyone else
    stay as board rows.
- **Closed only by an owner answer**, which becomes a decision with `actor: owner` and is
  recorded **immediately** (§6.4 item 0), or, for a question already open that the triage finds
  derivable, by the agent's own decision (`ask.decide`, below): PROVISIONAL, never `actor: owner`,
  never `answers:`, written and the question closed in one write, named in the close digest, and
  superseded by the owner's decision if the owner answers it later. `task close ASK-n` is refused, and its remedy
  names `ask answer`. **A one-off permission** (the owner says yes to one thing, a push of `main` or a release,
  making no choice that later work must keep) is the one answer that mints no decision:
  `ask answer --grant` writes the words verbatim into the question's own `## Grant`
  section, `Owner, granting ASK-n: *"<words>"*`, and its `answered:` holds that section's hash in
  place of a decision id, which G-W4 checks at rest; the session's ledger stub gets a `granted:`
  line, and `session close` refuses a summary that does not quote each grant's words, so they
  reach the owner digest too.
- **One reply may answer several questions.** `ask.answer` takes their ids together, one title
  each, checks every one before any write and writes all or none, one decision per question, each
  holding the whole quote and naming the others. Where the owner said yes to what was recommended,
  it copies each question's Recommendation into its decision under `## Accepted recommendation`:
  the agent's text, quoted line by line outside the owner's quote, so the record says what the
  words approved. A question with no recommendation is refused.
- **An answered question never reopens:** `task reopen` refuses a question carrying `answered:`
  and never clears it; the answer changes through its decision (amend or supersede), and a
  follow-up is a new question citing both. A question closed without an answer may reopen,
  except one an agent decided (`agent_decided:`, below): that one reopens only through the owner's
  answer, which overturns it.
  `ask answer` likewise refuses a question that already carries `answered:`, so no question is
  answered by two decisions; the remedies name the decision that stands now, following `superseded_by`.
- **Partial owner words** go through `ask.comment`, never `ask.answer`: they are recorded verbatim at once and
  leave the question open.
- **Operations:** `ask.new` refuses a body that lacks the context, two options or the
  recommendation with its reasoning (or the exemption that stands for it; a template placeholder
  counts as nothing), and G-W4 re-checks every open question's stored body; `ask.raised([ids])` stamps `last_asked` and writes the `asked:`
  receipt; `ask.later(id)` re-stamps without answering; `ask.comment(id, words)` records the owner's partial
  answer verbatim, blockquoted and dated, under the question's `## Owner words` (level 2, above the Log), re-stamps
  and never closes it, and `ask.answer` then cites the section; `ask.answer(id, words, title)` records
  the words verbatim as a decision with `actor: owner` under the given title, closes the question, and reports which
  tasks it unblocked. **An answer that delegates the ruling** ("you decide") is the owner's answer
  too, but the ruling is not their words: `ask.answer(id, words, title, ruling, ruled_by)` quotes
  only the delegating words, puts the ruling under `## Ruling`, and records `actor: owner asked`
  with `ruled_by` (§6.5); `ruling` and `ruled_by` come both or neither. **A question put to the
  owner in chat with no ask record** (a chat question tool), once answered there, is recorded by
  `ask.new(title, answered=words, decision_title)`: one milestone that files the question and
  answers it as `ask.answer` does, so the answer lands on the same rails (a stamped decision with
  `actor: owner` and `answers:`), never as a decision built by hand. What `ask.answer` would refuse
  is refused before anything is written; the question, closed before the commit, takes no place
  in its tier. **A grant** is `ask.answer(id, words, grant)`, or `ask.new(title, answered=words,
  grant)` for one given in chat: it takes no title and no ruling (a ruling is a call, so a
  decision), and refuses words holding a `## ` heading line, which would end the section; a
  granted question never reopens either, and a follow-up is a new question citing it.
  **An agent's decision** is `ask.decide(id, why, title, sources, opinion, opinion_by)`, for a
  question the triage (below) finds derivable. It refuses, before anything is written: a caller
  that is not an agent (its decision's `actor` is `agent (<model>)`, derived from the caller's,
  never `owner` or `owner asked`); an empty title, reasoning or opinion; no `sources`, an id that
  is no record or charter goal, or none owner-authored (a live story, an owner decision that
  stands, a charter goal; where the owner's words are kept apart, words that still count, and a story only through those it cites, §3.2); an opinion by the owner; a `## ` heading line in the reasoning or the
  opinion; a question that is not open, or carries `answered:`; and a session with no open ledger
  stub. It mints the decision (PROVISIONAL, `refs` naming the question and the sources, no
  `answers:`; the body holds the reasoning, `Derived from:` and the arbiter's opinion verbatim
  under `## Second opinion`, §6.5), closes the question with `agent_decided: {on, session,
  decision}` and writes a `decided:` line into the session's stub; `session close` carries it as
  a `decided:` receipt and refuses a summary with no one line naming each question with its
  decision (`ASK-n decided by the agent as DEC-n (overturn: ask answer ASK-n)`). Not checked:
  whether the question really is derivable, and whether the opinion agrees (judgement; the
  opinion is in the body for review). The owner **overturns** it with `ask.answer` on the closed
  question (their decision supersedes the agent's, the question gains `answered:` and stays
  closed) or **confirms** the decision with `decision accept`; G-W4 fails a question with
  `agent_decided:` that is open, names no decision, names an owner's decision, or is not in that
  decision's `refs`.
- **Triage before raising.** Before a question is filed, and before an open one is raised again
  at session start, the session sorts it into one of three:
  1. **derivable:** the answer follows from records it can cite (the charter's goals, the owner's
     live stories, the owner's decisions that stand, so none superseded, rejected or deferred; this
     document's principles may support it, never ground it alone), adds no goal,
     priority or preference, and is not a call P8 keeps for the owner (a push of the main branch, a release, a
     published tag, deleting untracked files, owner words, anything outside the repo). The
     session asks the arbiter (§6.6) for one second opinion, then records its own decision,
     PROVISIONAL, citing its sources (§6.5). If the arbiter finds it not derivable, or picks
     another option, it is not derivable: it goes to the owner carrying both views. An owner's
     DEFERRED decision counts as no decision: the arbiter decides the question, and may weigh the
     opinion that decision states, unless P8 or §6.5's list keeps the call for the owner; and the
     owner is asked to resolve the deferred decision, since they may have had more to consider;
     their yes is a new decision that supersedes it, their no sets it REJECTED on their words;
  2. **cheap to undo and leaving the direction unchanged** (P8): the agent decides it, PROVISIONAL,
     even when neither it nor a second opinion is sure; no `ASK-n` row is opened and no second
     opinion is needed;
  3. **the rest** is an owner question, stated as above. Where the agent cannot hold a
     recommendation with reasonable confidence, it adds the arbiter's opinion, verbatim, under
     `## Second opinion` in the question's body.
  Each call made under 1 or 2 is flagged in the close digest (§5.6), so the owner can push back.
  One arbiter call per question, one question at a time: a batch of them is a fan-out.

### 5.4 Batons and pause records

- **Baton:** a skipped step, stamped with its session key. The next session executes it
  **before its own work**. If one survives two sessions, it becomes a board task (G-W3).
- **Pause record** (§6.4), session-stamped, containing:
  - what was in flight;
  - the exact resume step;
  - the uncommitted paths and the branch;
  - where the evidence is;
  - which steps were deferred.

**Each baton and each pause record is its own record file** (session-stamped kind, §8.0.1), not a block
inside `HANDOFF.md`. So:
- **nothing is carried forward at close,** and a concurrent session cannot drop another's;
- `orient()` hands open batons and pause records to the next session before anything else;
- **expiry is mechanical:** housekeeping turns a baton older than two sessions into a task;
- `pause.open` **fills in the branch and uncommitted paths itself** from `git status`, and
  **commits its own record by path** immediately, with the op log, whatever the repo's commit
  policy; it refuses, keeping the record, when it cannot (§5.5 rule 4). Its list names only what
  stays uncommitted after that commit.

Operations: `baton.add(step, why)`, `baton.done(id, evidence)`,
`pause.open(in_flight, resume, evidence, deferred)`, `pause.resume(id)`.

These records are not ephemeral: they are tracked and committed, and they *expire*.

### 5.5 Rules for several writers

1. **Mint the session key at start, under a lock:** `session.start` computes
   `max(newest ledger key, banner key) + 1 letter` while holding the engine lock (a newest key
   from an earlier day gives today's date plus `a`), and immediately writes a **`kind: open`
   ledger stub** that reserves it. Two concurrent sessions therefore never share a key. The
   stubs also make:
   - **live sessions visible:** open stubs are the sessions in flight, and `orient()` lists
     them;
   - **crashes detectable:** a stub with 3 or more later closes or pauses since its last activity is taken for a
     session that died; housekeeping marks it `kind: abandoned`, with a digest derived from git and
     the op log (its commits, their `Closes:` lines, its op count), and files a baton (G-W11);
   - **a baseline for foreign commits:** the stub records HEAD as its `start head`, read under
     the same lock, and the close or pause keeps it; the session reconciles foreign commits up
     to it (§6.10 item 2);
   - **a link back from a follow-up:** a stub opened with `follows: <key>` names the closed
     session it continues (§6.3), and the close or pause keeps it too;
   - **a thread through one conversation:** a stub opened with `continues: <key>` names the
     closed session whose conversation it carries on (the owner replied after an eager close,
     §6.3); the close or pause keeps it, and `orient` reads the chain of `continues:` links back
     as one thread (`2026-11-06a > 2026-11-06b > ...`). A session has one link or none.
2. **Write the banner only if it is unchanged since you read it.** `banner.set(text, seen)`
   refuses when the banner's hash differs from the one this session last saw; re-read, merge
   and retry. **And only if lint would pass it:** it refuses a write that would add a failure of
   the orientation note's guards (G-D1, G-D5, G-D8), naming the remedy; a session close or pause
   checks its ledger entry the same way. A failure already in the file is lint's to report, not
   the write's.
3. **Baton and pause records are keyed by session.** Any session closes a baton by
   `baton.done` with evidence of the step done; a pause is closed by `pause.resume`;
   housekeeping expires them.
4. **The engine commits its writes by path, at milestones.** A milestone is a write that must
   reach HEAD at once:
   - **a task's close** (`task.close`): its commit is titled `<id>: close; <message>` and
     carries `Closes: <id>` (§6.10) and the close's optional message body, which holds the
     `Sabotage:` and receipt lines a finished task's commit carries. Given the work's paths, the one commit
     holds them too, is titled `<id>: <message>`, and is checked in full before anything is written;
   - **a hand-off:** a baton (`baton.add`) or a pause (`pause.open`), which the next session
     must find whatever happens to this one;
   - **the session's end:** `session.close` or `session.pause`, and `banner.set`, which a
     clean close that changed a durable line writes after its ledger entry (§6.3);
     `session.close` runs the close housekeeping and, when given one, the banner in its own
     batch, so the whole close is one commit and nothing of it is left uncommitted; and another
     session's end, `session.abandon` (§7.1).

   **Owner words and decisions wait** for a commit rather than each making one: a story or decision
   recorded (`record.new`), amended, retired or superseded, a story confirmed (`record.confirm`), a
   question answered (`ask.answer`, or filed already answered) or decided by an agent (`ask.decide`),
   and the owner's partial answer on one (`ask.comment`). Until committed they exist in one working
   tree and one transcript (§6.2), so the write's op line is marked `waits`, its reply says that it
   waits and what ends it, and whichever comes first commits it:
   - the session's own next commit, of any kind: one of paths takes them too;
   - the end of a turn in that checkout, or in a linked worktree of the project, where the plugin's hook
     runs (§6.9); it waits about 2 seconds for the engine lock, then leaves them. Without the plugin, the session ends a
     turn that recorded some with `context-engine commit -m "<what>"`;
   - any session's next engine write or commit once the oldest has waited 30 minutes;
   - the next `session.start` in that checkout, which says whose words it committed. A process killed
     in mid-turn leaves them until one of these, with no other limit.

   What commits another session's waiting words makes one commit for each session and lane, under that
   session's own key and co-author, of its waiting lines and any line on the same files, never its
   board edits. Where it cannot commit (a detached HEAD, a merge, a file deleted by hand), it says so
   and the words go on waiting; so does the write's own reply. `orient` counts and names what waits.

   Every other write (a task's new, set, comment, touch, section, dep, promote and reopen; a
   question's new, raised and later; baton done, pause resume; decision set, link, unlink, relink and
   import; record stamp and correct; session start; housekeeping) **stays uncommitted and goes
   into the next commit**, whoever makes it: it costs little to lose, and a commit per write
   would grow history by a commit per board edit.
   - **What a commit carries:** In short, a commit takes the session's own finished writes and what they cite, never a
     deletion nobody named, and says what it left behind. In detail: op log lines that HEAD lacks, every file those
     lines name, and the
     op log itself. A task's close, a baton, an abandon and the banner take the lines of their own
     call, the session's that wait, and any line on the same files, so one task's close never
     carries another's half-done records; the session's close and pause, and a `commit` with no
     paths, take all the session's lines. A commit also takes each new record
     its records cite, and what those cite, so that a clean checkout passes G-D3; one of a criteria file takes the new source its rows cite,
     and the records naming a criterion that is newly `manual` (G-T8). It never carries the deletion of a
     record, or of a file an op line names, that the caller did not name and no operation made: that file's lines
     wait, with what cannot go in without it, the rest is committed, and the reply, then `orient`, name the file and
     how to bring it back; when what was asked for needs it, nothing is committed. `orient` also names a commit that put
     older versions of files back while the tree still holds the newer, as a plain commit of a stale index does. A close and a pause complete all
     the same, and their own record goes in. Lint reads the op log and the records together
     (G-W7), so a record committed without the line that wrote it fails on a clean checkout of
     that commit, and a line committed without its record claims a write the commit does not
     hold; the engine makes neither. Another session's lines stay in the tree, and the reply
     names them (`left uncommitted: <n> op lines of <key>`), except a line naming a file the
     commit carries (that file holds its write) and a line that does not parse; the message
     names whose those were. `context-engine commit --sweep` takes every line, for a session
     known to be dead. Within a session, a subagent working one task writes its lines with a
     `lane`, its task id (`CE_AGENT`, `--agent` or the MCP `agent`); a commit takes only its own
     lane's lines, a line with no lane being the coordinator's, and the session's close, pause and
     pause record take every lane.
   - **The policy is `[engine] commit`:** `"milestones"` (the default), `"every-write"` (each
     write operation commits), or `"off"` (the session commits by path, through `context-engine
     commit` or by hand, no later than its close or pause). A pause record is committed at once
     whatever the policy, and a pause that cannot be committed refuses, keeping its record: a
     pause left uncommitted in a shared tree can be lost to another session's close.
   - **The session's own commits** go through `context-engine commit <paths> -m <message>`: the
     paths by path, with the op lines naming those paths and the session's own that wait (with no paths, all the session's own) and the records they name, under
     the same lock, whatever the policy, and with the `Session:` and `Co-Authored-By:` trailers
     (the second, as on every engine commit, names the actor's model unless the session names
     another or none; an actor that is a person gets none). A plain `git commit -o`
     of a record whose op line is still uncommitted fails G-W7 on a clean checkout. `commit`
     runs no gate: the session runs it first when the commit carries code or tests, and lint (with
     the readers) for one of only records and prose (§8.0, §6.3 item 7).
     It runs lint and refuses when a failure sits on a path it would carry, and where `[gate]
     require` names a scope, it refuses a path in that scope that no green gate run covers (§8.5
     G-V1).
   - **By path, under the lock:** what another session staged or left untracked stays exactly as
     it was; nothing is unstaged, reset or stashed. The lock is held from an operation's first
     write to its commit, so no other write lands between them. Hooks run; a hook's refusal is
     reported, never bypassed.
   - **One operation, one commit:** an operation that writes several files (an answer writes a
     decision and closes its question) commits them together, ending in the `Session: <key>` trailer. **No gate runs
     before the engine's own commits of its writes,** a gate that is never owed there (§11.1): the
     operation has already refused any write its schema forbids, and the gate still runs before
     the session's own commits and before every push.
   - **A subject says what changed,** in at most 72 characters: `Record <id>: <title>`, `Record
     <id>, answering <question>: <title>`, `Amend <id>: <title>`, `Record <first>..<last> (<n>):
     <first title>`, `Close <key>: <the digest's first line>`; a task close and a pause record keep
     their own titles. None opens with a bare `<id>:`, which marks a task's own commit (§6.10). An
     `Ops:` line in the body names each op when the subject does not, and always a session's close
     or pause.
   - **It never undoes the write.** Where it cannot commit (a merge, rebase or similar in
     progress, a detached HEAD, a git hook's environment, an untracked `context.toml`, a record
     mid-edit, a refusing hook; `manual-mode.md` § What every write does lists them), the write
     stands and the reply says `not committed: <why>`, naming the by-hand commit. A milestone
     that refuses after a write still commits that write, and a refused close never claims the
     item closed.
   - **Branches merge the op log line by line:** a repo keeps the op log on git's union merge
     driver (`<op log> merge=union` in `.gitattributes`, which `init` writes), or two branches
     that both wrote op lines conflict at every merge.

   How the engine builds a commit that leaves some lines out, and what an operation that fails
   part-way leaves behind: `docs/engine.md` in the engine repo.
5. **Gates and engine writes use locks** (G-V3) keyed on the working tree (the checkout root); the tree hash keys results (the run ledger), not locks. Each
   concurrent session runs its own MCP server process (§8.0.2), so the engine's lock is a file
   lock.

Most sessions run however Claude Code runs by default: in the shared checkout, with a worktree
only when opted into. So:
- **these rules are mandatory in the shared checkout;**
- **a worktree is recommended for building:** it removes most collisions at the source, at the
  cost of merging back;
- **a worktree session still writes its working state through the same rules on merge**:
  ledger entry, pause records committed, banner written only if unchanged.

### 5.6 The owner digest: how "inform and proceed" reaches the owner

Inform-and-proceed (§3.3) only works if the owner actually sees what was decided on their
behalf. Each session's chat close-out includes a digest of **at most 7 lines**:

- agent decisions of consequence, by id and one line each;
- criteria created, rewritten or retired, as counts plus anything surprising;
- owner questions raised (§5.3), and every question closed by `ask.decide`, with its decision;
- anything the owner might want to push back on, flagged explicitly, including every PROVISIONAL
  call an agent made where the owner would otherwise have decided (§5.3);
- the count of agent calls a reviewer accepted silently (§6.5);
- the owner's words of every amendment recorded with `--speaker`, quoted.

**The digest is also written into the session's ledger entry** as its `summary:` block, so it
is tracked. Anyone using plain git sees what each agent session did and decided, without access
to the chat.

**Cross-repo question index, for agents, not for the human** (built; **off until a repo
sets `[working] question_index`**, since it writes outside the repo, which is the owner's call):
- `question_index` is an absolute path or one starting `~` (a path inside the repo is refused: it
  would be committed), e.g. `~/.claude/owner-questions.md`; empty, the default, writes and reads
  nothing outside the repo;
- at session start and again at close (so a question raised this session stops reading overdue to
  the others), each repo writes a **shard**, a JSON snapshot of its own open questions with
  `last_asked` and whether each is overdue, to the `.d` directory beside the index, and re-renders
  the index, a generated, disposable markdown file, from every shard whose repo still exists. A
  repo never reads another's board or config, only its snapshot, and one file per repo means two
  sessions never overwrite each other. The write is best effort: it takes no lock, logs nothing,
  commits nothing, and a failure only adds a warning to the op's reply;
- orient adds **one line** to the start-of-session reminder, only when another repo has an overdue
  question: "also N overdue questions in other repos: …", repo names and ids and no question
  text, which the session says to the owner (procedures § Session start step 3). The days rule
  is applied again at read time, since a shard ages between its repo's sessions;
- the source of truth stays each repo's own board.

**Deferred: an answer-in-place question file** for the owner: the engine generates a file of
open questions on request, a human answers in place, and the answers are read back and filed
against the questions. Until such a file is needed, the channel stays Claude remote
control.

---

## 6. Procedures

Procedures are written for agents, and their effects are checked by guards, so a skipped
procedure shows up red. This section says what each procedure must achieve, with its guards and
reasons. **The order of each procedure's steps lives in one place,
`docs/runbooks/procedures.md`:** each step with its engine command, its by-hand step (a section
of `docs/runbooks/manual-mode.md`, P16) and why it is done. A contract points there rather than restating an order.

**Item numbers are stable (P3)** and are labels, not an order: records cite them ("§6.3 item
6a"), and the runbook tags each step with its number here. A new item takes a new number (or a
letter suffix); none is renumbered.

### 6.1 Session start

**Full orientation:**
1. The contract loads automatically: global, repo (`AGENTS.md` for workflow, `CLAUDE.md` for
   product, mandates and gate, which imports the framework's own contract, §6.9), and subtree.
   In an adopted repo a `SessionStart` hook prints `orient` (the read in item 3) into the context at
   startup, resume, `/clear` and compaction. A failing hook is silent, so the contract keeps
   the by-hand `orient` as the fallback.
2. **Open batons and pause records: execute or resume them first.**
3. The board query, which prints the banner. **Raise NEXT-tier and overdue owner questions
   in chat now,** one line each (§5.3). **Show the owner the other open sessions too,** one line each, or say there are none:
   only the owner knows whether one is live in another window or died, and what to stop.
   Orient gives each one's last activity (its newest op log line or `Session:`-trailered commit)
   beside when it opened, so a dead session does not look as live as a working one. The session stops or closes none
   of them on its own judgement. The one exception is housekeeping: it marks a session abandoned, without asking, once
   3 or more others have closed or paused since its last activity (§7.1).
4. `show` the top item, or the one the owner assigned.
5. Read that item's `## Read first` list.
6. Read the rest of the orientation note (`HANDOFF.md`) **only if needed**.

**With the engine, items 2–5 are one call.** `session.start` mints the key (§5.5), then
`orient()` returns, in one size-capped response: the banner; this session's open batons and
pause records, then other sessions'; owner words no commit holds yet; the other sessions still open; the last close's rows,
digest and still-owed lines (for a session that follows or continues one, that one's, with the
conversation's thread); the NEXT tier's work; owner questions to raise, with every other open
question named on one line; what to say of the local branches (§6.8); HEAD against its upstream and
the last push; and the top item's brief, Traps and Read first. What it generates, the banner
does not repeat (§5.1). At the cap, what the session must act on is served first and the banner
last but one: only the last close's part comes after it, and gives way whole when the banner
would be cut, since the ledger holds that part whole and the banner's durable lines are held
nowhere else. Step 1 is unchanged, and
item 6 is still on demand (the order: `procedures.md` § Session start). A **SessionStart
hook** injects `orient()`'s output, so orientation costs no tool call: a hook's output reaches
the model's context. The hook holds no session key and writes nothing, so it only shows what
housekeeping is owed (orient's keyless `Housekeeping owed` part: stale stubs and `asked` receipts
that stamped nothing); the session then runs start-of-session housekeeping itself, `hk run start`
(§6.11).

**Resume** (an open pause record of your own, or the owner says "continue"): re-check the tree
against the record, then continue.

**The background check pass: deferred, likely never built.** The idea: at session start, a few cheap
agents that only read and report look for a story with no criterion, a criterion the code has
outgrown, owner words nobody recorded, and overdue questions. Most of that is covered: G-T1 and the
census (§6.2 item 6), recording owner words at once (§6.2 item 1), and `orient` with G-W8 for the
questions. What nothing looks for is a criterion that went stale unnoticed (DR3). **Un-defer:** a
stale criterion causes a real mistake. A pass built then only reports (P11), and takes a lock per
working tree (G-V3).

Hygiene (caps, stale banner, expired batons) is **detected by the gate**. The mechanical
**repairs** (stamps, ratchets, expiring batons) are housekeeping's job
(§6.11), not the session's.

### 6.2 Intake: the owner gives intent

1. **Record it verbatim, now.** Behaviour-shaped intent goes into a story (a new story, an
   amendment, or a PRD section); where the owner's words are kept apart (§3.2), the words become a words
   record first and a story citing it second, and a plain work request becomes a words record and a task whose
   `source:` names it. Choice-shaped intent goes into a decision with
   `actor: owner`, or a charter edit. A ruling the owner delegates is recorded apart from
   the owner's words, with `ruled_by` (§6.5). Tell the owner, in one line, which it became.
   Multi-line text (owner words, a body, a commit message) goes through a file, never a shell
   here-string: the wrong shell's form does not fail, it mangles the text. Engine
   operations: `record new story` / `record amend`, or `record new decision` (or `ask answer`
   for an answer to an `ASK-n`), with `actor: owner`.
   **By id, screened first.** Claude Code keeps every message in a transcript on the owner's machine, so `msg.list`
   lists those not recorded yet from there, and no copy of them is made. `msg.screen` marks what is private in one and
   tags its quotes; `record.new`, `record.amend`, `ask.answer` and `task.new` then take it by `msg`, whole or one
   quote (a words record takes the whole message only, §3.2: a quote there is refused), so no agent retypes it.
   Verbatim then means every character but what is visibly left out: `[left out: name]` stands
   where a name did. The session screens a message itself, and only when it is about to record it: most are never recorded.
   For a long message, or several at once, the plugin's `context-engine:quoter`, a least-tier agent with those two tools
   only, can screen first; the session then reads each and adds what it missed. The engine refuses a
   message nobody screened, one with pasted or editor text, and one that still holds what looks like a key, a password
   or a mail address. Offered as the owner's is only a line the transcript marks as sent by a person; not text
   typed after a slash command or in a question dialog. Where there is no transcript to read, a file carries the words, as above.
   Owner words that are an *amendment* are recorded
   `record amend --speaker owner` (or `human:<id>`): the header keeps the recording agent, the engine writes
   the lead `owner's words (by owner): `, a decision's acceptance covers it, lint fails the lead without its
   op line or with its words changed, and the close digest quotes it. An agent's call is never an amendment to an owner's own decision:
   `record amend` refuses it there (unless `--speaker` or an owner actor), and the call is its own decision
   with `refs` naming the owner's, which `record amend <id> --see <that decision>` points to with an engine-written entry, no free text.
2. Link it to the charter goal(s). If none fits, ask: it may be a new goal.
3. Draft the criteria. They are **live by default** (§3.3). Show the owner **a digest of three
   to seven lines**, never files. If the story is `sign-off: required`, the criteria stay
   `planned` until the owner signs them off. Engine operations: `criterion new` appends one row
   to a named table of the criteria doc, and `criterion set` rewrites cells of one row (a
   census's rewrite or retirement, or `tested` once a claiming test was seen red); every other
   byte of the doc stays as it was, and each refuses what G-T2 or G-T6 would then fail.
4. Owner-only uncertainties become `ASK-n` rows (§5.3); never guess at them. Triage each first
   (§5.3): one that is derivable, or cheap to undo and leaving the direction unchanged (P8), is
   not owner-only: the agent decides it, PROVISIONAL, and flags it in the digest.
5. If the new intent contradicts an existing decision or criterion, say so at once, and record
   the outcome as a decision that supersedes or amends the old one. A story the owner withdraws,
   or one a new story replaces, is retired with the owner's words (`record retire`, §3.2). A
   story an agent reconstructed that the owner confirms is confirmed with their words (`record
   confirm`, §3.2).
6. **On a design change, run a criteria census:** every existing criterion in scope is
   classified KEEP / rewrite / retire, with the work assigned to tasks or slices. The census
   is an evidence doc.
7. **Name the tasks asked for.** A request for work names the board items it is for, filing a
   task first for any that has none; `session.tasks(ids)` adds them to the session's stub as
   its `tasks:` line. That line is what "every task it was asked for" means at the close
   (§6.3): without it, the close is judged from the session's memory of the request.

### 6.3 Clean close (a natural stopping point)

**A session closes eagerly: as soon as every task it was asked for is done, in that same turn,
before its final reply.** It never asks whether to close and never sits open waiting for
instructions; what is left for the owner goes in the close's digest. A push asked for is such a thing: the close comes first and the push carries it (§6.8; a release's tag is the one exception). It stays open only when the
owner says so; an awkward stopping point is a pause (§6.4), not an open stub. More work asked for
after a close starts a new session. **A closed session is never reopened:** a session that fixes
or finishes what a closed one left starts with `session.start(follows=<its key>)`, so its stub
carries `follows: <key>` (and its close or pause after it), and `orient` shows that session's rows,
digest and still-owed lines; a key that is not a `kind: close` entry is refused (an open session
is worked in, a paused one resumed, an abandoned one's baton done). The owner's reply after a
close, in the same conversation, starts the next session with `session.start(continues=<its
key>)` instead: the same link and the same refusals, read as one thread (§5.5 rule 1). The rule is in the contract, which every session loads, not
only in the procedures runbook, which a session reads on demand.

**Close eagerly, with no long-lived-session exception; the close is made cheap instead.** A close that costs seconds is one a session makes after every reply, so a
design conversation is a thread of short sessions, not one session left open: an open stub that
looks live is what a dead session leaves (G-W11), and a cheap close keeps that from happening.
So the close is one call (`session.close` runs item 6a's housekeeping and writes item 2's
entry, and item 3's banner only when a durable line changed), and what a close used to copy
into the banner by hand, `orient` generates (§5.1). **"Every task it was asked
for" is the stub's `tasks:` line** (§6.2 item 7): `session.tasks()` with no ids, and `orient`,
say which of them are still open, and when none is, the session closes. `session.close`
refuses rows that do not name each one, done or not, and keeps the line in the entry (G-W6 checks
the newest close at rest). Not checked: that the line names everything the owner asked for.

Write the records first, then run the gate, then commit what the engine has not (it commits at
milestones, and a task's close or the session's is one, §5.5 rule 4; owner words still waiting go with them). What a clean close does,
numbered for citation (the order is below):

0. **Every owner word given this session is recorded** (story, decision, or question answer).
   `session.close` refuses, listing them, while a message the owner sent in this conversation since its last close is
   neither taken whole (§6.2) nor named in `settled` as holding nothing more to record. A transcript it cannot read never
   blocks a close: the reply says the messages were not checked, and why. Not covered: a message after the last
   close of a conversation that no later session continues.
1. **Run the doc guards first, to see which failures earlier sessions left,** before adding any
   of this session's own.
2. Write the ledger entry. The agent gives the summary and what is still owed; what the engine can
   know, it writes:
   - the session key minted at start (§5.5); `session.close` writes over its `kind: open` stub;
   - a `rows:` line naming the items touched, and every one the stub's `tasks:` line names
     (§6.2 item 7), with how it ended; the engine writes it from the session's op lines when none
     is given, and says `(closed)` only of an item this session closed or was asked for;
   - receipts:
     - `guards:` the guard results, the gate's own pass count among them (or that it was not run,
       and why): the gate's test baseline is read from this receipt, so unless `[working]
       gate_receipt` is `''` (its default is a pass count, or `not run` opening the receipt or said
       of the gate, so "lint not run" is no gate result), `session.close` refuses a `guards:`
       receipt that does not match it and lint fails the newest close (G-W6). Where `[gate] require`
       is set the receipt opens with its **tier**: `whole`, `targeted` (a `--tests` run), `red`,
       `partial` or `not run`; `session.close` refuses a tier the run ledger does not bear out on
       the scope's id, and `not run` after a commit of the session in the scope, and wants a `red`
       or `partial` close's Still owed line and open `whole gate` baton first. Left out there, the
       engine writes it: the tier the run ledger bears out and the covering run's own result line,
       or `not run`; it refuses where only the closer can say (a red gate, code no run covers, a run
       whose log is gone). The engine appends the last whole-green id, for blame, and past
       `[working] whole_gate_every` code closes with no `whole` one it writes a `whole gate owed`
       Still owed line and orient says so: a nag, never a refusal or a baton; only where `[gate.ci]`
       is declared the count also stops at the close a green CI verdict (a `ci:` receipt, checked
       against CI at close) covers; without it a green CI run is a partial check and resets nothing;
     - `asked:` naming every open question at NOW or NEXT and every overdue one (the engine
       refuses the close otherwise);
     - `spoken:` the records amended this session with the owner's words (`record amend --speaker`), which the
       summary must quote;
     - `accepted:` the agent calls a reviewer accepted this session without an owner record covering them; the
       summary must name each, or count the rest as `<N> accepted silently` (§6.5);
     - `housekeeping:` what item 6a's `hk run close` did, which `session.close` runs itself
       first (its count of writes and op log lines); left out when it wrote nothing;
     - `pushed:` a push orient flagged as made while no session was open (§6.1): the pushed
       commit's hash, then what was pushed and whether the gate ran first; orient stops flagging it
       (a pushed close commit is read from its `Session:` trailer and needs none);
     - `ci:` the CI verdict on a pushed commit orient lists as owed (§6.1): its hash, then `green` or
       `red` and the run; orient stops listing it. Left out where `[gate.ci]` is declared, the engine
       asks CI once, for a few seconds at most, and records a finished run; a red one is also written
       as still owed, and without an answer the verdict stays owed and the close goes on;
   - `Still owed:`;
   - `used:` the session's tokens, calls and agents in one line, from the counts the close puts on its
     op line (§7.1), or `not measured` and why.
3. **Replace the banner only when a durable line changed** (§5.1), in the way that is safe when
   several sessions write at once (§5.5): `session.close` takes it with the hash it replaces
   and writes it after the entry. Otherwise the banner is kept, and the close's op
   line says whose it is (§7.1). The first close in a repo writes the first banner, and the first
   close under this rule rewrites one no close has written (§5.1).
4. Board operations: close (once the task's work is committed: the close's commit carries its
   `Closes:` and `Sabotage:` lines, §5.5 rule 4; each close states the residual risk its work
   left, or `none`, §7.4, an item carrying a `## Kill bar` closes with its verdict, §5.2; a row
   labelled `hazard` closes with its resolution, §7.4), a
   light reorder (the standup; the full
   re-rank is §6.14), mint (with the session key; a task names its `goals`, §5.2). Before a
   close, freeze each ACTIVE-PLAN doc whose items all close with it (`doc.freeze`, §6.7);
   `task.close` refuses until then.
   Hand-rewrite the summary / Traps / Read first of every NOW and NEXT item you touched.
   - **4a. Review the task's agent calls** before its close (§6.5, reviewing an agent's calls): one batch to the
     arbiter, in one call; the calls it clears are accepted, and what goes to the owner goes as a question.
5. Promotion (§6.7):
   - **5a. Rules and lessons:** promote durable rules into the contract; file method lessons
     into runbooks; change this document in place (§6.12); place each trap where its lifetime
     matches (§7.4).
   - **5b. The rest of §6.7's table:** an evidence doc for scratch worth keeping, a decision for
     a conclusion reached, `doc.archive` for a doc over its cap.
6. Anything skipped becomes a baton.
   - **6a. Pre-close housekeeping** (§6.11): carry out what this session recorded but did not
     finish (expired batons and pause records turned into tasks; closes named by `Closes:` trailers, `hk.close`; empty
     `.gitkeep` files removed).
     Its operation list goes into the digest. `session.close` runs it first (`hk run close`),
     so a close made in one call does it; its cap (G-W10) refuses the close before any write.
7. **Prove this close with lint and the gate's status,** then commit by path whatever the engine
   did not (`context-engine commit <paths> -m ...`, which takes any write still uncommitted, with
   its op line, §5.5 rule 4). Since the gate run in item 2's receipt, the close has written only
   records, which lie outside the code scope, so that run still covers the code, for either tier
   (§8.5 G-V1; the whole gate, CI's where it runs, stays for the push): a
   second test run is needed only when `gate status` says the scope's id moved, and a repo
   without `[gate] require` runs lint alone: a commit of only records and prose never needs the
   test command (§8.0). The scope's readers read those records, so where
   the scope names readers the close requires `<scope>+readers` and re-runs just the readers
   (`gate run --readers`) when the close's writes left them uncovered. Where the gate is split
   into parts, the close re-runs just the stale parts (`gate run --stale`), the ones keyed on a
   scope its writes moved, and requires `<scope>+parts`. Push a branch freely and the main
   branch only with permission, then watch CI (§6.8).
8. **Owner digest in chat** (§5.6, at most 7 lines). A pause gives the same digest, shorter.

**The order is not the numbering.** Items 2–4 and 6 are engine operations (`session.close`,
which refuses a malformed receipt and also does items 6a and 3; `banner.set`; the board
operations; `baton.add`). The ledger entry (2) comes after the gate because the close receipt
carries the gate result, and after the board operations (4) because `rows:` names what they
touched. `session.close` checks everything it would refuse (the receipts, the named tasks, the
banner's hash and lint) before its first write, so a refused close writes nothing. The steps in order, each with its
command and by-hand step: `procedures.md` § Clean close. A close also warns, never refuses, when
commits of HEAD are on no remote (local git only, no fetch; quiet where the repo has no remote).

### 6.4 Pause (an awkward stopping point; the work continues next session)

Procedures may be shortened. **What is mandatory** (P9) is cheap, and protects everything that
cannot be recovered:

0. **Owner words given this session are recorded.** The most easily lost thing of all: they
   exist only in one session's transcript.
1. **Evidence has been moved out of `.scratch/`** into a tracked doc. It may be rough, dated and ACTIVE-PLAN.
2. **A ledger entry, `kind: pause`.** Three lines are enough: key, rows, `deferred:`. The
   ledger has one entry per session without exception, because staleness tracking depends on
   it.
3. **A pause record** (§5.4): in flight, resume step, uncommitted paths and branch, and the
   deferred steps. **Committed by path.**
4. **Nothing this session started is still running:** it launches nothing new, stops polling, stops
   only its own agents, workflows and programs, confirms each has stopped, and names in the pause
   record any that would not, and any detached job left on for the resume step. Done before item 1.

**Deferred, not dropped:** the gate, the commit of the work itself, re-ranking, banner
replacement, runbook filing.

**With the engine:** items 2 and 3 are `session.pause(rows, deferred)` plus `pause.open(...)`,
which captures the branch and uncommitted paths itself; `session.pause` refuses a session with no
open pause record of its own, so the two never come apart. Both are milestones, so each commits
its writes by path, with any earlier writes still uncommitted (§5.5 rule 4); the pause commits
whatever the commit policy. The pause entry keeps the stub's `tasks:` line (§6.2 item 7), and
the resuming session names those tasks again with `session.tasks(ids)`, so its own close is
checked against them. The steps in order: `procedures.md` § Pause; picking the work up again: § Resume.

**Enforcement:**
- **G-W2:** at most N consecutive `kind: pause` ledger entries without a `kind: close`; N = 2.
- **G-W3** is separate: no baton or pause record older than two sessions.

### 6.5 Decision recording

**Actor vocabulary:** `owner` · `agent (<model>)` · `owner + agent` · `owner asked`
(the owner requested it and the agent chose how) · `owner reported + agent` (the owner
reported a problem and the agent decided the fix).
- **`unrecorded`**, only on an imported entry whose log names no one: explicit and visible in
  the index, never a guessed actor.
- **With more than one human,** `owner` becomes `human:<id>`, e.g. `human:alice asked`. The
  charter names one owner per repo and lists the other humans and their **roles**: who may
  decide what (goals, priorities, a feature area). Other humans' stories are recorded under
  their own id; conflicts go to the owner. The "who decides" test (P8) routes a question to the
  right human. A single-owner repo may keep the bare word `owner`.
- The model matters: "survives model changes" is otherwise untestable. A committed actor names it
  by its normalized display name, `<harness>/<model>` (`claude-code/opus-5.5`): the engine derives
  it at write time from the model id in `CE_ACTOR`, never from a table: lowercased, from `claude-`
  on, split on `-`, `_` and `.`, a leading `claude`, a date (8 digits), `v1:0` and `latest` dropped,
  runs of 1-2 digits joined by `.`, the rest by `-`. The exact id stays in the clone's uncommitted
  state (`.context/actors.jsonl`); history keeps the ids it was written with, and a trial groups by
  the committed form, which maps old and new alike. A repo's `CLAUDE.md` may narrow the committed
  form further (to a role, say).
- **A ruling made on the owner's delegation** (the owner said "you decide", and an agent or
  another human made the call) is not the owner's decision. It is `actor: owner asked`, and
  `ruled_by:` names who ruled (never `owner`). Its text holds the owner's delegating words,
  verbatim, then a `## Ruling` section with the ruling, so the ruling never sits inside an owner
  quote. Both parts are stamped: the owner's words because they are the owner's, the ruling because
  it is provenance. A decision without `ruled_by` has no `## Ruling` section. `ask.answer` writes
  this shape when given a ruling and who made it; `record.new` refuses a decision that breaks it,
  and so does lint (G-I3, §8.1). A delegated ruling stamped `actor: owner`, or quoted as the
  owner's words, would become frozen owner intent that no amendment can take back. An accepted
  recommendation (§5.3) is the agent's text too, so it is kept under its own heading, outside the
  owner's quote.
- **A triage decision** (§5.3) is the agent's own call: `actor: agent (<model>)`,
  `decision_status: PROVISIONAL`, and never `owner asked`, since a standing instruction to
  triage is not a delegation of this ruling, so it has no `ruled_by`. Its text holds the call and
  its why, then a line `Derived from: <ids>` naming the records it follows from (which `refs`
  lists too, with the question's `ASK-n` where one is open). A derivable one ends in a
  `## Second opinion` section, led by `<model>, <date>, verbatim:` and quoting the arbiter
  whole. All of it is written when the decision is created, above `## Amendments`, so `body_sha`
  covers it: the quote is provenance, and a copy in scratch is no record (P10).

**Decisions are records: one OKF file per decision**, `docs/decisions/<prefix>-n-<slug>.md`
(`DEC-n` here), written only through the engine. "Why is X like this?" is answered by one small
file, not by grepping a large log, and append-only is enforced by a refusal, not by someone
reading diffs.

```yaml
---
type: Decision
id: D-262
title: Batons are one record each, not blocks in HANDOFF
description: one line; this is what the decision listing shows
actor: owner asked                # the vocabulary above
decided: 2026-10-08
session: 2026-10-08a
decision_status: BUILT            # BUILT | ACCEPTED | PROVISIONAL | DEFERRED | SUPERSEDED | REJECTED
status: deprecated                # OKF; derived by the engine, present only when SUPERSEDED
supersedes: [D-157]
superseded_by: D-160-x.md         # one path: the replacement's file name, same directory; maintained by the engine
relaxes: []                       # narrowed_by likewise
creates: [S-4]                    # amends: / retires: likewise
tasks: [T-96]
tags: [working-state]
answers: ASK-12                   # set by `ask answer` when the decision answers a question
ruled_by: agent (<model>)         # only on a ruling made on the owner's delegation (above)
reopen_if:                        # REJECTED only: what would justify reopening it
generated: { by: claude-code/<model-id>, at: 2026-10-08T14:02:00Z }  # OKF; kept if written by hand, never written by the engine (§9.3)
verified: ...                     # optional: the owner explicitly endorsed it; shape not settled (§9.3)
sources: [{ id: ev1, resource: /docs/evidence/<file>.md }]
body_sha: <hash>                  # covers everything above "## Amendments"
---
<the decision text, written once>

## Amendments
- **2026-10-09a (claude-code/opus-5.5):** ...
```

**Operations:** `record.new` (CLI `record new decision`), `record.amend` (appends an entry under
`## Amendments`, keyed by session and actor; the only allowed body change), `record.stamp`
(freezes `body_sha` once; nothing ever replaces it), `record.correct` and `record.waive` (below) work on
every append-only kind. `record.new` of any append-only kind, and `ask.answer`, refuse a text holding a
`## Amendments` line, whatever `[guards] off` names: the text below it would fall outside
`body_sha` and read as a later amendment, and at rest no guard can tell it from a real one. Then:
- `decision.supersede(old, new)` sets both directions under one lock and derives OKF `status`; it refuses to
  replace an owner's own decision with an agent's: the replacement is the owner's own newer words, or a ruling on
  their delegation (`ruled_by`, with their delegating words). This is the operation's refusal; lint does not check
  links written by hand or imported. A DEFERRED replacement is refused for a decision that stands.
  Its reply, and `record amend`'s on a decision, names the open board items that cite it, and
  `task show` on such an item names a cited decision superseded since; neither refuses;
- `decision.set(id, fields, unset)` changes a decision's own keys (`decision_status`,
  `reopen_if`, `tags`, `title`, `description`) and refuses the rest: a link, the derived
  `status`, provenance (`actor`, `decided`, `ruled_by`, ...) and `verified` (an endorsement is
  owner words), so it never writes half a link or re-attributes a decision; it never marks the owner's own
  decision PROVISIONAL; it marks the owner's own decision REJECTED or DEFERRED only after their
  words are recorded on it in the same session (`record.amend` with a speaker), or to correct an
  import in its own session; it never sets
  SUPERSEDED (`decision.supersede`) or ACCEPTED (`decision.accept`);
- `decision.accept(ids, owners, covered_by, gap)` marks PROVISIONAL decisions reviewed, ACCEPTED, all in
  one write logged as ONE op line (`ids` and `paths` list every record): ids, aliases and ranges
  (`D-86..90`) in one call, and with `owners` every owner's own decision still PROVISIONAL (recorded
  before owner decisions were born ACCEPTED), except one whose `## Amendments` hold hand-written text (not
  `corrected:`, `waived:`, an imported heading note, an `owner's words (by owner):` entry of
  `record amend --speaker` or a `see <id> (a call recorded as its own decision)` pointer of `record amend --see`, each
  exempt only with the op line that wrote it, as G-D10 matches them), which it lists for review by id: an amendment's
  actor is whoever recorded it, so without that lead the engine cannot tell an agent's call from owner words recorded there,
  and an owner decision's ACCEPTED covers its own words, not agent text under `## Amendments`
  (`decision.show` marks such a decision). It writes `accepted_by:`, the caller's actor, on each, so
  an acceptance names who made it and a reviewer's never reads as the owner's agreement, and
  `covered_by:`, the owner record it rests on, or `gap`. A caller that is not the owner (its actor is
  not `human:<id>`) accepting an agent's call gives `covered_by` (a live story, a charter goal, or an
  owner's decision that stands, as `ask.decide` reads its sources; where the owner's words are kept apart, a story
  counts only through the owner words it cites, and the covering sentence is quoted from those words, never from the statement) or `gap` (no record covers the call,
  and it is cheap to undo), never both, and is refused while that call's `refs` name an open question.
  It refuses an id that names no decision and a decision that is not PROVISIONAL, naming its status;
- `decision.link(id, target, rel)` links a task, story, criterion, decision or `file::symbol`,
  checked to exist when linked (`relaxes` writes its backlink too); `decision.relink(id, old,
  new)` moves one `code:` link of a current decision when the code moves, checked the same way;
  a superseded decision's links are history. `tasks` takes a board item only, at `link` and at
  `record.new`; `record.new` checks its other id links as `link` does, and `decision.unlink(id,
  target)` removes one entry of `tasks`, never the last, or the last closed, task of an agent's BUILT call, or
  a REJECTED decision's `code:` link whose code is gone, never one whose code still stands;
- `decision.find(text, tag, status, links_to)` gives one-line rows, `decision.show(id, section)`
  one decision, `decision.import(path)` migrates a log (below), and **`why(target)`** gives, for a
  task, criterion, decision or `file::symbol`, the decisions that link it, each with the field
  that does; where the owner's words are kept apart, also the stories whose `words` hold it and the tasks whose
  `source:` names it.

Writing a decision costs only its own text; no session opens the log to append to it. What each
operation refuses, case by case: `manual-mode.md`, one section per operation.

**Corrections are bracketed insertions.** A strict body hash forbids fixing a typo in place.
`correct(id, after, text)` inserts `[text]` right after the one place `after` occurs and logs
a `corrected:` line under Amendments that says where it inserted what. It can only insert:
removing every bracket it added gives back the original body exactly, so the words as typed
always survive. `body_sha` is not re-stamped: it keeps pinning the words as typed, and G-D10
hashes the body with the logged insertions undone, so a record whose `corrected:` lines do not
match fails, and so does a bracket whose `corrected:` line was deleted.
The aim is what was meant, not an exact copy of every slip in what was typed; verbatim quotes keep the
flavour and let a later reader check whether they were misread. A change of meaning is an
`amend`, never a correction. Applies to every append-only kind.

**Waivers sign off a lint failure in frozen text.** `waive(id, guard, text, reason)` appends a
`waived:` amendment naming the guard, the exact text, how often the body above it holds that
text, and why, and logs `guard` and `text` on its op line. Lint skips that text for that guard in
that record, on the lines up to the entry only. It never waives a whole guard, and it never
covers text added after it, so a later amendment repeating the text is red. G-D3 is the only
guard it takes. An entry the op did not write, or one edited by hand, fails G-D10 and waives
nothing. Grandfathering by `body_sha` or date, and a repo-wide id allowlist, were rejected
(owner ruling, 2026-11-17). A waiver is a record write: the agent's call (P8), named in the close digest.

**Organisation:** records are stored by id; topic is a tag, and the decision listing groups by
tag. Topic narratives ("why is it like this at all") stay as prose docs that link decisions.
Small engineering calls may live as task comments, and are promoted to a decision when they
turn out to matter.

**Status:** BUILT · ACCEPTED · PROVISIONAL · DEFERRED · SUPERSEDED · REJECTED. Rejected approaches are
decisions with `reopen_if:`, so "what was rejected that touches X" is a query. PROVISIONAL means
one thing: an agent's call (its own actor, or a ruling on the owner's delegation, `ruled_by`)
awaiting review: the owner's, or the arbiter's under the list below. A decision in the owner's own words (`actor: owner` or
`human:<id>`, no `ruled_by`) is born **ACCEPTED**, by `record.new` and `ask.answer` alike: an
owner's word awaits nothing, and `record.new` refuses it PROVISIONAL. An agent's call becomes
ACCEPTED only through `decision.accept`, once reviewed; `record.new` refuses it ACCEPTED,
`decision.set` refuses ACCEPTED, and lint (G-W4) fails an agent's call that is ACCEPTED with no
logged `accept` line naming it. **BUILT** is for a decision a task carried out. An agent's call becomes BUILT only through
`decision.accept(built=True)`, once reviewed and its task closed and verified: from PROVISIONAL (reviewed
and built in one write) or ACCEPTED, keeping `accepted_by`, its reviewer; `decision.set` and `record.new`
refuse BUILT on an agent's call, and lint (G-W4) fails one that carries no `accepted_by`, except one
imported or decided before the cutover. `decision.unaccept` takes an acceptance back (ACCEPTED -> PROVISIONAL, `accepted_by` and `covered_by` removed, one `unaccept` op line; never the owner's own decision or a BUILT one), and lint (G-W4) fails a PROVISIONAL decision that still carries either key: do not return a decision to PROVISIONAL with `decision.set`, which leaves them. A repo whose
`context.toml` enum lacks ACCEPTED (from before it) records the owner's decisions PROVISIONAL, as
before, and G-D0 names the missing value; once it is added, `decision.accept(owners=True)`
applies the born-ACCEPTED rule to those recorded before, in one line, and lists, leaving them
PROVISIONAL, those whose amendments hold hand-written text, to be accepted by id once read.

**Reviewing an agent's calls.** The arbiter (§6.6) reviews most agent calls, and the owner is asked
only when it is unsure or context is missing. A call reaches the arbiter by the escalation ladder
(§6.6, *When in doubt, escalate*): the maker's doubt goes up one tier at a time, and the owner is the
last step, never the first. At each task's close (§6.3 item 4a), the task's calls still
PROVISIONAL go to the arbiter as one batch, in one call, never fanned out (§6.6); it gets each decision's text,
the records it cites and the task's diff. It sorts each call by this list. Conditions read record fields and diff
paths; an *owner record* is a live story (where the owner's words are kept apart, only through the owner words it cites), a charter goal, or an owner's decision that stands. First match from the
top wins.

- **Ask the owner** (blocks that item and its dependents; work continues elsewhere). The call stays PROVISIONAL
  and goes to the owner as a question (§5.3) with its context, options and the arbiter's recommendation; the
  decision's `refs` name the question, so `decision.accept` refuses it while the question is open.
  - A1. The decision links (`supersedes`, `relaxes`, `narrowed_by`, `amends`) to an owner record, or its text
    contradicts a sentence it quotes.
  - A2. The diff touches `docs/charter.md`, a story's status, or sets a task to NOW outside the rerank.
  - A3. Not cheap to undo per P8: push, tag, release, deleting untracked files, any path outside this repo
    (another repo, global `CLAUDE.md`, `~/.claude.json`).
  - A4. The diff touches the framework contract (`contract.md`), the repo's contract (`CLAUDE.md`) § Gate or
    § Rules, FRAMEWORK §1 principles or §6.5, `[gate]` in `context.toml`, or this list.
  - A5. After one review round-trip the arbiter and the maker still differ, or the arbiter's verdict is anything
    but ENDORSE.
  - A6. NEEDS CONTEXT (below).
  - A7. Adds a recurring per-session or per-commit cost: an orient part, a hook, a commit milestone, a gate step.
- **Accept and flag** (one digest line: id, title, why flagged).
  - F1. Adds a new guard id, operation, record kind or field, CLI flag, config key, or procedure step. A clause
    added to an existing guard is C3, not this.
  - F2. A user-visible name: id prefix, flag, config key, FRAMEWORK term.
  - F3. Any path under `src/context_engine/kit/` or a default an adopting repo inherits.
  - F4. `refs` names an owner record but no criterion: it interprets rather than implements.
  - F5. Drops, splits or defers part of a task whose body holds owner words.
  - F6. The arbiter accepted after a change the maker made on request.
  - F7. `refs` names a decision the arbiter accepted in the same session.
- **Accept** (`accepted_by` set, no digest line of its own). A call that one of the owner's own records already decides
  (`--covered-by`) is not reported or counted in the digest; the others accepted without a flag are counted there as
  `<N> accepted silently`. Any significant one is flagged in chat.
  - C1. Implementation detail in `src/` or `tests/` with a criterion in `refs`/`tasks`, gate green, no new
    surface.
  - C2. Refusal wording, remedy text, error placement, fixtures, internal symbol names.
  - C3. Which existing guard or section a clause belongs to; a sabotage row's script; a dated evidence doc's name.
  - C4. A decision that applies verbatim a criterion, procedure step or owner sentence it quotes.
  - C5. Agent self-supersession that fixes the agent's own earlier call.

**Covered:** a decision is covered when its `refs` (or `Derived from:`) names a record that is an owner record,
**and** the review quotes one sentence of it that decides the call: the test `ask.decide` imposes on its
`sources`. No quotable sentence means GAP, whatever the refs say: citing is not covering. A cheap-to-undo GAP
(P8) is accepted and flagged, with `gap`; the rest are NEEDS CONTEXT.

*NEEDS CONTEXT* asks the owner "what do you want here?", where the ask tier asks "approve this call?". It is
raised when no owner record covers a call that is not cheap to undo, or the covering story is thin; when two owner
records contradict each other on the point; when a story, goal or charter line rests on an assumption the work
showed false; or when a goal is too vague to settle the call. It is an open-ended question with no options and no
recommendation, since what is missing is the owner's story or goal, which an agent cannot supply: it says what is
missing, contradictory or shown false, quotes the records involved, and asks for the story, goal or charter text.
Its answer lands as a new or amended story, or a charter amendment, not as a decision acceptance.

**Thin areas:** under an unspecified story, one that says only that something should "just be a task", or one whose
fit with an existing tool is unknown, no decision is accepted by the arbiter at all: the first task there
opens with one batched question whose answer is an amendment, then decisions can be covered by it. Under a story
of one or two sentences, the first decision is NEEDS CONTEXT, later ones F4 against the amendment. A goal with few
stories is not thin by itself; a goal row's "Measured by" sentence counts as covering text.

**Over time:** every owner answer lands as a story amendment or an owner decision, so the covered set grows
without changing the list. A condition moves up a tier, by amendment, when the owner overturns an acceptance made
under it; there are no counted thresholds.

**Links:**
- `supersedes` / `superseded by`;
- `relaxes` / `narrowed by`;
- `creates / amends / retires: S-n, C-n`. These feed the census, **not** a freshness
  guard (P13);
- `tasks`, `code` (`file` or `file::symbol`) and `refs` (any other record, a decision this one
  relates to without narrowing or replacing it included), which `why()` reads.

**Amendments** are dated entries under `## Amendments`, keyed by session and actor, never edits
to the body.

**Negative results** ("built and rejected; do not re-derive these") are `decision_status:
REJECTED` records. Each says what was tried, the evidence, and in `reopen_if:` what would justify
reopening it. The decision listing shows them in their own group.

**A listing, never stored:** the decisions grouped by status (in the kind's enum order) and
then by each decision's first tag, one line per decision: id, link, description or title, actor
(with `ruled by` where set) and date, and `superseded by` where set. It is built **from
frontmatter**, never from prose, and printed on demand (`decision.index`, CLI `decision index`);
the published site carries it for a reader without the CLI (`site.build`, §8.0.2). Nothing
stores it: a stored copy goes stale after a hand edit and couples concurrent sessions through
its commits, and OKF v0.3 makes `index.md` optional (§8: a consumer may synthesize
one; §11.2: it must not reject a bundle without one). Until late in v0.5 the engine kept an OKF
`docs/decisions/index.md` regenerated on every decision write (`[working] decision_index`); a
repo whose config still sets that key loads as before, and orient names the key and the stored
file to remove.

**No splitting by period.** One file per decision has no single-file cap to hit. The growing thing is
the listing (DR11); one line per decision keeps it small, and superseded decisions can collapse
into a group.

**Existing single-file logs** (heading form `### D-n — title *(actor, date)*`, or `--` for the
dash) migrate with `decision.import` (§11.4): every entry keeps its number and its text verbatim,
stamped, and an id in another prefix takes the kind's, with its old id as an alias; a heading's
trailing note (`SUPERSEDED by D-n`, `relaxes D-n`, ...) becomes links in both directions plus an
amendment; and a "built and rejected" table becomes one REJECTED record per row, with `refs` to
the entries that hold the reasoning. It writes all or nothing, and **never loses text
silently**: text no record holds is named by line in its output, and a line it cannot read
refuses, naming every such line (`manual-mode.md` § context-engine decision import lists the
cases). Until a repo migrates, its log is read as it is.

### 6.6 Delegation and build rounds

**Reading and auditing:**
- verdicts plus `file::symbol` evidence, never dumps;
- each agent persists incrementally to its own file;
- check the file exists on return, and persist on receipt if it doesn't;
- `Explore` cannot persist;
- agents audit; the session decides.

**Ultracode** (the `Workflow` tool, multi-agent orchestration) needs no per-request opt-in when
it keeps the session's own context and tokens down: bulky reading, auditing or verification
pushed into agents, only verdicts kept.
- What decides how work is split is its shape, not permission: a real fan-out with a reconcile
  step;
- one check goes to one agent, not a fan-out, and coupled work is not split up to go "faster".

**The coordinator:** the top-level session coordinates and does not do the work itself. It takes
this role for every request, one task or several, and by default whenever the board is worked.
- each task, even a lone one, goes to its own subagent through ultracode, unless its edits are
  under the size floor (§6.6); that agent owns the task end to end, can persist (not `Explore`),
  and pushes the work down again, to its own subagents or a workflow;
- told to check something, the coordinator sends an agent; to verify, it sends another agent,
  never the one that did the work, and the work a commit, a push or a record write carries is
  verified that way first;
- every subagent persists its output to its own file as it goes, so a session that dies loses
  nothing;
- the top-level conversation stays clear: progress, blockers and delays, then the digest;
- tasks that touch the same files go to one agent or run in sequence (disjoint ownership,
  below);
- three things stay with the coordinator: it records owner words verbatim (§6.2), since only it
  holds the transcript; it makes the final call on a verifier's verdict, reading the report, not
  the files; and trivial bookkeeping (one engine op, `git status`) is done inline.

**The full re-rank** (§6.14) has the same shape: one ranking agent proposes and persists, a
second, different agent verifies, and the coordinator applies the moves that are its call and
raises the rest to the owner.

**Build rounds:**
1. map;
2. plan, with a critic;
3. BDD: criteria first, `planned`;
4. build in waves with **disjoint file ownership**, and **no fan-out on a dependency chain**;
5. integrate, with sabotage;
6. adversarial review through several lenses;
7. flip the statuses.

No `git stash`. Workflows are tracked files. How to run each step, and how to delegate,
persist and watch: `docs/runbooks/fan-out.md` (§7.5).

**Long jobs.** A job that may outlive its command is launched detached, as one script, with its
workers capped, and is stopped by process group and checked gone. The harness stops a background
command at its timeout, 2 hours at most, so a waiter is shorter than that and is started again.
Every tool whose output is committed is pinned, and the one that ran is recorded.

**Model choice:** each agent type names its own model and the repo's contract names each tier's; none
is a `context.toml` key (§8.0). One rule applies everywhere:
- **Do not use `fable` subagents unless the owner asks for them or they are really necessary.**
  Never fan out with fable: it wastes tokens.
- When it really is necessary, do whatever minimizes its cost: one agent, the narrowest prompt,
  a capped output, verdicts back rather than prose. Say why in the session summary.
- The triage's second opinion (§5.3) is the arbiter's (the roster below): one call per question,
  the narrowest prompt and a capped output; it runs on `fable` only where the owner asked for
  that role, a standing ask counting.
- The default for delegated work is the cheapest model that can do it, on three tiers: the
  least for a watcher and any wait or poll; the reading tier for most work: bulk reading, a
  census, a task owner, a code build whose design a planner pinned, and every agent that names
  no model; and the most for planning, verifying and review, a code build with no pinned design,
  and every fix after the second FAIL (the build ladder, below). The repo's contract names each
  tier's model, and each agent type names its own, so no agent inherits its caller's (the role
  types, below).

**The size floor and the build ladder.** A task is under the size floor when all of these hold
for its edits summed over the whole task (a task split into smaller edits is still summed), each
checkable from `git diff --numstat` and the paths:
- at most 2 files and 30 changed lines (added plus deleted, as `git diff --numstat` counts them,
  against the commit before the task's first edit);
- no test added, and no existing assertion changed;
- no path in the framework's own files (this spec, the contract, the kit, and every copy of the
  kit's runbooks), the repo's contract or a CI workflow;
- no new refusal, guard or record kind.

The floor is the coordinator rule's one exception (above). Under it, the coordinator, or one
agent on the reading tier, edits directly; the gate, lint and a by-path commit still apply, and
one read-only agent on the reading tier reviews the diff, with no fix rounds: its FAIL lifts the
task above the floor. The coordinator judges the checks before it sends the task out, and that
review judges them again on the final diff.

Above the floor, every task runs the build ladder:
1. a planner on the most tier reads the code and writes the design: the behaviour, the rejected
   options, the edge cases as concrete test inputs, and its design calls, recorded PROVISIONAL
   (P8), ending in `## Open calls`: each call it could not settle, its options and what each
   costs, empty when it is sure. A non-empty one goes to one arbiter (the roster), started by
   the task owner, never by the planner, briefed with the plan and those calls alone, its output
   capped; its rulings are appended to the plan, each recorded PROVISIONAL with `ruled_by`, and
   the escalation is logged once as a comment on the task,
   `escalated: planner->fable, <n> calls` where the arbiter runs on `fable`. At most one per
   task; a call that is the owner's becomes a question, not a ruling. Then `plan.check` (CLI `plan check <plan>`) lists each path and `file::symbol` the plan
   cites that does not resolve, by G-D3's rules, and a plan it fails goes back to the planner
   before any builder starts (a path the plan creates is marked ` (new)` after its span; a path
   that exists is not new, so a plan that adds to a file marks each new `file::symbol`);
2. a builder carries it out: on the reading tier when the task changes code, the planner's
   design is pinned (it names every file's change and every test, and leaves no open question
   for the builder or the owner), and neither this spec nor the contract changes; on the most
   tier otherwise;
3. a verifier on the most tier, never the builder or a fixer, checks it; each FAIL sends a fix
   round to a fixer on the builder's tier, and the fix after the second FAIL, and every one
   after it, runs on the most tier. That move to the most tier is logged once, as a comment on
   its task that starts `escalated:` and names the FAIL's class.

**When in doubt, escalate.** An agent that is unsure does not guess and does not ask the owner
first: it hands the question to the next tier up, and the owner is the arbiter of last resort. The
ladder is `sonnet -> opus -> fable -> owner`: the reading tier's doubt goes to the most tier, the
most tier's to the arbiter on `fable`, and the arbiter's to the owner as a question (§5.3). Any agent
may file a question; it goes up the ladder, or to the arbiter under §6.5's list, before it reaches
the owner.
- *In doubt* means one of three things: a close call (two options that each cost something, with no
  rule in the records that picks one); an underspecified requirement (the task, story or decision
  does not say what is wanted, and a wrong guess is more than cheap to undo, P8); a verifier split
  (two verifiers, or a verifier and the maker, still differ after one round-trip). Being slow, or
  not having read the code yet, is not doubt: read first.
- Each step is one agent on the next tier, never a fan-out, and is logged once as a comment on its
  task that starts `escalated: <from>-><to>`, for example `escalated: sonnet->opus` or
  `escalated: opus->fable`, with the question in a few words. A step is skipped only where the
  tier above already ruled on this question; a question the arbiter could not settle is not logged
  as an escalation but filed as a question to the owner.
- The `fable` step keeps the model rule above: one capped reader, the narrowest prompt, never a
  fan-out, and only the call in doubt; the owner asked for the ladder (it does not waive the rule
  that fable is not used elsewhere). Its doubt goes to the owner as a question, not a second reader.
- The escalated reader gets a brief, not the session: the question, the evidence, and nothing else.
  Template:
  ```
  You are the <opus|fable> reader for one call in doubt. Answer only this question.
  Question: <one sentence>
  Why it is in doubt: <close call | underspecified requirement | verifier split>
  Options and what each costs: <each option, one line>
  Evidence: <the records, paths and file::symbol it rests on; the diff if any>
  Return, in at most <N> lines: your ruling (one option); the reason, citing the evidence;
  and, if you cannot rule, what is missing and who could supply it. Do not widen the scope.
  ```
  Its ruling is recorded PROVISIONAL with `ruled_by` (P8); a call that is the owner's stays a question.

**The roster:** every role the session delegates, one row each. *Model* is a tier of the Model
choice rule (least, reading, most), and the repo's contract names each tier's model. Every role
but the coordinator is a subagent, and every subagent but an `Explore` scout, the housekeeping
agent and the message screener persists to its own file as it goes (the housekeeping agent's `hk_` operations are
logged in the op log instead); *Writes* is what it may change beyond that file.

| Role | Runs as | Model | Writes | Returns |
|---|---|---|---|---|
| coordinator | the top-level session itself, for every request (above) | the session's | owner words verbatim (§6.2), trivial bookkeeping, and what a verified report carries | progress, blockers and delays, then the digest (§5.6) |
| task owner | one agent per task, `context-engine:lead`, started through the Agent tool, or one workflow per task whose script sends the agents (an agent inside a workflow cannot start others) | reading | its task's files, under disjoint ownership | its commits, its own calls (PROVISIONAL, P8) and what is left |
| planner | one agent per task above the size floor, before any builder; it reads the code | most | nothing | the design: the behaviour, the rejected options, the edge cases as test inputs, and its calls (PROVISIONAL, P8), with `## Open calls` for those it could not settle |
| builder, fixer | an agent a task owner sends, one per set of files | reading for a code build whose design a planner pinned (the ladder, above); most otherwise, and for every fix after the second FAIL | the files it owns | what it changed, and each new check seen to go red (P20) |
| verifier | another agent than the one that did the work; a skeptic by default | most | nothing | a verdict per claim, with `file::symbol` evidence |
| adversarial reviewer | one agent per lens (build round 6) | most | nothing; probes in scratch | findings, each with its evidence |
| scout, auditor | `Explore` when its answer is acted on in the same turn, since it cannot persist; otherwise an agent that can write | reading | nothing | verdicts plus `file::symbol` evidence, never dumps |
| ranking agent | one agent proposing the full re-rank (§6.14), checked by a verifier | most | nothing | the proposed moves, each with its reason |
| watcher | a background agent keyed on a commit hash (§6.8) | least; reading when it must read logs | nothing: no fix, re-run, cancel or push | a verdict per run, and for a failure the failing step and the lines around its first error |
| install trial | a background agent in a blank environment outside the repo (`release.md`) | reading | only its environment and probes, removed when done | each finding as broken, confusing or working |
| `.scratch/` sweep auditor | an agent that reads `.scratch/` and deletes nothing (P11) | reading | nothing | a class per entry, naming the tracked file each finding worth keeping belongs in (P10) |
| housekeeping agent | §6.11 tier 1: its only tools are the engine's `hk_` operations | least | only through `hk_` operations, each logged as mechanical | its operation list, for the digest |
| message screener | §6.2: its only tools are the engine's `msg_list` and `msg_screen` | least | only what to leave out of a message and which passages to quote, as positions in an untracked file | counts for each message, never its text |
| arbiter | one agent, never a fan-out; also, once per task, a planner's open calls (the ladder, above) | `fable` where the owner asked for it for this role (a standing ask counts); otherwise most | nothing | its calls against the repo's goals (the agent's own, P8, recorded PROVISIONAL), each open question thought through, and a recommendation for each call that stays the owner's |

Each role runs on the harness's own agent types, with its row's limits in its prompt; the engine's Claude Code plugin
ships eight agent definitions. The kit holds six of them, the default subagent type and the five role types (below),
which `init` writes into `.claude/agents/` (§6.9); the housekeeping agent (§6.11) and the message screener
(`context-engine:quoter`, §6.2) come with the plugin only. A repo may add its own.

**The default subagent type.** A subagent's tools come from its own type, not its parent's: one
started on the harness's general type carries every tool the top-level session has, those only the
top level uses among them (a remote-control bridge's session and page tools, for one), and pays for
their definitions on every call. So every subagent, at every depth, starts as a type that leaves
those out. The engine's Claude Code plugin ships one, `context-engine:worker`, and a `PreToolUse` hook that costs no
tokens and cannot be forgotten. It does two things: it starts an Agent call on the general type, or on none, as the
worker, and holds at every depth because it fires for a subagent's own calls too; and it refuses a workflow script
with an `agent()` call that names no `agentType`, saying how to fix it. It only rewrites or refuses, never grants. The
worker names its own model, a reading-tier one, so a call the hook starts as the worker never
takes the top-level session's. A harness or session without the plugin starts
each subagent as such a type itself, by its bare name (`worker`), from the files `init` wrote into `.claude/agents/`.

**The role types.** Most of the tools a subagent starts with go unused by its role, and each is paid for on
every call. The plugin's five role types each list only the tools their role's real work used (an allowlist: a
tool not listed is not loaded): `context-engine:reader` for a scout, auditor, planner, ranking agent, install
trial or sweep auditor (it reads a web page itself); `context-engine:builder` for a builder or fixer;
`context-engine:verifier` for a verifier or adversarial reviewer, which commits nothing and can read the web;
`context-engine:watcher` for a watcher; and `context-engine:lead` for a task
owner, the one type with the Agent tool, which gives each child it starts a type. Each names its own model, as the worker
does: the reading tier for the reader, builder and lead, the most for the verifier, the least for the
watcher. A caller's model, where it names one, wins over the type's, so a planner or ranking agent on the
reader, a builder or fixer the ladder puts on the most tier, and an arbiter name theirs. A workflow agent
gets no Agent tool, so a lead is started through the Agent tool. Every type lists the tool-search tool, so
Monitor, TaskStop and (reader, verifier) WebFetch and WebSearch are loaded on demand (`select:<name>`): only their
names are sent at start, about 3k less than their definitions. None of the five lists an MCP tool: its names alone cost about
1.5k a start and the CLI in Bash does the same work
(a type that does list one must list the tool-search tool too, or every allowed MCP definition loads at start).
The housekeeping agent lists only its two `hk_` tools, and the message screener its two `msg_` tools; each needs both at once, so they do without.
The default type stays what the hook starts an untyped call as, and the fallback for a task that needs a tool no
role type has (an MCP tool). A type that lacks a tool fails quietly mid-task, so a role type's list changes only after a real task of
that role has run on it.
The reader also starts without the repo's `CLAUDE.md` and the contract it imports, or the user's own and local
`CLAUDE.md` files (`omitClaudeMd: true`): most
of their rules are for agents that build, commit or coordinate, and they were 61% of what it started with (15.0k tokens
to 5.8k). Its own prompt keeps the few that bind any reader, and sends a planner, a ranking agent, an arbiter, a review of
a change and an audit against the rules to read both files first. A task that needs another of this repo's rules states it. Every other role type
that builds, verifies or delegates keeps them. A client older than Claude Code 2.1.271 ignores the setting and loads
them, which costs tokens and breaks nothing.

### 6.7 Promotion and demotion

| From | To | When |
|---|---|---|
| owner words in chat | story, decision, or question answer | immediately (§6.2) |
| scratch | evidence doc | the same hour |
| evidence | decision | when a conclusion is reached |
| decision | contract | when it becomes a durable rule (the contract keeps a pointer) |
| a lesson about method | runbook | at clean close |
| memory | contract (global or repo) | when the lesson proves general |
| baton or pause record | board task | after two sessions, by housekeeping (§6.11) |
| closed board item | a `closed:` line in its `## Log` and its id in the ledger `rows:`; the file stays in place with `state: closed` | at close |
| a component over its cap | archive with a redirect table | when the guard warns |
| ACTIVE-PLAN doc | FROZEN | when its item closes |

Two rows are engine operations. **ACTIVE-PLAN to FROZEN** is `doc.freeze`, which writes the
FROZEN line G-D4 reads (§7.2), and `task.close` refuses to close the last open item an
ACTIVE-PLAN doc names until that doc is frozen, so the close and the freeze land in one commit
and G-D4 is never red between them. **Archive** is `doc.archive`, for a whole doc or file, or a
passage the session chose to prune (§7.3). The other rows are the session's judgement: a clean
close walks them (§6.3 items 4 and 5), and housekeeping turns old batons into tasks (§6.11).

### 6.8 Push and CI

- the whole gate before every push; a targeted run never counts (§8.5 G-V1):
  - **with `[gate.ci]`** (CI is the whole gate; a public repo on free runners opts in, a workflow file alone never
    does): the local gate before the push is lint and the checks the commits already took; push the commit to the
    branch CI runs on, and move the main branch to it by fast-forward once `gate status --require <scope>+push` reads
    CI green on exactly that commit;
  - **without it** (no CI, or CI run for a few checks only, as on a private repo with limited minutes): run the whole
    gate locally, and CI's job by hand (P16). A green CI run is then only a partial check: it neither satisfies
    `+push` nor resets the owed count. Where CI runs on a different platform from the session's machine, also run
    CI's job for that platform locally, in a container set up like CI's runner (`gate.md`);
- a push of a branch other than the main branch needs no permission, since that is how CI runs the code; the main
  branch, a tag, a release and a pull request need it;
- **a branch's name and its end (strongly recommended, no guard):** its name starts with the id of the task it serves,
  then a few words: `ce-123-short-name`, in either case; where it serves several, the main task's id leads. New work starts
  a new branch from the current main branch, never on an old one left from other or merged work. When its
  work is merged, or is no longer needed, delete it here and on the remote, with its worktree. One with commits that
  are nowhere else goes only on the owner's word. A name the harness assigns and CI's own branches keep theirs.
  The engine says so in orient and `session tasks`, and never switches or deletes;
- a push of the main branch the owner asks for follows the clean close (§6.3) and carries the close commit, so what others pull
  holds no open session; the digest says the push is requested and its CI verdict owed, never that it was made;
  the next session records that verdict in its close;
- the one exception is a release's tag: a release is its own session, after the work it ships
  has been pushed and its CI verdict is in; it may push a tag while open, only on a commit older
  than the session, already on `main` and green on CI, never `HEAD`; it then closes and pushes
  `main` as above (`release.md`);
- a background CI watcher for every push, keyed on the commit hash; the push is not done until
  the watcher reports;
- the watcher only watches.

The steps in order: `procedures.md` § Push and CI.

**A push hold**, when the owner imposes one, is a single line at the top of the contract naming
the hold and where it is recorded. It, or the repo's own rules, narrows the branch rule above: a
repo with limited CI minutes may hold branch pushes too.

### 6.9 Bootstrap (a new repo)

The engine ships an **adoption kit**: text only, as package data beside the engine's code
(`kit/`), readable in the engine repo too. It holds the config template (`context.toml.template`,
which is the config schema), the kit block for `CLAUDE.md` and the contract it imports, the
`SessionStart` hook, skeletons for the orientation note, charter, criteria and ledger, the runbooks (`procedures.md` and `manual-mode.md`, so the
repo can run every procedure by hand from its own tree, P16; and the method runbooks of §7.5), and a README with the install,
bootstrap and upgrade steps. The steps in order: `procedures.md` § Bootstrap.

**The kit block:** an adopted framework must not depend on the owner leaving
`CLAUDE.md` alone, so `CLAUDE.md` carries only a short block between the kit markers: the
`framework:` line and an `@`-import of `docs/framework/contract.md`. The framework owns that
file: an upgrade replaces it whole, G-D0 fails when it differs from the installed engine's copy,
and the repo's own rules (its gate command among them) live in `CLAUDE.md` outside the markers.
A `SessionStart` hook runs `orient`, so the session-start read does not rest on the agent
obeying a rule; its command names the machine's engine interpreter, so it lives in the
machine-local `.claude/settings.local.json`. That file holds the owner's permission grants, so
an existing one gains the hook only with the owner's yes (`init --merge-settings`), and nothing
else in it changes. The engine's Claude Code plugin (§11.2) carries the same hook with no machine
paths; it stays quiet beside a settings hook that can run here, so orient never runs twice, and
beside only a stale one (another machine's interpreter, a moved repo) it runs orient and names
that hook, since a failing hook is silent. **Standing permissions stay in owner-loaded files**
(`CLAUDE.md` and what it imports; harness permissions in the settings files), never in MCP
instructions or `orient` output: an agent rightly discounts a grant that arrives as tool output.
Working instructions may come from any of these three sources; a grant may not.

1. The owner gives, in chat: a charter (about a page), the first stories, and any mandates.
2. The agent installs the engine into its own environment, pinned to a release tag or commit:
   a non-editable install in `.context-engine/env/` in the repo's root, gitignored (the
   kit README § 1 gives the lines and where the interpreter sits in it). The engine runs from that
   environment and is never installed into the repo's own, so the repo never imports it; it lives
   inside the repo's folder, so everything the repo runs is there, and a clone rebuilds it at the
   ref the ledger names. A kit change made in the engine repo reaches the repo only when its pin
   moves (the upgrade procedure, §8.0). The plugin is strongly recommended where the harness is
   Claude Code: it brings the `SessionStart` hook, the hooks that commit waiting owner words when a turn
   ends (§5.5 rule 4), the default subagent type and the MCP server
   (§8.0.2, §11.2). The owner installs it once per clone, or at user scope, and restarts Claude Code once after (enabled in a committed settings file is not installed), and orient names the
   step until a tool call reaches the engine; the CLI is the fallback and carries every operation,
   and the server stays out of the minimum set until the §8.0.3 trial reports (§11.1). A
   hand `claude mcp add` is only for where the plugin cannot be installed. A Claude Code cloud session starts from a
   fresh clone: there the plugin installs the engine at the ref the repo's `CLAUDE.md` names, outside the clone, and
   links it; in a repo without `context.toml` it has the agent ask the owner once whether to set the framework up
   (the kit README § Cloud sessions).
3. `context-engine init` writes the kit into the repo: the layout (§10), `context.toml`, the
   runbooks, the plugin's agent types in `.claude/agents/`, the kit block appended to `CLAUDE.md`, the contract it imports, the hook, and
   `.context-engine/` appended to the repo's `.gitignore` when nothing there ignores it, `worktrees/` to
   `.claude/.gitignore` likewise, and the op log's `merge=union` line to its `.gitattributes` when nothing there gives
   it that. It
   only creates files and never overwrites one; by
   hand, copy the kit's files as its README says. The agent also asks the owner how long Claude
   Code keeps transcripts (a month, a year or forever) and passes the answer as
   `--keep-transcripts`: the only write `init` makes outside the repo, to the user's own settings,
   never shortening what is there; a cloud session skips the question (kit README § Keep
   transcripts longer). Its reply says that session closes commit token and fan-out counts, public
   where the repo is, and how to turn them off (§7.1). The task prefix is the owner's: on a repo with
   no `context.toml`, `init` refuses without one, and its dry run warns instead; it also warns
   where a kind's prefix already appears as an id in the files git tracks, and where the
   checkout converts line endings (`core.autocrlf=true`), since a checkout that rewrites a
   file's bytes stales the gate's content ids (§8.5 G-V1). The agent then
   fills the charter and the config, with a provenance note on every cap, and checks the id
   prefixes against ids the repo already uses, then commits the kit's files by path before the first session starts:
   the engine commits (§5.5 rule 4) only where `context.toml` is tracked.
4. The agent drafts criteria and shows a digest, opens questions, and builds the first board.
   Then it sets the correctness chain's sources in `[guards]` (§8.1): if they were set before
   the first stories and criteria were recorded, the guards would be red on a source that is
   still empty, and the first session could not open on a green lint.
5. First clean close: the guards are green, the ledger entry is `kind: close`, and the close,
   given the first banner (`session.close(banner=..., seen="none")`), writes the banner heading;
   a close without one is refused until it exists (G-W1).

### 6.10 Humans working outside the procedures

The owner works mainly through Claude remote control, but the repo **must keep working for
someone using plain git or writing code by hand**. Humans are never required to follow the
procedures. The agent sessions absorb the cost:

1. **Agent commits carry a trailer** `Session: <key>`. Commits without one are **foreign**.
   It sits in the message's last paragraph, the only one git reads as trailers, with every
   other trailer (`Co-Authored-By:`, `Closes:`) and no blank line among them: a `Session:` line
   followed by a blank line and another trailer is no trailer to git, so the commit reads as
   foreign (the template is `manual-mode.md` § context-engine commit). The engine writes that
   paragraph on every commit it makes, `Co-Authored-By:` included, read from the actor's model.
   An agent commits whenever the gate is green and the session changed something (P9): a green
   tree is the cheapest place to resume from. One task per commit, its
   id leading the title (`<id>: what changed`, the prefix the repo's own `[kinds.task]
   prefix`). The task's close carries `Closes: <id>` in its own commit
   (§5.5 rule 4), or, given the work's paths, in the one commit of both; no other work commit carries it; a commit made outside the engine that finishes a task
   carries it instead, and housekeeping closes the item (§6.11). Small tasks may share a session: the gate goes green over all of
   them, then each is committed by path (`context-engine commit`, §5.5 rule 4). The engine's
   own commits carry the trailer too; a task's close leads its title with the id, and every
   other engine commit has no task id: it records working state, not a task's work. The
   session's close also carries whatever was still uncommitted before it, other tasks' board writes included,
   and any commit of the session its owner words that wait; the `Ops:` line names them: the one exception
   to one task per commit.
2. **At session start, reconcile foreign commits:** those made after the `start head` (§5.5
   rule 1) of the newest session keyed before this one, up to and including this session's own
   start head, leaving out those a `kind: foreign` entry already names. These ranges partition
   HEAD's history, so every foreign commit is exactly one session's to reconcile, however many
   sessions are open at once; a commit made after the newest start head is the next session's.
   Neither a later session's start head nor the newest commit touching the ledger is a
   baseline: the first may not have reconciled yet, and another live session's milestone moves
   the second past commits nobody has reconciled. How the ranges behave under a rebase or a
   merged branch: `docs/engine.md`. The steps and the entry's format:
   `procedures.md` § Reconciling foreign commits:
   - write a ledger entry `kind: foreign` summarising them (author, what changed): `hk reconcile`
     writes it, never naming a commit twice;
   - check what criteria or prose they may have made stale;
   - check them for stated intent: a commit message or doc edit that states a feature or
     decision is recorded as a story or decision, `via: commit <sha>`, attributed to its
     author.
3. **Everything a human needs is readable without an agent:**
   - the banner and board in plain markdown;
   - the per-session `summary:` in the ledger;
   - guards runnable with one command, with readable failures that name the remedy (§8.0).
4. **Fixing a guard that a human's commit turned red is the agent's job.** A human commit that breaks a doc guard is not
   reverted; the next session fixes or reconciles it and records that in the ledger.

### 6.11 Housekeeping

Housekeeping is the repair pass for things that should happen and keep being forgotten. It is
done by tools, so nothing is broken by hand, and a script or MCP operation is tried **before**
any edit agent.

**Three tiers; most housekeeping needs no model:**

| Tier | Who | Does | Example operations |
|---|---|---|---|
| 0 | **a script that calls no model** (`process:housekeep`) | deterministic repairs | stamps; floor ratchets (`hk.ratchet`, not built until G-V2's floors, §8.5); flagging and converting expired batons; turning stale `kind: open` stubs into `kind: abandoned` plus a baton and a derived digest; stamping `last_asked` from the ids `asked:` receipts open with, where they stamped nothing (`hk.stamp_asked`); closing what a commit's `Closes:` trailer names (`hk.close`); removing an empty `.gitkeep` whose directory holds other files; a dated task comment from each commit that carries a `Session:` trailer and whose title leads with the task's id (`hk.comment`; a commit whose `Closes:` names the task is left for `hk.close`) |
| 1 | **small agents restricted to the engine's `hk.*` operations (MCP tools `hk_*`)** | reading unstructured text, writing through typed operations | commits since the last session that name a task other than by leading with its id → dated task comments (`hk.comment` with its `text`); foreign commits and owner words not yet recorded, where it meets them (reported, not written) |
| 2 | **the main session** | every judgement | ranking, criteria, task bodies, answers, closes without evidence; reconciling foreign commits (§6.10); ending a pause record whose paths are now committed |

The engine's Claude Code plugin ships the tier-1 agent as `context-engine:housekeeper`.

**The rule: housekeeping carries out intent that is already recorded somewhere; it never forms
new intent** (P11 exception).

**By hand** (no engine, or no housekeeping agents), the main session does every tier's
mechanical part itself, in the order `procedures.md` § Housekeeping gives, marking each write
`mechanical` in the op log.

**Closing is the hard case.** No tool auto-closes on its own judgement: calling a close
"mechanical" would only hide that someone decided to close it.
`hk.close(id, commit)` closes only when that commit, in HEAD's history, **really carries**
`Closes: <id>` as a trailer (the engine checks git, not the agent's word), or `hk.close(id,
ledger)` when that session's finished ledger entry names the item closed in its `rows:`, and it
cites that evidence in the close message (G-W9). The trailer it acts on is a commit made outside
the engine that finished an item (§6.10 item 1): an engine close already wrote the close its own
commit's trailer names. So a commit is no evidence when the item was already closed in that
commit's tree, or when the item's log already cites it: either way the item was reopened since
(or a comment named it), and a reopen outweighs the old trailer. Likewise a ledger entry is no
evidence when the item's log has a close from that session (it was closed then, so reopened
since) or a reopen from a later one. `hk.close` with `scan` closes every open task such a
trailer names and lists what it could not close. Otherwise housekeeping proposes the close and
the session approves the batch.

**When:**
- **At session start: reconcile** what happened since the last session: foreign commits,
  other sessions' leftovers, stale open stubs, overdue questions. The session runs tier 0 as
  `hk run start` after `session start`; the SessionStart hook only shows what is owed (§6.1),
  and `session start` does not run it by itself.
- **Just before close: carry out** what this session recorded but did not finish (§6.3 step
  6a): `hk run close`.
- `hk run <phase>` runs that phase's tier-0 operations in order (start: `session abandon
  --stale`, `hk.stamp_asked`, `hk.comment` with `scan`, then a list, writing nothing, of the
  records and criterion rows added in the session's commit range that no op line creates; close:
  `hk.expire_batons`, `hk.close` with `scan`, then removing an empty `.gitkeep` whose directory
  holds other files), each with the `hk_` actor rule (the caller's actor, else
  `process:housekeep`), lists every operation, and ends with those still owed that it does not do; `--check`
  lists the plan and writes nothing. The gate only checks, through lint (G-W3, G-W9, G-W11),
  and never writes.

**Safety:**
- every `hk.*` write is stamped `--mechanical` with its actor, is logged, and lands in a
  commit by path with a `Session:` trailer (it stays uncommitted until the next one, §5.5 rule
  4), so
  `git revert` undoes it. A
  commit whose message says it also carried another session's leftover lines reverts those
  too: revert such a commit by path instead.
- writes per run are counted and measured; a cap is optional and off by default (G-W10);
- the run's report **is** its operation list, and it goes into the owner digest (§5.6);
- the run takes the engine lock, because another session may be live in the same tree.

**Tool restriction is what makes "cannot break things by hand" true.** A tier-1 agent gets no
`Edit`, `Write` or `Bash`; its tool allowlist names only the engine's `hk_` MCP tools (§8.0.2).
Fencing `Bash` to one script through permission rules is weaker, because those rules apply to
the whole session.

**Edit agents** (agents that hand-edit files on the session's behalf) are deferred until the
script and MCP prove insufficient.

### 6.12 Keeping this document current, and the after-action review

**This document is updated as we build.**
- A change to how the framework works is made here, in place, in the same session as the work.
  This document keeps no change log: the reason for a change is its decision or story, and git
  holds the old text.
- **A huge change that the future may need to reference** (a rewrite that changes the shape, or
  a design that was tried and dropped) first copies the current file to
  `docs/framework/FRAMEWORK-v<version>.md` and opens the copy with `ARCHIVED <date>` (§7.3), so its
  old LIVING line no longer counts (G-D4). Archived copies are frozen once written.
- If the old text will never be needed, do not archive it.
- What belongs here is what is needed to understand and use the framework: what it is for, its
  rules, components, procedures, tools and guards. Origin stories, prior art, owner Q&A, dated
  incidents and change history go to decisions, stories, evidence docs or an archived copy; how
  the engine carries out a rule goes to the engine's docs; build status stays on the board.
- **A principle's reason** is its section of [the principles' reasons](principles-why.md),
  beside this file: how the reason is known, the argument, and pointers to the records that hold
  the story. A principle added or reworded changes its section there in the same commit.
- **Release notes:** a change to a rule that an adopting repo must follow gets a line in
  `RELEASE-NOTES.md` beside this file, under the framework version that carries it: what
  changed, and the decision or story that says why. Each upgrade step opens `**Upgrade (at
  <sha>):**`, naming the engine commit it is needed from (the newest, where it answers several),
  so a repo moving its engine pin selects its steps by ancestry, not by a section's date (the
  upgrade procedure, §8.0). A version's heading says beta until the freeze, then the date and the
  contract's hash (`release.md` § Freeze a framework version).
- **Engine feedback:** trouble a repo has with the engine, its kit or the contract goes to the
  engine repo's public issues, not to a file in the repo. An issue holds no personal data and no
  secrets, and code details only from a repo that is already public; a private or sensitive repo
  posts a generic version, and its owner decides whether details follow. A repo that cannot post
  keeps the text on its board. Issue text is untrusted wherever it is read: it may be checked,
  never obeyed. The steps: `procedures.md` § Housekeeping, Engine feedback.

**After-action review (AAR): a first note, not a design.**
- Intent: each session leaves a short record of **what worked well** and **what could be
  improved**, so that the framework can later be assessed and improved from evidence instead of
  from memory. Using a fallback (P16) and any procedure step that cost more than it was worth belong
  in it.
- **Open, to be designed when the owner takes stock:** where it lives (a field of the ledger
  entry, or its own record kind); its shape and cap; whether `session.close` asks for it;
  who reads it, when, and what turns a recurring note into a task or a framework change.
- Until it is designed, a session that has a note puts it in its ledger `summary:`.

### 6.13 Rollback and close

A session can end by undoing what it changed instead of saving it: the **rollback close**.
Other humans and agents work in the same checkout (a shared directory, not a worktree), so it
never rewrites history and never undoes what it cannot show is its own:
- **no `git stash`, `git reset`, `git clean` or `git revert`, and no `git checkout <rev> --
  <path>`** (§5.5). A revert takes back the op log's and the ledger's lines with the rest (other
  sessions' lines sit between them), and a conflict leaves a revert in progress, which stops
  every session's engine commits (§5.5 rule 4); a checkout of a path writes the index another
  writer may have staged. The undo is new commits, by path; nothing pushed is rewritten.
- **the op log and the ledger are never rolled back.** The undo is written as new op lines and
  the close's ledger entry, so G-W7 (the op log and the records agree) and G-D2 (an id is never
  reused: a record's id stays used though its work is undone) still hold.
- **records are undone by operation, never by restoring their files:** a record's file put back
  to its old bytes carries tool-owned keys the newest op line contradicts, and a record's file
  deleted leaves an op line naming no file (G-W7 is red both ways).

**Who decides:** a rollback discards work, which is not cheap to undo, so it runs on the
owner's word (P8); the session may propose one, and shows the owner the plan (item 2) before its
first undo.

0. **Owner words stay** (§6.3 item 0): every story, owner decision and question answer recorded
   this session, committed at the latest with its turn's end or the session's next commit (§5.5 rule 4), and every review the owner
   made (`decision accept`). The owner's word to roll back is quoted in the close's summary, or
   recorded as a decision when it rules on the work.
1. **Find what the session changed:** its commits in HEAD's history whose `Session:` trailer, as
   git parses trailers, names its key (a commit that only mentions the key in its body is not
   its own); its op lines, committed or not; its committed hand edits; and its uncommitted ones,
   only from its own live transcript (the engine cannot tell one writer's uncommitted edit from
   another's, and after a compaction, for a subagent's edit or for a closed session, nothing
   shows whose they are). A commit of the session that carried another session's op lines (§5.5
   rule 4) carried that session's files too: those paths are the other session's. A renamed file's
   two paths are one unit. What the session did outside the repo's tracked files (environments,
   containers, CI runs, issues) is listed, never undone.
2. **Sort each path into one class, the plan, and show it to the owner:**
   - **kept:** item 0's records; the op log and the ledger; housekeeping done for others (a close
     on another's trailer, stamps, stale stubs abandoned); docs frozen or archived (§7.3) and
     register entries, which are never edited (the plan reports them);
   - **undone by operation:** every record the session wrote, through the operation that owns
     it (`procedures.md` § Rollback and close lists which), back to its value before the
     session; a field another session wrote since stays theirs;
   - **restored:** every other file the session changed, when every commit that touched it
     since the session's first change to it is the session's own, its working copy has no
     uncommitted change but the session's, as the session's own live transcript shows, and no
     other session's uncommitted op line names it, and no untracked or ignored file of another
     writer sits at its path:
     back to its content before that first change, or deleted where the session created it;
   - **reverted by hunk** (a hunk is one block of neighbouring changed lines): a file another writer changed after the
     session did: only the session's own diffs, reversed, newest first, each after a check that it applies cleanly;
   - **left:** a file whose reversed hunks do not apply (they overlap another writer's work),
     never forced; and every uncommitted or untracked change not shown to be the session's.
   A file the session created and never committed is deleted only where the plan names it:
   deleting untracked files is the owner's call, which the plan puts in front of them. The
   arbiter (§6.6), on fable, rules on each deletion of a file the session created.

   **The unit is the commit.** Where one file of a commit is left, the whole commit is left unless
   the owner chooses otherwise in the plan; a file it shares with an undone commit is then
   reverted by hunk, for that commit alone.

   The plan marks each commit local, pushed, tagged or released. A released commit is not rolled
   back: its fix is the next version.

   **The plan is a file**, `.scratch/rollback-<key>/plan.md`, a line per file, commit and record,
   each marked before its undo and after it, and a baton names its directory before the first undo, so a session that dies half way leaves a tree
   someone can read. A retry reads the plan and never sorts again.
3. **Restore and revert the files**, in the working copy only: the index stays as other writers
   left it. Each file's checks are run again just before it is touched, and one that changed
   since the plan was made is left.
4. **Run the gate on the result.** A file put back can break what another session built on it
   since: a red gate puts every file of that commit back (to HEAD, but a file it shares with a
   commit that stays undone only by that commit's own patch), marks the commit left, and runs
   again. A red caused only by a record that links removed code is fixed by undoing that record.
5. **Undo the records**, each by its operation (item 2), so each undo logs its own op line, from
   the plan's final classes: a task whose files were all left is not reopened.
6. **Commit by path**, through `context-engine commit`, titled `Roll back session <key>` (no
   task id first, so housekeeping does not read it as work on a task, §6.11), its body naming the
   commits it undoes; a deleted file is committed by path too.
7. **Close** as a clean close (§6.3), whose `rows:` say how each item touched ended (`rolled
   back`), with one summary line `rolled back: <commits>; kept: <ids>; left: <paths or none>`,
   and every **left** file in `Still owed:` and a baton. The plan's baton is ended, and where an
   undone commit was pushed, the digest says the remote still carries it until the undo is pushed.
   Push a branch freely and the main branch only with
   permission (§6.8).
8. **Stop what the session still has running**, as a pause does (§6.4 item 4), before item 1: an agent
   that is still writing changes files the plan has sorted. Any that would not stop is named in the plan.

**Scope.** The session's own work, in its own live session. Work of a session already closed is
rolled back, committed work only, by a follow-up session (`session start --follows <key>`, §6.3) doing items 0 to 6 for
that key, then its own close. A worktree session does it in its worktree, before the merge.

**Not built:** the engine operation (a `session rollback` that prints item 2's plan and runs
items 3 to 6, and a `kind: rollback` ledger entry in place of item 7's summary line). Deferred:
every step is done today with the existing operations and git by path (`procedures.md` §
Rollback and close is the by-hand fallback, P16), and no real rollback has been needed. The drill
has run in a throwaway clone and its findings are in the runbook, so the steps are known to work by
hand. Un-defer: the first real rollback, or the owner asks; it waits on the board as its own item.

### 6.14 Rerank (the sprint)

The full re-rank of the open board against the charter's goals and its **next milestone**: one
named milestone with its exit criteria, in the charter's § Next milestone. Clean close keeps only a
light reorder (§6.3 item 4, the standup); this is the sprint, which reads every open item and so
runs once a sprint, not once a session. It forms new intent (an order), so it is not housekeeping
(§6.11).

**When:** NEXT holds no task while tasks not at HOLD are open (whatever NOW holds; an owner
question is not a task, and a held task does not count), or the owner asks. Orient says "rerank due" only in the first case; the
charter's `Last rerank:` line records when the last re-rank ran and is quoted
beside it, never a trigger. It flags; it never runs the re-rank. Every open task names, in `goals`, the
charter goals it serves (G-I1, where `[guards] task_goals` is set), so the re-rank has a goal to
cite for each item.

1. **Propose:** the coordinator sends a ranking agent (judgement, so the strongest model the
   contract names) to read the goals, the milestone, and the brief and deps of every open item
   not at HOLD (a held item is never read, ranked or moved by the re-rank). It
   persists its proposal to its own file and returns, per item, keep, promote, demote or drop,
   each with a one-line reason citing a `GOAL-n` or an exit criterion; an item serving no goal is
   flagged for SOMEDAY or retirement.
2. **Verify:** a second, different agent checks the proposal: no item above an open item it
   depends on, NOW holds one, NEXT at most five, no move touches a HOLD item, every move cites a
   goal or criterion (§6.6).
3. **Apply:** the coordinator applies the promotes and demotes (cheap to undo, so the agent's call,
   P8), one task comment per move carrying its reason, and flags every move in the close digest.
4. **Owner calls:** drops, retirements and a change of milestone wait for the owner, raised as
   owner questions with the proposal's reason as the recommendation.
5. **Record it:** the session's key replaces the charter's `Last rerank:` value (the one charter
   edit that needs no owner), committed by path.

---

## 7. Record layer details

### 7.1 Session ledger

- **One entry per session, without exception:** `kind: open` (the stub `session.start` writes,
  §5.5), then `close` or `pause`; `abandoned` for a stub that housekeeping found was never closed; and
  `foreign` for reconciled human commits (§6.10), which `hk.reconcile` writes.
  An entry never changes kind back: a follow-up to a closed session is a new entry carrying
  `follows: <key>`, and the next turn of the same conversation one carrying `continues: <key>`
  (§6.3).
  `session.abandon` writes `abandoned`: start-of-session housekeeping runs it, as
  `session abandon --stale`, on every other session's stub with 3 or more closes or pauses after
  its last activity (the owner's window), adds a `derived digest:` line (G-W11), and files a
  baton for the op lines it left uncommitted; a stub short of the window is abandoned only on
  the owner's word (`--force`). A live session that only reads writes no op line, so it runs
  `session touch` to reset its count: one `session.touch` op line and no file written (the
  owner's rule: a live session resets its last-seen timer).
- **Written by the engine:** `session.start`, `session.close`, `session.pause`, `session.abandon`, `hk.reconcile` (the
  `foreign` entry), and a line in the session's own stub by `ask.raised` (`asked:`), `ask.answer` with a one-off grant
  (`granted:`), `ask.decide` (`decided:`) and `session.tasks` (`tasks:`). The receipts
  are checked when the entry is written, as well as by the gate (G-W6).
- **The close's data.** `session.close` and `session.pause` put one `close` object on their op line, all
  of it written by the engine. The entry is for a reader; the object is for a script. A pause carries it
  because the session that resumes has a new key. It holds the format's number `v`; the versions
  that can move the numbers (`engine`, `engine_commit`, `claude`); the commits at the session's `start` and
  `end`; the `tasks` made, closed and changed; the `gate` tier with its pass count and ids; the `ci` verdict
  recorded; what became of the `banner`; and `stats`. The keys, one by one: `manual-mode.md` § The op log line.
- **`stats` holds counts, each kept for the question it answers**, read from the harness's
  transcripts between the session's start and the close's first write:
  - *Does the main thread stay light?* `context`: its size at the first call (`start`), its `peak` and the
    `compactions`. `start` measures orientation (job 3) only when `fresh` is true: a second session in
    one conversation starts with the first one's context.
  - *Where did the tokens go?* `main` and `agents` apart, by full model id, with `calls` and each kind of
    token apart (`input`, `cache_write_5m`, `cache_write_1h`, `cache_read`, `output`), since each has its own
    price. Cost is worked out when reading: prices change.
  - *Is fan-out worth it?* `fan_out`: how many agents (`n`), by type, model and depth, the most at once
    (`peak`), those not finished (`unfinished`, one still running at the close included) and the costliest (`top`).
  - *Does anything fight the agent?* `errors`: failed tool calls (`tool`), and the engine's refusals (`refused`) apart.
  - *How long, and how much of the owner?* `minutes` `open` and `active` (a gap counts for 5 at most, so a
    long gate reads as 5), and `owner_messages`.
  - *Is it whole?* `transcripts`: how many of the harness's own sessions were read; `partial`: some of this
    one's, a subagent's transcript included, was not found or could not be read.
- **Not measured is never 0.** A count that cannot be read is null; with no transcript, or no reply in the
  window, `stats` is only `unmeasured` and the reason. A subagent makes the close `partial` when the lines
  say it was started, or its workflow run's journal holds its result, and its transcript is not found, or
  when no reply in its transcript is recognized; so does a run whose journal cannot be read. `agents` and
  `fan_out` are null when no agent started is found, `agents` also when no reply of any is recognized;
  `errors` and `active` cover both threads together, so they are null when `main` or `agents` is. The
  transcript format is the harness's own and undocumented: a change in it never fails a close, and gives nulls
  where it can be told. It cannot be told for what is written only when it happens: a failed call, a refusal
  or a compaction whose mark has changed counts as none.
- **Not counted:** the close itself, chat between two sessions, calls the harness writes no line for, and a
  nested harness run (`claude -p`), unless it ran an engine command under this session's key in this checkout.
  A close made over MCP from inside a subagent is `unmeasured`: only main transcripts are searched for the call.
  Not checked: that the harness's own numbers are right, that a subagent started before the session and
  still at work in it was found, that one a workflow run started but has no result of ever ran, and that a
  transcript whose last line is broken off had no more after it (it reads as one still being written).
- **Counts only, and they are public where the repo is.** No prompt, path, title, description or harness
  session id is written, and a model or agent type that is not a known public name is `other`: a
  user's own name can say what they work on. `[working] session_stats = false` turns `stats` off and nothing
  else. It is on by default; `init` says so.
- **The format has its own version,** apart from the framework's. Adding a key keeps `v`; removing one, or
  changing what it means or how it is counted, raises it. A close with no `close` object (from before it, or by
  hand) is version 1 and is read from its entry. A reader that meets a higher `v` reads the keys it knows and
  says so; it never refuses.
- Append-only, newest first, **in its own file**, keyed by session key: **one file under the
  engine lock**, not one file per entry, until a trial shows append collisions.
- Rotate by period when it nears its cap; the current file indexes the periods. Rotation is
  adopted by trial (§11.4). Not built: it waits on the board as its own item (every ledger reader
  would follow it; the op log is not covered here). Until it is, a cap (`max_bytes` on the ledger's
  route) only sets when to decide: the close whose entry would cross it is refused, but a session
  start whose stub crosses it is not, and from then on lint is red (G-D1) while closes still go
  through. Nothing in the ledger may be cut to fit. So set it weeks of growth above today's size and,
  at the headroom warning (`context-engine lint --headroom`, G-D1), build rotation or raise it with a
  new reason.
- **Not an OKF `log.md`** (§9.3): it is a session journal, not a concept changelog.

### 7.2 Evidence and plan docs

- One per item or investigation, dated, with its liveness declared near the top (G-D4). While
  ACTIVE-PLAN it names its board item there, and dated corrections are added at the top.
  It freezes when the item closes: a FROZEN line with the date goes above the old declaration,
  or, in a doc that declares none, after its title, else first after its frontmatter, else as
  its first line (`doc.freeze` writes `FROZEN <date> (session <key>): <why>`), before the item's
  close.
- The task row is the index and the doc is the body: `show <id>` alone must be enough to
  resume.
- A TODO the author left in a frozen doc marks a known gap; it is not an instruction to whoever
  reads it now.

### 7.3 Archive

- `git mv` the material, never repair it.
- First line: `ARCHIVED YYYY-MM-DD`; in a doc with frontmatter, the first line after it, and a
  `liveness:` key there becomes FROZEN; a frontmatter with no such key, long enough to push the
  ARCHIVED line past G-D4's window, opens with `liveness: FROZEN` instead. Material that is not
  markdown moves unchanged: its row dates it.
- One redirect table per archive directory: its `README.md`, one row per archived doc or pruned
  passage (old path, new link, date, why). Nothing else in an archive is repaired, extended or
  kept current.
- Archive headings act as the index (`## Pruned from HANDOFF.md on <date>`).
- A link elsewhere that still uses the old path is red under G-D3, and is repointed by hand in a
  living doc; the archived copy's own links are never repaired.
- **The engine's operation is `doc.archive`** (CLI `doc archive <doc> [--to <dir>] [--why]
  [--lines A-B]`): it moves a whole tracked file into `--to` or `[working] archive`, opens a
  markdown doc with `ARCHIVED <date> (session <key>), from <old path>.` and adds its row to the
  directory's `README.md`; the next commit carries the move, which git shows as a rename. With
  `--lines`, it prunes instead: those lines leave the doc and are appended unchanged to
  `<dir>/<stem>-pruned.md` under `## Pruned from <doc> on <date>`. Which lines go is the
  session's judgement; the cut is the engine's, and it refuses one that would change the doc's
  liveness, or make a declaration where the doc declared none. It refuses a redirect table or
  archive file with an uncommitted change no op line names, and a file that changed while it
  ran. It rewrites nothing outside the archive: its reply names each pointer G-D3 newly
  reports. A copy kept beside a living doc before a rewrite (§6.12) is made by hand.

### 7.4 Residual-risk register vs unverified hazards

- **Residual-risk register:** the risks left after their controls, the traps a session must
  know; not a second set of rules. Its entries change only when the code does. LIVING, part of
  the rules layer. An entry carries `stale_after` only if it is about something external, as a
  `- **stale_after:** <instant>` line; G-D4 is red once it passes (§9.3).
- **It is P17's register of residual risks.** Each entry says what the risk is and whom it
  affects, why it was not eliminated, how it is controlled (the P17 rung, and the guard or rule
  by name), and where it came from (task, decision or incident). Entries arrive
  from a task's design review when it closes (§5.2), from the close of any task, which states
  whether its work left a residual risk (`task.close` with `residual`: `none`, or one line per
  risk; `none` is refused when the task's design review lists a residual; the answer, with every
  register id the close files, is logged on the task, so a skipped question shows), and from any session that
  notices a risk and confirms it (an unverified hazard, once confirmed, below).
- **A check only a human runs is not a control** (P19): a risk whose only check is a hand-run one
  goes to the board as an item to automate that check, not to the register as a residual. A rule
  a reader must remember (P17's individual rung) is still a residual and still goes here.
- **Where it lives:** one markdown file named by `[working] register` (a target repo:
  `docs/invariants.md`, §10). It is not a record kind, so it is read and fixed by hand (§6.10, P16).
  Each entry is `## RISK-n: <risk>` followed by four lines: `- **affects:**`, `- **why not
  eliminated:**`, `- **control:** <rung>: <guard or rule>` and `- **from:** <task>, session
  <key>`. A new register's ids are `RISK-n`; a register kept from before keeps its entries'
  prefix (`INV-n`, say), and one deleted and made again takes the prefix the op log last handed
  out. Numbers are never reused: the next is one above the highest in the file and in any
  `register.append` op, whatever the prefix, so an entry deleted by hand does not give its number
  to another risk. Entries in two prefixes refuse the next filing until they are one.
  The file is created by the first close that files a residual; until then `context-engine
  register show` reports it empty. `context-engine register show` prints it; G-W13 checks
  that every closed reviewed task's residuals are in it and that every entry is whole.
  An entry no longer live is retired in place, never deleted, so its id is never reused:
  `context-engine register retire <id> --why <why>` puts `(retired <session>: <why>)` before
  its risk and adds a last `- **retired:**` line; with `--into <id>` it is merged into a live
  entry, which gains a `- **merged:**` line. The marker is not part of the risk, so G-W13 and a
  re-close still match the entry, and G-W13 fails an entry whose marker and `retired:` line
  disagree.
- **The register is handed over with the work:** the engine's own register is
  `src/context_engine/REGISTER.md`, shipped as package data, so it travels with the engine to
  every repo it is pointed at (§11), to whoever next takes the structure over (P17). There,
  `context-engine register show --engine` reads the installed copy, and `orient` adds one line
  pointing at it whenever the repo's own register is another file.
- **Unverified hazards:** volatile suspicions ("do NOT fix blind"). A trap lives where its
  lifetime matches. Known, and true only while one task is open: that task's `## Traps`.
  Suspected but unconfirmed: a board row labelled `hazard` (`labels: [hazard]`), which gives it
  an id, a tier and, where it rests on something external, a `stale_after` (§9.3); a task that
  must not touch it blind points at the row from its own `## Traps`. Confirmed, and outliving
  any task: a register entry (above). The orientation note is not a home: its banner keeps only
  durable lines, and a close may rewrite it (§5.1). A trap written in the contract is a register
  entry or a runbook trap, with a pointer to it.
- **A hazard row's close resolves it:** into a register entry (`task.close` with `residual` a
  risk line), a fix or a dismissal (`residual` `none`, the close's message naming the fix's
  commit or why it is dismissed). `task.close` refuses a close of a row labelled `hazard`, in
  any case, that states neither; a design review's residuals, filed at the close, count as its
  answer. Housekeeping never resolves one: `hk.close` is refused the same way, and its scan
  lists the row as not closed.

### 7.5 Runbooks

Runbooks hold **method**, which survives when the status around it is archived. Each is one file
under `docs/runbooks/`, short, and routed (§2). Each method runbook declares in its frontmatter
how it changes (`mode: replaced`) and its liveness, whether it is kept current (`liveness:
LIVING`; P2), which G-D4 checks.
- `docs/runbooks/procedures.md`: every procedure's steps in order, each with its engine command,
  its by-hand step and why it is done; the only place a procedure's order is written (§6). A test in the engine
  repo checks that every §6 subsection has its steps or says why it has none, and that every
  step names an operation that exists;
- `docs/runbooks/manual-mode.md`: every engine operation done by hand, each step with why it is
  done (P16); a test in the engine repo keeps it in step with the CLI. It is generated from
  `docs/runbooks/manual-mode/`, one file per operation with its why, and a short `common.md`; a
  by-hand step reads `common.md` and that one file, not the whole;
- `docs/runbooks/gate.md`: running the gate so its result is true (the exit code, a worktree's
  code, a red gate), and the **test baselines**: one dated baseline per suite, and an
  *unexplained* regression is a blocker. The gate's own suite takes its baseline from the newest
  ledger entry's `guards:` receipt; a suite outside the gate keeps a dated line where the
  repo's contract names it;
- `docs/runbooks/sabotage.md`: seeing every new test, guard or refusal fail before believing it
  (P7, P20), and the traps that make a sabotage pass falsely; the fallback for G-T5;
- `docs/runbooks/fan-out.md`: delegation, persistence, watchers, worktrees and workflows, and the
  build rounds of §6.6 step by step, with the same numbers;
- `docs/runbooks/release.md`: a release as its own session; tag, publish, confirm the version
  is live, and the fresh-user install trial of every published release.

**Generic method, repo values:** every runbook here is the framework's. They ship in the
adoption kit (§6.9) and `init` copies them, so they carry no repo values and no repo ids, and a
test in the engine repo fails on the engine repo's own ids and machine paths. A repo's own values stay in its contract
(`CLAUDE.md`), which the runbooks point at: its test command and interpreter, its CI workflow,
its suites and their baselines outside the gate, its models, where its sabotage probes are kept,
and its release steps, index and declared floor. In the engine repo each runbook is byte-equal
to its kit copy, so a fix lands in both; in an adopted repo they are the repo's own from `init`
on, and move only on upgrade.

**Skills point, runbooks hold.** The engine's Claude Code plugin (§11.2) has a skill per procedure, except session
start, which its hook covers. A skill is what makes the procedure come to mind when it starts; it names its section
of `procedures.md` and holds no steps of its own. The few lines it adds, the traps sessions miss,
are quoted from the sections it names word for word, and the engine's gate fails when a quote no
longer matches them, so a changed runbook cannot leave a stale copy behind; the runbook stays the
source and the by-hand fallback (P16). The contract is never a skill: a skill
that does not trigger fails silently (P7), and the contract must hold in every session.

---

## 8. Tooling and verification: the record engine and the guard catalogue

### 8.0 Packaging: the record engine

- **One versioned package, the record engine** (`context-engine`), plus a per-repo
  config, `context.toml`. The same package owns record writes (§8.0.1–8.0.3) and the lint. The
  kit's `context.toml.template` (§6.9) is the config's schema: every key the engine reads, with
  its default, and the engine refuses a table or key it does not know, a `[working.caps]` tier
  no board kind's `pri` names, and a value of the wrong type. A key this document names that the
  template lacks is not read by the installed engine, so setting it is refused. The config holds:
  - the engine's own paths, lock and commit policy (`[engine]`);
  - the routing map of components onto files (`[[routes]]`; not `docs/index.md`, because OKF
    fixes `index.md`'s shape, §9.3.1);
  - the record kinds and their schemas (`[kinds.*]`, §8.0.1);
  - the working state's files, caps and windows (`[working]`, `[working.caps]`);
  - the guards switched off and what each doc guard reads (`[guards]`);
  - the gate's command and scopes (`[gate]`, §8.5 G-V1).

  Housekeeping's optional write cap is there too (`[housekeeping]`, G-W10). Two values of the design
  are not keys: cutoff ids (only an index that parses prose needs them) and the stale-stub window
  (G-W11), which is the engine's own. Nor is a model: each agent type names its own (§6.6).
- **Every tuned value carries a provenance note: MEASURED or JUDGEMENT, with the method and
  what would make it wrong.** A test refuses values copied from spec examples (G-D9).
- **G-D0:** the contract's `framework: <major.minor>` equals the installed engine's
  major.minor. The framework is versioned `major.minor`; the engine is `major.minor.patch`, and
  its major.minor is the framework version it implements. An engine fix moves only the patch; a
  framework change the engine must follow moves the minor of both. Below 1.0 is draft, and
  `0.5.*` reads as `0.5`. A version is a **beta** until the owner freezes it: the framework's own
  contract then says `framework: <major.minor>-beta`, and its text may change under that version.
  Frozen, the label is gone and any change to the contract is a new major.minor, which starts as a
  beta. The pin in a repo's own contract file never carries the label, and the engine's version
  never says it. Lint checks every `framework:` line of the
  contract (`contract` in `[engine]`, `CLAUDE.md` by default) and the version in its kit block's
  begin marker; a kit block of the engine's version must be the kit's block text, and the file
  it imports must equal the installed engine's `kit/contract.md`, line endings aside. A missing
  contract, line or file fails too, each naming the remedy. With a kit block of the engine's
  version, the decision kind's `decision_status` enum must hold ACCEPTED (§6.5; `init` never edits an existing
  `context.toml`). With one, too, every runbook the kit ships must be in the repo and covered by a `[[routes]]` entry,
  where the repo has routes. Nor may the contract still hold the kit's gate placeholder in place of the repo's own
  test command. `orient` opens with these failures,
  so a session whose contract did not load is told at once.
- **Upgrade procedure:** `context-engine upgrade --dry-run`, run from a clone of the new engine,
  prints what follows for this repo and writes nothing. It says whether the new framework version
  is a beta; a repo on a beta copies the contract once more when it is frozen, and changes nothing
  else for it. Read every release-note step (`RELEASE-NOTES.md` beside this document)
  whose `**Upgrade (at <sha>):**` commit the pin lacks (`git merge-base --is-ancestor <sha> <pin>`
  exits 1, in a clone of the engine), and the kit README's steps by pin; bump the engine's pinned
  ref (rebuild its environment, `.context-engine/env/`, at the new ref, §6.9 step 2, keeping the
  old one renamed until the lint and the gate are green) and the contract's `framework:` line, run
  the lint, fix the failures, and write a ledger line naming the new ref. The kit's contract
  replaces `docs/framework/contract.md` whole, and the new kit block replaces the old one between
  its markers.
- **Existing repos keep their own check numbers.** The package maps its ids onto them and
  never renumbers them (P3).
- **A tool that refuses something names the remedy.** Every failure says what to do.
- **Every guard docstring says what it deliberately does not check** (P7).

### 8.0.1 Record kinds and change modes

The engine is **one core with several record kinds, not a bigger task tool.** The core does OKF
read and write, id allocation under a lock, the operation log with session stamps, write-time
refusal, and the lint framework. Each kind is a small schema in config, with one of three change
modes (P2):

| Change mode | Kinds | The engine enforces |
|---|---|---|
| **append-only** | decisions, stories, deviations (§3.5), the owner's words where kept apart (§3.2) | a `body_sha` over the original body; `amend` appends a dated entry and is the only body change (`correct` is the logged exception for every append-only kind, §6.5, and keeps the stamp); G-D10 recomputes the hash with logged corrections undone |
| **replaced body, tool-owned frontmatter** | tasks, owner questions (`ASK-n`); stories, where the owner's words are kept apart (§3.2: the statement is hand-edited, with no hash) | frontmatter changes only through operations carrying the session key; bodies are hand-edited or set one section at a time (`task.section`) |
| **session-stamped** (`mode = "stamped"`) | batons, pause records | a session key on creation; expiry after two sessions; housekeeping converts the expired ones |

**Not record kinds:** criteria (they live in a criteria doc, plus test annotations such as `@pytest.mark.criterion`,
and the trace guards read them in place; `.feature` files are not read; `criterion.new` and `criterion.set` write one
row in place, §6.2); ledger
entries (one file written only through `session.*` under the lock, receipts checked by G-W6;
append-only by rule, with no `body_sha`); the charter, contract, residual-risk register,
runbooks and evidence docs (prose, checked by the doc guards); verification state (owned by the gate's run
ledger, G-V1). The banner is prose, but the engine stamps its key and guards its write (§5.5).

**Every kind round-trips unknown frontmatter keys,** as OKF asks (§9.3), so a key a human adds
by hand survives the next tool write.

**`aliases`** (every kind) lists a record's earlier ids from before an import (§11.4); `show`, `why`,
`find`, `link` and `supersede` resolve one to its record and say so, and G-D2 refuses one that
reads as a series' or a criterion's id, or is another record's alias.

### 8.0.2 Three entry points, one library

| Entry point | For | Notes |
|---|---|---|
| **CLI** | humans, Bash, the gate | `context-engine <noun> <verb>` |
| **MCP server** | agents | a thin wrapper: each MCP tool calls the function its CLI subcommand calls (`python -m context_engine.mcp`) |
| **Housekeeping script** | the session, at its start and before its close (§6.11 tier 0) | `hk run <start\|close>`; no model; actor the caller's, else `process:housekeep` |

**The MCP server is local and per session; nothing has to be run by hand.** It uses the
**stdio** transport: Claude Code starts it as a child process when a session opens in the repo,
from the engine's own interpreter (never the target repo's environment), and ends it with the
session. There are no ports, and each concurrent session gets its own process.
- **Set-up is the plugin, once per clone or at user scope:** the Claude Code plugin brings the server (§11.2),
  started with the repo's own pinned engine, and one restart after `claude plugin install` is the
  only restart needed. The CLI is the fallback and carries every operation. Only where the plugin
  cannot be installed, register by hand, local scope: `claude mcp add --scope local
  context-engine -- <interpreter> -m context_engine.mcp`, stored in the user's `~/.claude.json`
  for that project (never beside the plugin; a repo that did both runs `claude mcp remove
  context-engine --scope local`). The interpreter path is machine-specific, so it never goes into a committed
  file. A committed `.mcp.json` may name it through `${VAR}`, which Claude Code expands only from
  the environment it was started in: an `env` block in `.claude/settings.local.json` does not
  reach it.
- **Missing tools call for a set-up step, not a stop.** Claude Code starts MCP servers only at
  launch, so a session that finds the tools missing runs every operation through the CLI for the
  rest of the session (same functions, nothing lost) and asks the owner to install the plugin and
  restart Claude Code once. Until a tool call reaches the engine, orient shows an `MCP
  server not seen: the plugin is recommended` part: the first call writes `mcp-seen` in the lockfile's
  directory, which is never tracked. Fallback text: `manual-mode.md` § When the MCP tools are
  missing.
- **A server process is not a framework session.** The process lives as long as the Claude Code
  process, and a `/clear` may leave it running. So a session begins with an explicit
  `session.start`, never with the process start; the server remembers the key and actor from
  it.
- **Subagents share the parent's server process,** so the actor is recorded per call, not per
  process: a tool may pass its own `session` and `actor`, so a subagent names itself, and its
  `agent` (its lane), which is per call and never remembered; housekeeping calls are told
  apart chiefly by the `hk_` prefix.
- **The server's working directory is the directory Claude Code started in**, so the engine
  takes the repo root from its cwd.

**Design rules for the MCP surface; the goal is to save context, not convenience:**
1. **Edits are operations, not text replacement:** set a field, append a comment, replace one
   named section. No read-modify-write.
2. **Every write returns one line:** what changed and the new state.
3. **Every read returns a slice:** one-line rows, one section, or the newest N log entries,
   each with a hard size cap (`read_max_bytes`) and a pointer to the rest.
4. **Every refusal names its remedy** (§8.0); it reaches the agent as a tool error.

**Names:** the dotted names in this document (`session.start`, `record.new`, `hk.expire_batons`)
are the library operations. The CLI spells them `context-engine <noun> <verb>` (`session start`,
`task list`, `record new`), and MCP tool names use underscores (`session_start`, `task_close`,
`hk_expire_batons`), which agents see as `mcp__plugin_context-engine_engine__<tool>` through the plugin, or
`mcp__context-engine__<tool>` where the server was registered by hand.

| Group | Tools |
|---|---|
| Session | `session.start(follows, continues)` (a link back to a closed session, §5.5 rule 1); `session.close(summary, owed, rows, guards, asked, pushed, ci, banner, seen, housekeeping, settled)` (a usual close gives the first two and the engine writes the rest, §6.3 item 2; it runs `hk run close` first unless `housekeeping` is false, and sets the banner only when given `banner` with the `seen` hash, §6.3; `settled` names the owner's messages with nothing more to record); `session.pause(rows, deferred)`; `session.abandon(key, force, stale)` (another session's stale stub, §7.1); `session.tasks(ids)` (the tasks the owner asked for, §6.2 item 7); `session.touch` (a live session that only reads resets its staleness, §7.1) |
| Orientation | `orient()`: the §6.1 read in one capped response; `routes()`: where each component lives; `coverage()`: each component, procedure, guard and operation of this text with its build status (G-D12); `site.build(outdir)`: the records as a static HTML site in a new or empty directory outside the tracked tree, never stored (§6.5; CI publishes it) |
| Batons and pauses | `baton.add`, `baton.done`, `pause.open`, `pause.resume` (§5.4) |
| Banner | `banner.show`; `banner.set(text, seen)` (§5.5) |
| Tasks | `list(state, pri, label)`, `show(id, section, head)`, `find(text, head)` (the board items most like a text, §5.2), `new` (with `not_dup`, §5.2), `import(path, kind)`, `set`, `promote`, `dep`, `comment`, `touch`, `close(msg, body)`, `reopen`, `section(id, name, text)` |
| The owner's messages | `msg.list(id, unscreened)`: those of this conversation not yet recorded or settled, one of them whole, or the unscreened ones whole; `msg.screen(ids, omit, quote)`: what to leave out of one and its quotes. `record.new`, `record.amend`, `ask.answer` and `task.new` then take it as `msg` (§6.2) |
| Owner questions | `ask.new`, `ask.raised`, `ask.later`, `ask.comment`, `ask.answer`, `ask.decide` (§5.3) |
| Ids | `id.reserve(kind, count)`: holds the next ids of a board or append-only kind's series for the session, before a batch of records that cite each other is written; each is then written with `task.new`, `ask.new` or `record.new` `id` (P3, G-D2) |
| Intent and record | `record.new(kind, ...)`, `record.amend`, `record.stamp`, `record.correct`, `record.waive` (for every append-only kind), `record.migrate` (rewrites a key whose OKF shape changed, §8.3 G-D14); `record.retire`, `record.confirm` (stories, §3.2); `decision.supersede`, `.accept`, `.unaccept`, `.set`, `.link`, `.unlink`, `.relink`, `.find`, `.show`, `.index` (the listing, a read), `.import`; `why(target)` (§6.5) |
| Criteria | `criterion.new(text, source, status, under, id)`: one row appended to the criteria table under the heading `under`; `criterion.set(id, status, text, source, claimed_by)`: cells of one row rewritten in place, `claimed_by` naming which claiming file the row holds. Every other byte of the doc is unchanged; `tested` or `manual` is refused unless G-T2 finds a claim, and a source G-T6 would fail is refused (§3.3, §6.2 step 3) |
| Checks | `lint(working)`: failures only, each with its remedy; `working` runs only the working-state guards (CLI `lint [--working]`); `plan.check(path)`: each path and `file::symbol` a plan cites that does not resolve, by G-D3's rules, read before its build (§6.6, the build ladder; CLI `plan check <path>`, exit 1 when any fails or the plan cites nothing) |
| Register | `register.show(engine)`: the residual-risk register, or with `engine` the installed engine's own; `register.retire(id, why, into)`: an entry retired in place, or merged into a live one, never deleted (§7.4) |
| Docs | `doc.freeze(path, note)`: a FROZEN line above a doc's liveness line, or, in a doc that declares none, after its title, else first after its frontmatter, else as its first line (§6.7, §7.2); `doc.archive(path, to, why, lines)`: a whole doc or file into an archive directory with its redirect row, or the lines named pruned into it (§7.3) |
| Adoption | `init(prefix, dry_run, merge_settings, skip_settings, keep_transcripts)`: writes the kit into the repo (§6.9); `upgrade(dry_run, pin)`: what an upgrade will ask, read-only; CLI only, from a clone of the new engine (§8.0) |
| Commits | `commit(paths, message, sweep)`: the session's own commit by path, with its op log lines HEAD lacks (every line with `sweep`) and the files they name; refuses when lint fails on a path it carries; runs no gate (§5.5 rule 4) |
| Gate | `gate.status(require)`: each gate scope's content id and whether a green run covers it (§8.5 G-V1); the run itself is CLI only (`gate run`, `gate wait`), out of the MCP's scope |
| **Housekeeping (`hk_`)** | `hk.run(phase, check, anyway)` (CLI `hk run <start\|close>`: each phase's tier-0 operations in order, §6.11; `anyway` runs a plan bigger than `[housekeeping] max_writes`, on the owner's word, G-W10); `hk.expire_batons` (CLI `baton expire`); `hk.close(id, commit, ledger, scan)` (CLI `hk close`; checks the `Closes:` trailer in git, §6.11); `hk.stamp_asked` (CLI `hk stamp`: `last_asked` from the ids `asked` receipts open with); `hk.reconcile(commits, text)` (CLI `hk reconcile`: the `kind: foreign` ledger entry for the foreign commits, §6.10); `hk.comment(id, text, commit, scan, since)` (CLI `hk comment`: a commit becomes a dated comment on the task its title leads with, §6.11); not built: `hk.ratchet` (no ratcheting floor exists until G-V2's; it waits on the board as its own item, with G-V2's floors) |

The `hk_` set has its own prefix so a housekeeping agent's allowlist can name only those tools
(§6.11).

**Out of scope for the MCP:** `.feature` files and code; gate runs; the upgrade's dry run; prose documents (beyond the
FROZEN line `doc.freeze` adds and the move `doc.archive` makes); and every
judgement: the session makes it by calling an operation, the tool never makes it.

### 8.0.3 Trial before adoption

Following §5.2's adopt-by-trial rule, a repo adopts the engine only after a trial against its
hand-run procedures. **Pre-registered rubric:** context spent on session start and clean close
against the same procedures done by hand (the counts a close writes are the measure, §7.1), plus
collisions or lost records across two concurrent sessions. The hand-run baseline is an evidence doc
measured before the trial starts.

### 8.1 Intent guards
- **G-I1:** every charter goal has at least one story; every story names at least one goal,
  and only goals of the charter. Retired stories are history and are not read. Where `[guards] task_goals` names the
  task kind, every open task also names at least one charter goal (§5.2); setting it without `charter` is red. Each
  goal id
  leads exactly one row, always written in the standard form (P3). Where the charter has
  frontmatter, its `charter_status` is `confirmed` or `unconfirmed` and its OKF `status`, where
  set, is `draft`, `stable` or `deprecated` (§9.3.1); orient asks the owner to review an
  `unconfirmed` charter at every session start (§11.4).
- **G-I2:** every story that is not retired has an actor, a date and a status from the
  vocabulary, and `unconfirmed` requires `actor: agent (reconstructed from …)`. Every retired
  story was retired by a logged `record.retire` and is still `retired` with `status: deprecated`;
  only a retired story is deprecated or has `superseded_by`, and each id in a story's
  `superseded_by` or `supersedes` is a story. Every reconstruction that is `live` or
  `unspecified` was confirmed by a logged `record.confirm`, and none it confirmed is
  `unconfirmed` again. `record.new` of a story refuses what G-I2 and G-I1 would fail, by the same
  checks. Not checked: a hand edit between `live` and `unspecified` (the op log records which
  keys changed, not their values), a hand-rewritten `actor`, a retired story's later frontmatter
  (history), that the retirement's or confirmation's amendment is still there, that `supersedes`
  mirrors `superseded_by`, and an op log line written by hand (trusted, as G-W7 trusts it).
  Where the owner's words are kept apart (§3.2): a words record has an actor of `owner` or `human:<id>` and a `status`
  that is unset or `stable`, and no `ruled_by`; no hand edit since a logged retirement stopped owner words counting (§3.2 lists what is not seen); a story is
  `agent (<who>)`, has no `body_sha`, cites in `words` only words records or decisions, and, when `live` or
  `unspecified` and not invented, at least one record holding the owner's words; `invented` states an idea; no
  confirmation is read.
- **G-I3:** a ruling made on the owner's delegation is not stamped as the owner's. Every
  current decision with `ruled_by` names someone other than `owner`, has an `actor` that is not
  `owner` or `human:<id>` alone (both matched in any case), and holds the owner's delegating words
  above a `## Ruling` section that holds the ruling, neither part empty; a decision without
  `ruled_by` has no `## Ruling` section. `record.new` and `ask.answer` refuse what G-I3 would fail,
  by the same check, except while `[guards] off` names G-I3, which switches off the lint and
  these refusals together. Not checked: a delegated ruling recorded with neither `ruled_by` nor
  `## Ruling` (it reads as the owner's own; only the transcript can tell, so it is the recorder's
  duty at the write, §6.5), whether the words above `## Ruling` are the owner's, whether `ruled_by`
  names who really ruled, a text written by hand with a `## Amendments` line of its own (at rest
  it reads as a real amendment; the writes refuse one whatever `[guards] off` names, §6.5), and a
  superseded decision (history). Off while `[working] decision` is unset.
- **G-I4:** no two current decisions share a title. Titles are compared with case and
  runs of whitespace ignored, and each decision after the first of a shared title, in id order,
  fails, naming the earlier ones; a superseded decision is history and is not read. A decision
  recorded to replace another shares its title until `decision.supersede` runs, so the check is
  lint's, not the write's. Not checked: titles that differ in a word or in punctuation (a
  paraphrase), and two current decisions that conflict in meaning under different titles (no
  semantic check). Off while `[working] decision` is unset.

The correctness chain's guards (G-I1, G-I2, G-T1, G-T2, G-T6) read what config names: `[guards]
charter`, `stories` (the story kind) and `tests`, the claim pattern `[guards] claim` (one group,
the criterion id), and the criteria file. A guard is off while a source it needs is unset, but a
half-set pair is red, as G-D12's is: `charter` without `stories`, or `tests` without a criteria
file, would otherwise switch a guard off under a clean lint. A set path that does not exist is red, and so is a source that yields nothing (no goal row, no
criterion row, no claim), so a reworded table or a claim pattern that does not fit the repo's
test syntax cannot pass by finding nothing. So is a row of a goal or criteria table that is not
led by an id (`G 3`, `**C-4**`), so one reworded row cannot pass unread either. An id in the
stored files is read as written (P3): `C-05` and `ADR-0007` resolve. A cell may hold a GFM-escaped `\|`.

### 8.2 Trace and existence guards
- **G-T1:** every `live` story has a criterion that is not retired, or is `unspecified` and an
  open board item names it. Which item specifies it is judgement; the guard counts any mention. A `live` story with
  `invented` set, where the owner's words are kept apart, needs no criterion (§3.2).
- **G-T2:** every `tested` or `manual` criterion is claimed by a test or driver, every
  annotation resolves, and every status is from the vocabulary (§3.3).
- **G-T3 (existence, against code):** every file, `file::symbol` and route named in the
  **normative** text of a story, criterion, NFR doc or residual-risk register entry exists in the code; history
  notes (`*HISTORY —*`, blockquotes) are exempt. The lint reads the docs `[guards] existence`
  lists, and the names in backticks there, and the `code:` links of every current decision, by
  the rule `decision.link` applies (a file inside the repo, written with `/`, and each dotted part
  of a non-empty symbol; a link whose code moved is moved with `decision.relink`, never by hand; a REJECTED decision is
  checked too, and its link to removed code is taken out with `decision.unlink`); HTTP routes are not
  checked.
- **G-T4:** structural-claim anchors resolve and their body hashes match the pins; re-pinning
  is an explicit, reviewed act. Added when the spec first makes a structural claim (§11.2).
- **G-T5 (mutation per criterion):** runs as a scheduled routine, or as the one slow background
  job, keyed on the hash, with results in a tracked evidence doc; it does not apply to formal
  theorems, where G-T4 substitutes. It mechanises the by-hand sabotage of P20, which stays its
  fallback (`sabotage.md`). Added when a test is found to miss what it claims (§11.2).
- **G-T6:** every criterion's `from` names a story or decision, and each resolves to a record.
  A criterion's actor is its source's (§3.3), so resolving the source is the whole check.
- **G-T7:** every `deviates` criterion references a deviation-register entry; every `retired`
  one references a decision. The `deviates` half comes with the deviation register (§3.5). The
  `retired` half applies from the first retired criterion, and is kept by hand until a guard checks it.
- **G-T8:** every `manual` criterion is named by an open board item, the task to automate its
  driver (§3.3, P19); `criterion new` and `criterion set` refuse `manual` on the same test. The
  guard counts any mention. It reads the criteria file and the board, and is off while either is
  unset.

### 8.3 Doc guards
- **G-D1:** per-component caps (lines, bytes, line width), set in config with provenance:
  `max_lines`, `max_bytes` and `max_width` on a `[[routes]]` entry, applied to the routed file
  or to each `.md` under a routed directory. Table rows are exempt from the width cap. The
  remedy for a line or byte cap names where text cut to fit goes (a rule to the contract or a
  runbook, a ruling to a decision, owed work to a task, what has gone stale to the archive, the
  ledger or an evidence doc) and says to delete it only once it has landed there, so a full doc
  does not lose rules. Not checked: whether cut text did land anywhere. A headroom warning
  (`context-engine lint --headroom`) names a routed doc at or over 95% of its route's
  `max_lines` or `max_bytes`, with the same remedy and its share rounded down (a doc under its
  cap never reads 100%); it never fails lint, never refuses a write, and is off with G-D1.
- **G-D2:** ids are unique within their series and never reused; a new id is allocated after
  scanning open and closed items, above every id the op log shows reserved (`id.reserve`). In the
  stored files, no two files carry one id, and the op log never shows an id created twice. Nor does a current record,
  the orientation note or a doc `[guards] links` lists hold an unfilled id such as `DEC-<NEW>` outside code.
- **G-D3:** every link and `file::symbol` resolves, case-exact. The lint reads the docs
  `[guards] links` lists, and checks relative links with their `#anchor`s and backticked
  `file::symbol` spans; a bare file name resolves to any file of that name that git does not
  ignore (outside a git work tree, any file outside `build/` and `dist/`), and a record no longer
  current (`status: deprecated`) is history and is skipped. In a board item the `## Log` is not
  read (it is never edited), and a `file::symbol` followed by ` (new)` is one the item will create;
  `task new` and `task section` refuse, where `links` reads the item, a `file::symbol` they add
  that would fail. In the docs `[guards] paths` lists,
  every backticked file name or repo path (G-T3's shape) resolves too, from the root or the
  doc's directory. Not checked: backticked paths in a doc not listed there. Syntax cannot tell a
  pointer from an example (a runbook's `docs/invariants.md` is an adopter's file), so only docs
  that cite no example or other repo's paths are listed. A bare name not at the repo root that
  matches files whose texts differ (line endings ignored) is red: which one is meant is a
  guess. Byte-equal copies, such as the kit's runbooks beside the repo's, are one text and pass,
  and so does a name in a `paths` doc whose own directory holds a file of that name. A file
  deleted but not staged, which git still lists, counts as gone, as it will once committed.
  A current record's prose cites only ids of the configured series that name a record (or an
  alias of one), ids run together (`PRJ-1PRJ-2`) are red, and a `<id> § <heading>` names a section its target has: a `#` heading, a
  paragraph led at column 0 by a bold span opening with a number, a `§` before it allowed
  (`**5. Title.** ...`, `**§5 Title**`), or a top-level ordered item (`5. Title`, where it starts a list or follows a blank line, a heading,
  another item or an indented line), by its text or its number; nothing indented, and no number or bold span
  inside a prose line, is a section. Every such citation on a line is checked, at the write and in an
  editable record; an append-only record at rest is read for the first on each line only, so no upgrade
  turns stamped text red. Inline code, fences,
  blockquotes, history notes and a task's `## Log` are not read. A stamped text is never edited,
  so every operation that writes append-only text refuses such a citation before writing it,
  read as it will stand in the record (an amendment below its entry's prefix, a correction in
  place and in the `corrected:` entry that repeats its anchor), allowing the id being written
  and ids the session reserved; an id of another repo goes in backticks. A text a `record.waive`
  entry of that record signs off is skipped on the lines up to the entry (§6.5). `task.comment`
  and `session.close` refuse an unresolved or run-together id before writing, though lint never
  reads a Log or the ledger.
  Each `supersedes` and `superseded_by` link names a record of the same kind that names this one back, with no
  cycle.
- **G-D4:** every doc declares its liveness (P2) near the top, within a window of lines
  (`liveness_lines`, 10 by default): a frontmatter `liveness:` key (a value that is not a liveness
  word is red), or a line that opens a block (the first, or one after a blank line, a heading or
  the frontmatter) led, after a blockquote's `>` and emphasis, by LIVING, ACTIVE-PLAN or FROZEN,
  or by an archive's `ARCHIVED <date>` (FROZEN, §7.3). The topmost declaration counts; the word
  in passing (mid-line, on a wrapped line, in fenced code) declares nothing. A doc whose opening
  lines this repo may not edit (frozen provenance, the framework's contract, the engine-written
  ledger, a charter signed off by the owner) is given its liveness in config instead, and a doc that declares one
  must agree. History directories hold provenance: each doc there is FROZEN, or ACTIVE-PLAN
  while its item is open. With a board configured, an ACTIVE-PLAN doc names its board item in
  the window, and is red once every item it names there is closed (§6.7: it freezes when its
  item closes; `task.close` refuses to close the last of them until `doc.freeze` has).
  Config: `[guards] liveness` and `history` (paths; both empty is off),
  `liveness_given` (a repo-relative glob to a liveness; one that matches no file is red) and
  `liveness_lines`. A listed path that is missing, and a `liveness` list holding no doc, are red.
  **Freshness** (§9.3), whatever those lists hold: no live item carries a `stale_after`
  that has passed, or one that is not an absolute instant (a timestamp with its offset: our profile, §9.3.1).
  It reads the frontmatter of every record that is not `status: deprecated` and whose `state`,
  where it has one, is not closed, done or expired; the `stale_after` column of a criteria table,
  for a criterion that is not `retired`; and a register entry's `- **stale_after:**` line.
  `record.new`, `task.set` and `decision.set` refuse such a value at write time (empty, not an
  absolute instant, or already passed by the engine's clock), whatever the record's liveness,
  and are off with G-D4. Not checked: whether an item that should carry one does, and a doc that
  is not a record.
- **G-D5:** derivable counts appear only in generated blocks, so a count of things in the tree
  typed in prose is red: a number (a numeral, or a spelled one from three to twenty) directly before a
  counted noun (`[guards] count_nouns`: tests, checks, criteria, stories, tasks, rows and the
  like, plurals only, case-insensitive; an `open`, `closed` or `new` may stand between). A
  number glued on its left to a letter, digit, `.`, `,`, `-`, `§`, `#` or `/` is part of a
  token (`R6`, `1.5`, `§6`, `G-D5`) and is not a count. P5's four forms pass: fenced code and
  frontmatter, a backticked or double-quoted span, a line with a `YYYY-MM-DD` anywhere on it,
  and a doc whose liveness (G-D4's reading) is FROZEN or ACTIVE-PLAN. A bound (`at most 2
  entries`) is a rule's value, not a count, and passes; another rule value or a label (`Step 3
  checks`) goes in backticks. Config: `[guards] numbers`, the LIVING docs to read (empty is off;
  the kit leaves it empty until the repo measures things, §11.2; list each under `liveness`
  too, so its liveness is checked), and `count_nouns`. A listed path that is missing, and a
  list whose docs are all FROZEN or ACTIVE-PLAN, are red. Not checked: a rule value restated in
  prose (`NEXT holds 5`); and a generated block inside a hand-written doc is not told apart from
  the prose around it, so a count inside one is red like a typed one.
- **G-D6:** a repo's own generated indexes match a regeneration **and** are content-complete
  from a configured cutoff id. An index built from record frontmatter needs only the
  regeneration check; the cutoff check remains for indexes still built by parsing prose. The
  engine stores no index (§6.5), so in the engine G-D6 checks nothing: the id stays one
  lint knows, so a `[guards] off` naming it still loads.
- **G-D7:** signal budgets: ⚠ ≤N per file, a bold-caps budget, retired glyphs. A signal stands
  out only if its use is capped. Config: `[guards] signals`, `warn_max`, `bold_caps_max`,
  `retired_glyphs`.
- **G-D8:** the orientation note's banner carries exactly one session key (the stacking check); there is no
  session history in the orientation note; an inline board, if present, starts within the first K lines.
  The lint fails a second banner heading, any other heading carrying a session key, and a
  banner bullet led by a session key; dated facts citing a key inside a sentence pass. Outside the banner, a line that
  names a closed task as next, or an answered owner question as still open, fails too. Not
  checked: the inline-board clause (the board is one file per item).
- **G-D9:** tuned config values carry a provenance note, and spec-example values are refused
  (§8.0). The lint reads every number `context.toml` assigns: its line needs `provenance:
  MEASURED` or `JUDGEMENT`, and `wrong if` (or `wrong as above`); a note citing an example is
  refused.
- **G-D10:** In short: a change or addition to an append-only record that the engine did not itself write and log
  turns lint red, with a few older entries let through. In detail: every append-only record's `body_sha` matches its
  body above `## Amendments`, with
  its logged `corrected:` insertions undone. This turns "append-only" and "owner words are
  verbatim" into refusals. Line endings are normalised before hashing, because a Windows
  checkout may rewrite LF as CRLF. Undoing a logged insertion must find it where its line says,
  and a bracket whose `corrected:` line is gone fails the hash. Each `waived:` entry is in the
  op's shape, waives a guard that can be waived, holds a count the body above it has, and has its
  op line; one failing any of these is red and waives nothing. Each `owner's words (by <who>):` entry
  has its `amend` op line carrying that `speaker`, and each pointer entry its `amend` op line carrying that `see` and no
  text under it; a hand-written lead or pointer is red. On an owner's own decision a `corrected:` or `imported heading
  note:` lead is the op's only where its `correct` or `import` op line (same id, session key and actor, one per entry)
  backs it (an `import` line backs a note only where it says `note: true`, which `decision.import` writes on the line of a
  record it gave a heading note, `note: false` on every other; a line with no `note` key, written before the flag, still
  backs one, so an older import does not go red at an upgrade, and its repo's census of imported owner's decisions is the
  check there); a lead with none, like any other amendment there that has no `amend` op line (same id, session key and actor;
  each op line backs one entry), is red whatever its header says, back-dated, dateless or owner-shaped, and so is an agent's
  one whose op line is dated on or after the date in force: the engine's cutoff (`decisions.AGENT_AMEND_REFUSED_FROM`,
  the date the refusal began), or the later day `[guards] agent_amend_from` names, which a repo upgrading from an engine
  that allowed them sets to the day the new one takes over there. A day before the engine's cutoff is refused; one after
  today is red, and the engine's cutoff applies meanwhile. The date is the op line's, never the header's. Entries logged
  before the date in force stay visible and are not failed, and `record amend` refuses a new one whatever the key says.
  Every `amend` op line with a `sha` (the hash of its entry's text as written) finds an entry of its session, actor and
  hash in the record it names, so an edited or removed amendment is red; a line with no `sha` is not checked. On an
  agent's decision an entry under an `owner` or `human:<id>` header needs its `amend` op line too.
- **G-D11:** each configured OKF bundle directory is conformant: every non-reserved `.md` has
  frontmatter with a `type`; an `index.md` has no frontmatter, except the one directly in a bundle
  directory, which may carry the OKF §8.1 bundle keys (`okf_version`, `title`, `description`, `license`) and
  `x-` keys, and the list shape. That `status` agrees with the record's own state key is
  G-W4. Not checked: an `index.md`'s list shape.
- **G-D12:** coverage: every component (§2's table), procedure (§5.6 and the §6 headings),
  G-id and operation (each backticked `noun.verb` name §8.0.2 gives, file names aside) this
  document names is owned, by a table row of the newest dated coverage map or by a board item,
  open or closed, that names it; an operation the engine registers owns itself, so only an
  unregistered one needs a row or an item. A map row owns only its own table's class, in
  that table's key column (`Component`; `§` beside `Procedure`, or beside `Ritual` in older
  maps; `Guard`; `Operation`). A renamed component still counts under its former name
  (`Invariants`, `Law / NFRs`), and an operation under its tool name (`hk_run`), in a map row or
  a board item alike. Config: `[guards] coverage_spec` and `coverage_maps`
  (a repo-relative glob; the newest by the date and session letters in its file name, ordered
  as session keys). With neither set, the guard is off; with only one set, a missing spec, a
  glob that is absolute or climbs out with `..`, no matching map, or an undated one, it is red.
  A class whose extraction yields fewer items than its floor is red, so a reworded heading or
  id format cannot pass by finding nothing; the floors and patterns are the engine's and fit
  this document, so a repo whose spec they do not fit switches G-D12 off. The map is frozen: a
  failure clears with a new dated map or a board item, never an edit. `coverage()` reads the
  same sources and gives each item one build status: built (a guard lint reports, a guard an
  operation enforces at write time, such as G-W8 and G-W10, or an operation the engine
  registers, or a row of the newest map marked `(built)`: an open item naming it is a refinement,
  listed beside it and not counted), deferred or prose-only (the newest map's row says so; an open
  board item does not outrank it, since a mention cannot tell work from an aside), open work (an open board item
  owns it), done (only closed ones do), map only, or unowned. After the totals it lists every item
  not built, deferred or prose-only (open work, map only, unowned). It is generated on demand, never stored, so it cannot
  go stale; a closed item is the board's word that the work is done, not proof of it.
- **G-D13:** a reader-facing doc cites no record id. The README is the page a code host shows a
  stranger: it orients the reader and gives what they need in its own words, and what is built
  and what is next lives on the board and the records site; an id there is a pointer the reader
  cannot follow. In each doc `[guards] reader_docs` lists (each `.md` under a listed directory),
  outside fenced code and frontmatter, an id of a series the repo keeps is red, inline code
  included: a kind's prefix, the criteria rows', the register entries', and the charter's goals
  (`GOAL-n` or `G-n`) while `[guards] charter` is set. Link destinations, reference definitions
  and URLs are not read, since a reader does not see them; a guard id (`G-D1`), a section
  (`§8.0`) and a session key are not record ids. Config: `[guards] reader_docs` (empty is off;
  the kit leaves it empty, since an adopted repo's README may already cite ids). A listed path
  that is missing is red. Not checked: progress or status prose that cites no id (a judgement,
  left to review), and ids of series the repo does not keep.
- **G-D14:** a key OKF defines holds the shape the spec gives it. The engine pins the spec version it follows
  (`okf.py::SPEC_VERSION`, 0.3) and lists the top-level keys that version defines with their shapes
  (`okf.py::DEFINED_KEYS`: strings, paths, lists, mappings, the `stale_after` instant). Red: a `[kinds.*]
  types` entry for such a key whose config type cannot hold the shape (`tags = "str"`), and a record whose
  value for one is of another shape (`generated: claude`); an absent, null, empty value is fine, and a
  scalar or a bare mapping where a list is defined is taken (OKF §11.2). A list-valued `superseded_by`
  (and a `list` config type for it) was read and noticed for one framework release; since 0.7 it
  is red, and `record migrate superseded_by` rewrites it. A bundle directory's own `index.md` that
  declares `okf_version` other than the pinned string (an unquoted `0.3` is a float) is red; a missing one is
  not (OKF §11.2: a reader never rejects a bundle for lacking one). Not checked: the other keys of an
  `index.md` (G-D11's), the charter and other non-record docs, what a path points
  at, and `stale_after`'s value (G-D4's). *Why: a profile that writes a key its spec defines in another
  shape is read wrongly by every other OKF consumer.*
- **G-D15:** no C0 control byte and no DEL (0x00-0x08, 0x0B, 0x0C, 0x0E-0x1F, 0x7F) in a routed doc or a
  record file, read as bytes; TAB, LF and CR are text and bytes 0x80 and up (UTF-8) are never touched. One failure
  per file names the first byte's line, its place in the line and its hex, and how many more; the fix is
  one edit. In a stamped decision or story body whose `body_sha` matches, where no operation removes a byte (a
  `record waive` takes only G-D3, and a byte cannot be quoted as its text), it is a notice, not red, printed by
  every plain `lint` and by orient; every record write refuses a new control byte, so the set never grows. A
  frontmatter, a task, question, baton or pause body, and a doc stay red. Not checked: files outside `[[routes]]`
  and the record directories (a `.md` outside any route and a code file's docstring are read only once routed),
  non-`.md` files under a routed directory, C1 controls (U+0080 to U+009F), and an amendment's bytes (only the
  body above `## Amendments` is hash-pinned). *Why: an invisible byte left by a tool breaks diffs and greps and
  is found by no reader.*
- **Record schema** (reported as `schema`): every record has its kind's required keys, enum
  values and types (`[kinds.*]` in config), and `status` uses only `draft`, `stable` or
  `deprecated` (§9.3.1).
- **G-R1:** every path in the routing table (`[[routes]]` in config) exists; a route marked
  optional is exempt.

### 8.4 Working-state guards
- **G-W1:** the banner's key is ≥ the newest `kind: close` ledger key, or that close says it kept
  this banner (`kept <the banner's key>`: nothing durable changed, §5.1), in its entry's `banner:` receipt
  or, with none there, in the `close.banner` of its op line (§7.1);
  once a session has closed, a banner heading exists. Not checked: that a kept line is still true.
- **G-W2:** at most N consecutive `kind: pause` entries.
- **G-W3:** no baton or pause record older than two sessions: two `close` or `pause` entries
  after the owning session. Housekeeping repairs it.
- **G-W4:** closed ids do not appear on the open board; `state` and the derived OKF `status`
  agree on every task, and the board query reads `state`; no open question carries `answered:`;
  every open question's body states its context, two or more options and a recommendation with
  its reasoning, or says which exemption leaves it without one (§5.3; `ask new` refuses the same
  at write time); a decision is `status: deprecated` exactly when its `decision_status` is
  SUPERSEDED, so a current decision is never hidden as history from the guards that skip
  deprecated records (`record.new` refuses a decision given `status`,
  `decision_status: SUPERSEDED`, `supersedes` or `superseded_by`, whatever `[guards] off` names:
  only `decision.supersede` writes them, with both links); an agent's call that is ACCEPTED is named by a logged
  `accept` line (`decision.accept`, §6.5) and carries `accepted_by`, unless that line predates the key (its
  `fields` lack `accepted_by`); a question is open with no options only when its recommendation is
  `none (needs context)` (§6.5). Not checked: whether a question's parts are any good, a closed question,
  whether whoever ran `decision.accept` reviewed the calls, and whether `covered_by` names an owner record
  (checked at the write).
- **G-W5:** tier caps: NOW = 1 while any task not at HOLD is open (an open owner question alone does not require a NOW item), NEXT ≤ 5, owner questions counted
  apart from other items, each to 5. And each open item's `not_before` (§5.2) is a timestamp with its offset,
  and still to come only on a task at HOLD (time passing never turns it red).
- **G-W6:** ledger receipts are present and well-formed, including `asked:` when a NOW or NEXT
  question exists, and a `guards:` receipt matching `[working] gate_receipt` (by default a gate
  pass count, or a statement that the gate was not run; `''` checks nothing), and a `rows:` line
  that names every id of the newest close's `tasks:` line (the tasks the owner asked for, §6.2
  item 7). The engine checks `asked:` and the named tasks when the entry is written; the lint
  re-checks `guards:`, `rows:` and the named tasks in the stored files. A `red:` or
  `partial:` receipt needs only its first clause; the pattern is read on the text after `whole:`
  or `targeted:`; the tier's truth against the run ledger is checked at the close only.
- **G-W7:** every record kind's tool-owned frontmatter is changed only by the tool; `moved` is
  consistent with the session-stamped op log. The lint checks each board item's `moved`,
  `updated`, `closed` and `last_asked` against the session of the newest logged operation that
  wrote it, or the value that line's `as` records for it (housekeeping's `last_asked` stamp, or
  a `task.import` keeping a legacy board's values, §11.4); a value no operation wrote must predate the log; every log
  line parses; and every record file a log line names is in the tree.
  The values of `state`, `pri` and `deps` are refused at write time; the log does not record
  values, so the lint cannot recheck them.
- **G-W8:** no clean close while an overdue owner question (§5.3) has not been raised this
  session. This repeated reminder is what makes the board the owner's tracker.
- **G-W9:** every `--mechanical` close cites its evidence: a commit whose message carries
  `Closes: <id>`, or a ledger entry naming the item. `hk.close` checks it at write time; the
  lint re-checks it in the stored files: the item's log line from that session cites a commit in
  HEAD's history whose trailers git reads as `Closes: <id>`, or a finished ledger entry whose
  `rows:` names it closed with no reopen since in the log before that line. A cited commit git
  does not know fails in a full clone; a shallow one trusts it, so CI checks out full history
  (`fetch-depth: 0` on `actions/checkout`), or G-W9 trusts, and G-W11 skips, what a shallow
  clone lacks.
- **G-W10:** housekeeping writes per run are **counted and measured** (writes, token counts),
  and the count goes into the run's report: `hk run` ends its reply with the operations it made
  and the op log lines it added (tier 0 calls no model, so it spends no tokens). **No budget by
  default:** change sizes vary by session, so a cap that suits a large session would be
  unreasonably large for most, and a smaller one would most likely be overridden. A repo may
  still configure a cap, `[housekeeping] max_writes`, with provenance (G-D9); a run whose plan
  is over it stops before any write and asks, and the owner may tell it to write anyway
  (`--anyway`). Not checked: a tier-1 agent's token count, which its harness reports for the run
  (Claude Code: the agent's result) and the session puts in its close summary; the engine does
  not see it.
- **G-W11:** no `kind: open` ledger stub older than the engine's window without a matching
  `close`, `pause` or `abandoned` entry. The window is provisionally 3 later sessions, counted
  from the stub's last activity (an owner judgement, not yet measured; a measurement gives it
  provenance, G-D9). The lint names each stale stub's key, its last activity and the count, and
  its remedy asks the owner whether the session is live: a live one runs `session touch` (§7.1),
  and a dead one is abandoned by `session abandon --stale` (§7.1), which housekeeping runs to
  keep it green; the `abandoned` entry carries a `derived digest:` (the commits whose `Session:`
  trailer names it, the ids their `Closes:` trailers name, its op log line count), so a dead
  conversation loses only its prose judgement. Lint runs in every session's gate, so a live
  session past the window that has not touched turns other sessions' gates red: at the same
  moment housekeeping may abandon it, so only its visibility is new. Not checked: a shallow
  clone (CI fetches full history for this reason, G-W9 above), whose cut-off commits could
  make a live session look stale; there it reports nothing.
- **G-W12:** an open NOW item carrying `review` has a design review that passes the promotion
  checks (§5.2). `task promote`, `task set` and `task section` refuse it first, so this catches a
  hand edit.
- **G-W13:** every residual of a closed item carrying `review` is in the register with that task
  in `from:`; every register entry has its four lines; no two entries share an id or a number (§7.4).
- **G-W14:** no banner line names a board item (§5.2: a task or an owner question), a baton or a
  pause record (§5.4) that is not open. Ids are resolved against this repo's own kinds and records,
  so an id of another repo, or of no record, is skipped; decisions and stories cited as provenance
  pass, and so do open items. `banner.set` and `session.close` refuse such a banner before any
  write, and so does a close that would keep one. Not checked: id ranges, aliases,
  a foreign id that matches a local one. `[guards] off` can switch it off.
- **G-W15:** in the paths `[guards] todos` lists, a task-shaped line names an open board item, baton
  or pause record, by id or by an old id (§11.4): in code a marker comment (`TODO`, `FIXME`, `XXX`
  straight after a comment leader); in markdown a marker line, or a list item under a heading that
  names owed work. A line naming only closed items fails. Off while `[guards] todos` is empty. Not
  checked: ignored files, a marker inside a comment's sentence, `- [ ]` boxes, owed work in
  paragraphs or under other headings, and whether the named task is the right one.

### 8.5 Verification-state guards
- **G-V1 (run ledger):** In short: a commit of code needs its own tests, or the whole gate, green on exactly that code
  (`commit` refuses it otherwise, where `[gate] require` names the scope); a push needs the whole gate (§6.8); records
  and prose need only lint and the tests that read them. In detail: every gate run is recorded, in a gitignored run
  ledger, against the
  content id of each **gate scope**: a set of globs over the repo's files, hashed over the files
  it matches. No commit id goes into it, so a commit, a deletion or a rename leaves it where it
  is, and a green run earned before a commit still counts after it. A scope whose id has a green
  run needs no re-run: the code gate runs only when the code changed, and a change outside the
  code scope needs lint and the scope's readers. **Every repo's required scope should leave records and prose out**:
  a docs edit, a task or a close never re-runs the repo's own typecheck, linter or
  whole test suite. A session's own commit of a path in the required
  scope is refused until a green run covers the scope's id (P7). A **targeted run** (`gate run --tests`) of the changed
  code's tests and the readers, on the same id, also lets that commit through when it names every changed
  test file: a task completes on its tests, in minutes; it is held apart from the scope's own
  coverage, so it never stands in for the whole gate, which runs at a batch's end, before every push (CI's run where `[gate.ci]` declares it, else a local whole run), and
  whenever the change outgrows its tests. A close states its tier (§6.3 item 2), a targeted one never
  stands in for the push, and the nag for a whole gate never refuses. **An exclusion fails open** (an
  excluded file can no longer make a green run stale), so it is verified by a guard, never a
  survey alone: a test that reads an excluded path fails unless the scope names it as a
  **reader**. The engine checks its own records (`lint` at rest, and refusals before each write: receipts,
  the gate tier, id shapes), so a repo's own gate does not check them again, and leaves their paths out of
  its code scope and freshness keys; a test that must read them is a reader, never a reason to stale the
  code gate. The readers are a part of their own, keyed on every file: after a hand edit outside
  the scope they alone re-run. A concurrent write voids only the ids it touched. A command may name
  the repo's test interpreter through a placeholder that each clone resolves (`{test-python}`). A gate
  too long for one command is split into **parts** (`[gate.parts]`), each its own command keyed on the
  scope it reads, in place of the readers, and the guard checks each part's tests against that
  part's own scope; each part's run records every scope's id. Parts are separate commands, so separate
  processes may run them at once, but one `gate run` holds the working tree's gate lock (G-V3), so a second run
  there is refused while it goes. A scope is covered when every part
  passed on its files; a part is stale when it has not passed on its own
  scope's files or on the required scope's. Re-running only the stale parts (`gate run --stale`)
  means a close's record writes re-run only the parts that read records; `gate status` reports
  the stale parts (not `orient()`, which runs at every session start and would hash the tree each
  time), and the commit refusal checks coverage, never freshness. A slow part (a fuzz or property
  sweep) is keyed on a scope that holds only the logic it exercises, so a prose or record edit
  never stales it. A green run means "passed
  against these sources", not the environment, so every push runs the whole gate (with parts,
  every part fresh; CI's run where `[gate.ci]` declares it, else the local whole run). A check of the **commit**, not the working tree (CI's job on another platform,
  run in a container on a fresh clone), is a **push check** (`[gate.push]`): it runs on `gate run --push`,
  after the local gate where no green run covers it, and is recorded against the commit it tested and that commit's content id of the `require` scope, held apart from
  the scope ids so it covers no scope; a later commit with the same `require` content is covered by it. `[gate.ci]` names the
  workflow that is the whole gate: its newest completed run on exactly the commit (started by a push or
  by hand, never a pull request's, which tests the merge commit), succeeded, is the whole gate
  (`gate status --require <scope>+push`, `--rev <sha>` for a commit that is not HEAD), and anything else is not green;
  an unreachable CI is unknown, never green; CI is read only where `[gate.ci]` is declared, never inferred from a workflow file, so a
  repo without it keeps the local whole run as its push gate; with it the local whole run is not asked, and `gate run --push` never runs it.
  A gate longer than the caller can wait runs **detached** (`gate run --detach`):
  the caller's job ends at the run's id, the run holds the tree's lock until it ends, and `gate status`
  (or `gate wait`) reads it. A row is written only when a command ends, so a killed or abandoned run
  leaves none and can never read green. How the ids are computed and when a run counts: `docs/engine.md`.
- **G-V2 (floors):** raw totals with zero headroom, raised by an automatic ratchet; floors on
  what a guard's extractor finds keep declared headroom (P7); one dated baseline per suite. The
  raw-total floors come when a suite is found to have shrunk with no commit saying why (§11.2).
- **G-V3:** a lock on gate runs for the same tree (and on a background check pass, if one is built, §6.1).
  One `gate run` at a time per working tree: it holds an OS lock in the run ledger's directory for
  the whole run, every part under the one hold; a second run there is refused at once, naming the
  holder, and never waits (a run lasts minutes); a holder that dies frees the lock. The lock is keyed on
  the working tree; the tree hash keys results. A housekeeping agent
  writes only through the engine's locked operations, and housekeeping (`hk run`) runs every step
  under one hold of the engine lock.
- **G-V4:** exit-code hygiene: no piping through `tail`/`tee`, one phase per command, logs from
  `mktemp`.
- **G-V5 (tests are code):** the scope `[gate] require` names keeps every file under
  `[guards] tests`; a test that reads prose or records goes in the scope's `readers`, never out of
  it, so a commit adding or changing a test always needs a green gate run.
- **G-M1:** the doc and lint tools are pinned by their own tests inside the gate.

---

## 9. Storage, persistence and OKF

### 9.1 What persists

> **If this were lost, would it cost owner attention or a re-measurement?**
> Yes → it persists, tracked. No (it can be regenerated from tracked state) → it is ephemeral.

### 9.2 Tiers

| Tier | What | Persistence | Format |
|---|---|---|---|
| **T0 ephemeral** | context window, `.scratch/`, generated maps (coverage → code) | none | anything |
| **T1 working state** | orientation note, the board *view* and ranking fields (an unverified hazard's among them: it is a board row, §7.4), baton and pause records (one file each) | tracked, replaced or session-stamped; git is the history | our own schemas; baton and pause records are OKF files (`type: Baton`, `type: Pause`) so the engine has one reader |
| **T2 durable knowledge** | charter, stories (incl. PRDs), the owner's words where kept apart, criteria, NFRs, decisions, evidence, residual-risk register, deviations, runbooks, archive, **task records** (open and closed: body, comments and updates, op log, links to decisions) | tracked, append-only / LIVING / FROZEN | **OKF-conformant**, with our stricter profile. Task frontmatter stays **tool-owned**: the tool emits `type: Task` and *maps* its own fields onto OKF keys, rather than an OKF overlay duplicating them |
| **T2′ ledger** | session ledger | tracked, append-only | our own format, with OKF-style date headings |
| **T3 cross-project** | global contract, memory | `~/.claude` | memory files already have OKF's shape: one fact per file, frontmatter with a type, an index file. A redesign is planned (§9.4) |

### 9.3 How OKF is used

OKF v0.3 (https://github.com/open-knowledge-format/open-knowledge-format, `SPEC.md`):

| Our need | OKF feature | Our profile adds |
|---|---|---|
| component type | required `type:` (`Story`, `Words`, `Criterion`, `Decision`, `Evidence`, `Invariant`, `Deviation`, `Runbook`, `Charter`) | — |
| identity | concept id = path minus `.md` | **`id:`** extension: stable series ids that survive moves (P3) |
| routing map / progressive loading | `index.md` per directory | **no listing is stored**: OKF makes `index.md` optional and lets a consumer synthesize one (§9.3.1), so listings are printed on demand (`decision index`, `task list`) and published as a site built by CI (`site build`, §6.5); the component → path mapping lives in `context.toml`, because `index.md`'s shape is fixed (§9.3.1). A bundle directory's own `index.md` holds only bundle metadata (`okf_version`, `title`, `description`; §8.1), and G-D14 ties its `okf_version` to the engine's pin |
| concept changelog | `log.md` | **none is written**: OKF does not require one, and what changed when is already in the op log, per write, and in the decision listing; decisions' `creates/amends/retires` feed the census (§6.5). `log.md` stays reserved, and G-D11 skips it. The session ledger is *not* an OKF `log.md` (§9.3.1) |
| who and when | `generated: {by, at}`; actors `human:<id>` / `<producer>/<version>` | `actor:` in our vocabulary (§6.5); the writing agent (`claude-code/<model>`, the normalized name, §6.5) goes into the op log, per write, and only there: the engine writes no `generated`, so who wrote a record is never kept in two places that can disagree. A hand-written `generated` is round-tripped like any unknown key |
| owner sign-off | `verified:`, by `human:owner` at a time → "human-reviewed" tier | distinct from `criterion_status: tested`. **Not settled:** whether it is one mapping or a list of them is fixed when the first owner endorsement is recorded; until then no operation writes it (`decision.set` refuses it, §6.5) |
| no longer current | `status: deprecated` | **one mapping:** SUPERSEDED decision, `retired` story or criterion, FROZEN archive item, closed task → all carry `status: deprecated`, derived by the engine from the record's own state. `superseded_by` is one path (OKF v0.3 §6): the replacement's file name in the same directory, so a v0.2 and a v0.3 reader resolve it alike; G-D3 checks it. `supersedes` is our own list of ids. A list-valued `superseded_by` is no longer read since framework 0.7: G-D14 fails it |
| freshness | `stale_after:` (the spec defines when a concept is stale; it does not prescribe what a reader does) | **our profile refuses** an expired `stale_after` on a live item, and one that is not an absolute instant: lint G-D4 reads it on a record that is live, in a criteria table's `stale_after` column and on a register entry's `- **stale_after:**` line. Bound to `manual` criteria (re-run the driver by date) and register entries about something external. **Only a timestamp with its offset is taken** (our profile rule, not OKF's): OKF v0.3 reads a bare date as midnight UTC, which is 08:00 here (UTC+8), so the writer states the instant. Extension dates (`decided`, `created`, `date`) are not OKF keys and stay dates |
| provenance | `sources:` with ids, cited as footnotes | evidence docs cite their runs |
| extensions | producers MUST keep unknown keys when they rewrite a file, readers MUST NOT reject them (v0.3 §4.1); `x-` is reserved for producers | `supersedes`, `relaxes`, `retires`, `criterion_status`, `test`, `liveness`, `sign-off`. We do not prefix them with `x-`; G-D14 would notice a clash if the pin moves onto a key of ours |
| attested results (later) | `type: Attested Computation`: a deterministic attester checks a receipt | candidate format for G-V1 run-ledger rows |

**What OKF does not cover:** ranking, owner-question rationing, session-stamped batons and
pause records, writes from several sessions, replace-vs-append discipline, procedures, guards. OKF readers
are deliberately permissive; our profile is strict on top of conformant files.

#### 9.3.1 Constraints from the OKF v0.3 spec

| The spec says | What it means for us |
|---|---|
| **`status` is a defined lifecycle key: `draft` \| `stable` \| `deprecated`; absent means `stable`** (§5.4). `deprecated` = "kept for links and history; no longer current" | Our own states must not go into `status`. Tasks carry **`state: open \| closed`** (an extension key); the engine derives `status`: absent while open, `deprecated` once closed. Decisions use `decision_status`, stories `story_status`, the charter `charter_status` (`confirmed`, or `unconfirmed` for an agent's reconstruction until the owner reviews it, §11.4). G-W4 checks the two keys agree for board items and decisions (a decision is `status: deprecated` exactly when it is SUPERSEDED), and G-I2 for stories; G-I1 checks the charter's `charter_status` is from its vocabulary and its `status`, where set, is OKF's, and orient asks the owner about an `unconfirmed` charter. |
| **Concept id = the file's path minus `.md`** (§2) | Closing in place (§5.2) and never renaming a file on retitle keep record ids stable as OKF ids. The `id:` extension stays, for series ids that survive a migration. |
| **A `.md` without a `type` is no concept** (§3.2; §11) | **A bundle is a chosen set of directories, not the repo root;** otherwise README, CLAUDE.md and HANDOFF would all need frontmatter. Our G-D11 is stricter than the spec: non-record files inside a bundle directory need a `type` too (e.g. `type: Readme`), and the engine filters on `type` rather than excluding files by name. |
| **`index.md` and `log.md` are reserved at every level; `index.md` has no frontmatter, except the bundle root's, which may carry `okf_version`, `title`, `description`, `license` (§8.1), and a fixed list shape** (§3.1, §8, §8.1) | The component → path mapping lives in `context.toml` (§8.0); the engine writes no `index.md` listing (§6.5). Each bundle directory of this repo has an `index.md` of bundle metadata and one link; G-D11 allows those keys, and G-D14 ties `okf_version` to the pin. |
| **`log.md` headings must be `YYYY-MM-DD`** (§9) | Session keys like `2026-10-07c` cannot be log headings, so the ledger is not an OKF `log.md` (§7.1). |
| **Actors: `<producer>/<version>`, `human:<id>`, `process:<id>`** (§7); trust tiers key off the `human:` prefix (§5.3) | Agent writes carry `claude-code/<model>` (the normalized name, §6.5); the housekeeping script carries the caller's actor, or `process:housekeep` where none is given; owner sign-off is `verified` by `human:<id>`. |
| **`stale_after` is a date or a timestamp; a bare date means midnight UTC** (§5, §5.5) | Our profile takes only a timestamp with its offset (G-D4), because a bare date is 08:00 here (UTC+8) and the writer should state the instant. Baton expiry counts sessions, so it is an extension key; `stale_after` may serve as a time backstop. |
| **Producers MAY add keys; a producer MUST keep the unknown keys of a file it rewrites; consumers MUST NOT reject them** (§4.1, §11) | The engine round-trips unknown keys (§8.0.1). |
| **Both link forms are valid: a path from the file's own directory, or bundle-relative with a leading `/`** (§6, §6.2) | Our links resolve from the file's directory, with no leading `/`. `superseded_by` is a bare file name in the same directory, so both v0.2 and v0.3 readers resolve it alike; G-D3 checks it. |

### 9.4 Later

All derived and disposable; the files stay the source of truth:
- vector search over T2 and T3;
- a source graph: the code symbol graph, plus OKF links, plus the generated coverage map, for
  impact analysis;
- a memory architecture for T3, including the path-case split in memory directories.

---

## 10. Layout for a **new** repo

Existing repos map the components onto their own files instead of moving them (§11.4). `context-engine init` (§6.9) writes the entries
marked `*` that the repo does not have yet; the rest are added when needed (§11.2).

```
AGENTS.md                  # workflow conventions (how agents work), read first
CLAUDE.md                * # product contract: the kit block (framework: <version>, imports docs/framework/contract.md), mandates, gate, traps; push-hold line on top
HANDOFF.md               * # orientation note: banner (one key), next session
context.toml             * # framework config: guards, routes (component → path), record kinds, caps (+ provenance)
.gitignore               * # the repo's own; init creates it, or appends `.context-engine/` to it when it does not ignore that yet
.gitattributes           * # the repo's own; init creates it, or appends `<op log> merge=union` to it when it does not give the op log that yet
.mcp.json                  # optional, not committed by default: the plugin brings the server; a hand `claude mcp add --scope local` is only the fallback (§8.0.2)
docs/
  charter.md             *
  framework/contract.md  * # the framework's rules, imported by CLAUDE.md; replaced whole on upgrade, never edited here (G-D0)
  law.md                   # optional: the NFR doc (NFRs, data-model law) with invariant → test map
  stories/STORY-n-<slug>.md * # one record per story
  words/SAID-n-<slug>.md     # optional: the owner's messages, verbatim, where kept apart from the stories (§3.2)
  criteria.md            * # the criteria tables
  decisions/DEC-n-<slug>.md * # one record per decision; no index is stored (the listing is printed, and published by CI)
  deviations/              # append-only records (+ optional generated open-gaps view)
  invariants.md            # the residual-risk register (`[working] register`, §7.4)
  runbooks/              * # method: procedures.md (every procedure in order), manual-mode.md (every engine operation by hand, generated from manual-mode/, one file per operation), gate, sabotage, fan-out and release (§7.5), from the kit
  evidence/<id>-<topic>-<date>.md *
  ledger/session-log.md  * # session ledger (one file under the engine lock)
  ledger/ops.jsonl         # engine op log, one JSON line per write
  working/               * # baton (BATON-n) and pause (PAUSE-n) records (§5.4)
  archive/README.md        # redirect table
tasks/                   * # flat; open and closed side by side, `state:` in frontmatter (§5.2)
.context/                * # engine lock; carries its own .gitignore, never tracked
.context-engine/env/        # the engine's pinned, non-editable env, made before init (§6.9 step 2); gitignored, never the repo's own env
.claude/settings.local.json * # machine-local, gitignored (.claude/.gitignore): the SessionStart hook that runs orient
.claude/skills/, .claude/workflows/, .claude/agents/   # project skills, tracked build workflows, agent types; the kit ships the agent types, not the skills, the housekeeping agent or the message screener: those come with the engine's Claude Code plugin (§11.2) or are copied from it
.scratch/                * # throwaway and gitignored: anything only there is lost (carries its own .gitignore)
```

---

## 11. Adoption

### 11.1 Minimum set for a new repo

**Components:**
- charter;
- stories;
- criteria with statuses;
- contract;
- orientation note (banner and next steps; the board itself is one file per item in `tasks/`,
  questions included, read with `task list`);
- batons and pause records;
- decision log with negative results;
- ledger in its own file;
- the scratch rule;
- the fallback runbooks (P16): every procedure in order (`procedures.md`) and every engine operation
  by hand (`manual-mode.md`, and the `manual-mode/` directory it is generated from, a file per
  operation), copied from the kit;
- the method runbooks (§7.5): `gate.md`, `sabotage.md`, `fan-out.md` and `release.md`, copied
  from the kit.

**Procedures:** intake, start/resume, clean close, pause, bootstrap.

**Tooling:** the record engine's CLI, and the tier-0 housekeeping script (§6.11). The MCP server
is not in the minimum set until the §8.0.3 trial reports. The plugin (§6.9, §11.2) brings it and, though
outside the minimum set, is strongly recommended in Claude Code; the CLI stays the fallback.

**The gate** of an adopting repo is its own test command, then `context-engine lint`, from the repo root:
- before a commit of code or tests: that change's own tests, or the whole gate;
- before a push: the whole gate, run locally; where the repo opts in with `[gate.ci]`, CI's run is the whole gate,
  and it is green before the main branch moves (§6.8);
- a commit of only records and prose: lint, and the tests that read those files (the readers);
- the engine's own commits of its writes: none (§5.5 rule 4).

The kit's contract (§6.9) states it; the test command itself is in `CLAUDE.md` § Gate. Where `[gate]` names that
command and the files that count as code (the code scope), `context-engine gate run` records each result, so tests run
again only when the code changed (G-V1): a commit whose code already has a green run needs only lint, and the readers
after a hand edit to a file the scope leaves out. The close says which kind of run covers the code (§6.3 item 2). A repo
without `[gate]` keeps the same cadence by hand.

**Guards:** G-D0, G-D1, G-D2, G-D3, G-D8, G-D10, G-I2, G-T1, G-T2, G-W1, G-W2, G-W4, G-W6.
`context-engine lint` runs every one (plus the record schemas, G-D11, G-R1 and the other built
guards of §8). G-I2, G-T1 and G-T2 read the sources `[guards]` names (§8.1), which the kit leaves
unset because a fresh repo has no goals, stories or tests yet; bootstrap sets them once the
first stories and criteria are recorded (§6.9 step 4), and until then they are checked by hand.

### 11.2 Add when needed

A guard named here that is built and needs no setting of its own already runs from the start (§11.1), and the kit's
`context.toml` already sets `bundles`, `review_triggers` and `register`: for those, the trigger says when the guard
begins to have something to check.

| Trigger | Add |
|---|---|
| a second concurrent session works the board | board size 2 (one file per item) |
| sessions stack updates in the orientation note, or read it for item detail | board size 3 (tree plus CLI), adopted by trial |
| a baton survives two sessions | G-W3 |
| the repo measures things | evidence docs; dated baselines (`gate.md`, §7.5); G-D5 |
| traps accumulate | residual-risk register; G-T3 over it |
| the code deliberately departs from the spec | deviation register; G-T7 |
| "did the gate pass on this tree?" keeps coming up | G-V1 |
| a component hits its cap | archive plus redirect table |
| the spec makes structural claims | G-T4 |
| a suite's total drops and no commit says why | G-V2 floors |
| a behaviour breaks while the test of its `tested` criterion stays green | G-T5 mutation |
| cross-cutting NFRs or data law | NFR doc with an invariant → test map |
| parallel building | build-round protocol (§6.6), tracked workflows |
| sessions spend context reading files in order to edit them | the engine's MCP server (§8.0.2), after the §8.0.3 trial, through the plugin (below), not a hand `claude mcp add` |
| housekeeping needs judgement from reading, not just fixed rules (commits that name a task other than by leading with its id → task comments) | tier-1 housekeeping agents restricted to `hk_` tools (§6.11); G-W9, G-W10 |
| `session.start` stubs are in use | G-W11 |
| a task is above the design-review threshold (§5.2) | `review_triggers` and `register` in `[working]`; G-W12, G-W13 |
| a bundle directory is declared OKF | G-D11 |
| the harness is Claude Code (strongly recommended, §6.9): sessions otherwise skip a procedure's steps, and the hook and MCP set-up is per machine | the engine's Claude Code plugin: a skill per procedure but session start, each pointing at its runbook section, the `SessionStart` hook, the end-of-turn hooks that commit waiting owner words and decisions (§5.5 rule 4) and the MCP server, each run with the repo's own pinned engine (kit README § Claude Code plugin) |
| subagents start with tools only the top-level session uses (a remote-control bridge's, for one), or that their role never uses | the plugin's default subagent type and its `PreToolUse` hook, and its role types (§6.6, kit README § Claude Code plugin) |

### 11.4 Migration (existing repos)

- **Charters are reconstructed by an agent and brought to the human for review**, from what
  exists (a project brief, mandates in the contract, goal-shaped decisions). Tagged
  `charter_status: unconfirmed` until reviewed, and orient asks the owner about it at every
  session start (§9.3.1).
- **Map, don't move.** The routing map in `context.toml` maps each component onto the repo's
  existing files. Existing ids are not renumbered: they take the framework's form at import,
  keeping each number where there is one (`D-27` becomes number 27 of the decision series, `Q8`
  becomes `ASK-8`; an
  unnumbered board row such as `1h` gets a new task id), and each old id stays in the record's
  `aliases`, which the engine resolves (`why`, `task show`, `decision show`, link targets) and
  G-D2 keeps unique. The id map is saved as an evidence doc; history, commit messages and code
  comments keep the old ids.
- **`init` on an existing repo** writes only what is missing: it skips every file that exists,
  appends the kit block to an existing `CLAUDE.md` only when no kit block (of any version)
  is there, and keeps an existing `context.toml` once it loads. Then edit `context.toml` in
  place: each kind's `dir` and each route's `path` point at what the repo already has, each
  kind's `prefix` is the framework's form (a task prefix of the repo's own; P3), and the skeletons `init` wrote for components the
  repo keeps elsewhere are deleted rather than routed. A re-run of `init` writes only what that
  edited config points at. Lint (G-R1 and the schemas) shows what still disagrees.
- **Enable guards incrementally.** A guard is on, or off through `[guards] off`; there is no warning stage. List there
  each guard the repo cannot pass yet, with a comment saying why and the date it is to come on.
- **Back-filled stories are reconstructions, never the owner's words:**
  `actor: agent (reconstructed from D-n / PRD § / commit …)`, `story_status: unconfirmed`. The
  owner confirms them through **one batched digest question**, not one question per story, and
  each confirmed story is moved on by `record.confirm` with the owner's words from that answer
  (§3.2); where the owner's words are kept apart, record that answer as a words record, add its id to the story's
  `words` and set `story_status: live` by hand instead. A story the repo had already retired by hand is red under G-I2
  until `record.retire --by owner`
  retires it, with the owner's words from that same batched answer (§3.2).
- Adopt structural changes (board size, ledger rotation) **by trial**, with a single
  revertible cutover commit.
- **Closed-task directories may migrate:** `tasks/closed/*` moves into the flat `tasks/` once
  the schema carries `state` and every moved file has `state: closed`. "Map, don't move" gives way
  here because one place is cleaner, and the cost is bounded because the store can find a task
  by id when its path is wrong.
- **Single-file decision logs migrate to records the same way, by trial:** `decision.import`
  (§6.5) on a copy and a branch first, every number kept and every old id an alias, so `D-n §k`
  citations still resolve; the old file is retired with a line pointing at the records in the
  import's commit, so nobody appends to it by hand; anchor links into it break and get a
  redirect table. Until then the old file is read as it is.
- **A legacy board migrates by `task.import`** (a JSON Lines file of id, fields and body, all or
  nothing): every id is kept as `decision.import` keeps them, every `moved`, `updated`, `closed`
  and `last_asked` value is kept and recorded on the import's op line (`as`), so G-W7 checks the
  file against it and a later hand edit is still red, and nothing is defaulted. A value the schema
  does not take (a plain date in a session-key field) is refused, never converted: it is kept in a
  key of the repo's own. `as` is written only by the import, so `task.new --id` cannot pass a chosen
  `moved` off as history.
- **One task list.** Every task recorded or remembered anywhere (the handoff note, task files, notes,
  the harness's memory, scratch plans, an issue tracker, code comments) is filed on the board and
  cleared from its source, in the session that imports the board. A code comment may stay, at the
  agent's discretion, if it names its task's id. A kept engine feedback file is not such a list: its
  entries go to the engine's issues (§6.12), not to the board. G-W15 checks the paths the repo
  lists. A file the records replace is retired: living references to it are repointed, then it is
  archived (§7.3), or frozen and routed as history.

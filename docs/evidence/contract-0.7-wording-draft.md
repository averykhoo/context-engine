# Framework 0.7 contract: wording draft (CE-330 plan step 6)

FROZEN 2026-12-23 (session 2026-12-22d): CE-330 closed; below, the plan as it stood

ACTIVE-PLAN: wording draft for the owner to read before integration (CE-330 step 7)

Drafted 2026-12-18 by claude-code/opus-5.5 (session 2026-12-18a, a reading agent of the coordinator),
from `docs/evidence/contract-0.7-plan-2026-12-11.md` (§1 rows 1-13, §3 option E, §4), the 0.6 contract
(`docs/framework/contract.md`, byte-equal to `src/context_engine/kit/contract.md`), and
`docs/evidence/ce306-contract-gate-0.7-2026-12-10.md`. Owner rulings applied: DEC-435 and DEC-443 (the
close states its gate tier; the whole gate is nagged for, never forced, and kept for every push), DEC-436
(reasons in a separate `contract-why.md`, the contract stays terse), DEC-447 (bump now). Agent text
throughout: nothing here is owner words. Nothing tracked was edited; no gate was run (CPU constraint).

How to read it: § 1 gives each row's OLD text, quoted from the 0.6 contract with its line breaks, and
its NEW text, in contract order, with the net line change. § 2 is the 0.7 contract's rule list (option
E: a bold lead and a portable cite on every rule), counted as CE-331's `tests/test_contract_why.py`
counts rules. § 3 says what the 0.7 integration changes in CE-331's `contract-why.md` and drafts, in
that file's own section format, every section a NEW or CHANGED rule needs. § 4 is the whole proposed
0.7 text, and § 4.1 its measurements. § 5 lists the other files that must change in the same commits.
`## Calls for the owner` closes it.

Conventions: a cite goes right after the bold lead, as 0.6's `**Who decides** (FRAMEWORK P8):` does (plan
§3 said "ends with"; Call 11). A principle is cited `FRAMEWORK Pn`, a section `§n` (the preamble says
`§` means FRAMEWORK); a cited section states the rule, or § 5 lists the FRAMEWORK sentence it needs. No `CE-`/`DEC-`/`US-`/`AC-`/`INV-` id appears in any proposed contract sentence
(`tests/test_kit.py::LEAK`, checked in § 4.1); ids appear only in this doc and in the § 3 drafts, which
are not shipped. Paragraphs a row changes are reflowed at 99 columns (Call 6); untouched ones keep
0.6's breaks.

## 1. Rows 1-13: old and new, in contract order

Contract order: preamble (option E), § Environment (rows 2, 1, 3), § Gate (rows 4, 5, 5b), § Procedures
(row 6), § Rules (rows 7, 8, 10, 11, 9, 13, 12), then the lead-only edits. Line numbers are 0.6's.

### 0. Preamble: where the reasons are (option E, plan §3)

OLD (lines 12-13):

```
(`context-engine task list`). Where each component lives is `[[routes]]` in `context.toml`
(`context-engine routes`); the record kinds and their schemas are `[kinds.*]` there too.
```

NEW:

```
(`context-engine task list`). Where each component lives is `[[routes]]` in `context.toml`
(`context-engine routes`); the record kinds and their schemas are `[kinds.*]` there too. Each
rule's bold lead keys its reasons in the engine repo's `contract-why.md`, beside FRAMEWORK.md.
```

Lines: +1. Line 10, with the asserted phrase "where they narrow or override a rule here, `CLAUDE.md`
wins", stays 0.6's byte for byte: the preamble is no rule (§ 2), so it takes no lead or cite (fix round
2 dropped the "(§6.9)" round 1 had added there, and with it half of Call 15).

### Row 2 (CE-305, DEC-324): the committed actor may be narrowed

OLD (lines 17-20):

```
- **The engine runs from its own environment and is never installed into this repo's.**
  `<engine-python>` below is that environment's interpreter. `context-engine` means
  `<engine-python> -m context_engine`, run from this repo's root, with `CE_ACTOR=<harness>/<model>`
  and `CE_SESSION=<key>` set in every command (shell state does not persist between tool calls).
```

NEW:

```
- **The engine runs from its own environment and is never installed into this repo's** (§6.9).
  `<engine-python>` below is that environment's interpreter. `context-engine` means
  `<engine-python> -m context_engine`, run from this repo's root, with `CE_ACTOR=<harness>/<model>`
  and `CE_SESSION=<key>` set in every command (shell state does not persist between tool calls).
  A record commits the actor by its normalized name (§6.5); `CLAUDE.md` may narrow it further.
```

Lines: +1 (plan: +1). "May narrow it further" is DEC-324's last clause (ASK-37 option D; "to a role"
is left out to keep one line). FRAMEWORK §6.5 describes the normalized name but not the narrowing
(Call 8).

### Row 1 (CE-280): the plugin is strongly recommended, the CLI the fallback

OLD (lines 21-29):

```
- **The MCP server is optional** (FRAMEWORK §11.1: not in the minimum set until the §8.0.3 trial
  reports); the CLI carries every operation. Where it is registered, it carries the same
  operations as `mcp__context-engine__<group>_<verb>` tools, and Claude Code starts it per
  session over stdio; nothing is run by hand. Call `session_start(actor=...)` first: the server
  remembers the key and actor.
- **To register it, once per machine:** `claude mcp add --scope local context-engine --
  <engine-python> -m context_engine.mcp` (stored in `~/.claude.json` for this project, never
  committed: the path is machine-specific), then ask the owner to restart Claude Code. Until the
  restart, use the CLI (same functions, nothing lost).
```

NEW:

```
- **The plugin is strongly recommended** (§6.9; kit README § Claude Code plugin): it brings the
  `SessionStart` hook below (it stays quiet beside `init`'s), the default subagent type and the MCP
  server (`mcp__plugin_context-engine_engine__<group>_<verb>`; call `session_start(actor=...)`
  first); add no `claude mcp add` server beside it. Without it, the CLI carries every operation.
```

Lines: -5 (plan: -6; the new bullet is 4 lines). The hand registration goes (DEC-395: "isn't the mcp obsoleted by the plugin? In
which case we don't need the line about it any longer"); its by-hand steps stay in the kit README
(§ Claude Code plugin, "Without the plugin, by hand", and § 1). The plan also put "or the plugin brings
it" into § Procedures' Session start sentence; this draft does not, since
`tests/test_kit.py::test_the_contract_pins_the_framework_and_starts_a_session_alone` asserts the exact
phrase "a `SessionStart` hook (`context-engine init` writes it to `.claude/settings.local.json`) prints
`context-engine orient`"; the plugin bullet's "the `SessionStart` hook below" carries it (Call 3). The
engine half (orient's "MCP server not seen" reminder, init's next step, DEC-258..263) is code, not here.
The cite is §6.9, the section that names the plugin beside `init`'s hook and whose step 2 is where an
adopter sets up; neither §6.9 nor §11.2 (which lists the plugin under "Add when needed") says
"strongly recommended" today, so § 5 gives §6.9, §11.1 and §11.2 the sentence in row 1's commit (Call 15).

### Row 3 (CE-223): multi-line text through a file

OLD: none (new bullet, after the plugin bullet).

NEW:

```
- **Multi-line text goes through a file** (§6.2): write a commit message, owner words or a body
  with a file tool and pass the file (`-F`, `--file`, `--body-file`), never a here-string; pick the
  shell first.
```

Lines: +3 (plan: +2). The flags exist (`cli.py`: `commit -F/--message-file`, `--file` on the
owner-words ops, `--body-file` on `task new`, `task close` and `ask new`); all three are named, since a
body takes a different flag from owner words (Call 14). The runbook half is in `docs/runbooks/manual-mode.md` § context-engine
commit ("pick the shell first, then write for that shell").

### Rows 4, 5 and 5b: § Gate (CE-306/DEC-428/DEC-430, CE-222/DEC-412, DEC-435/DEC-443; CE-207/P19)

The whole § Gate paragraph is reflowed, since three rows land in it. It stays one paragraph, so one
rule under one lead, "The gate", as CE-331's scaffold already has it (one `## Gate` section); the rows
add sentences, each with its cite inline, not rules (Call 18).

OLD (lines 33-49):

```
This repo's own test command, as `CLAUDE.md` § Gate names it, then `context-engine lint`, from
the repo root. Run it before every commit that touches code or tests, and before every push. A
commit of only records and prose (a task, a story, a decision, a doc) needs `context-engine lint`
and, where the scope names readers, the readers, never the test command. The engine's own
commits of its writes run no gate before them, and `context-engine commit` does not run it either,
so run the gate first where the commit carries code or tests. **The code gate runs only when the code
changed** (FRAMEWORK §8.5 G-V1): where `[gate]` in `context.toml` names the test command and a
code scope, run it as `context-engine gate run`, which records its result against the scope's
content id. Before a commit, `context-engine gate status --require <scope>` says whether
anything but `context-engine lint` is left to run; after a hand edit to a file the scope leaves
out, `--require <scope>+readers` also checks the tests that read such files (`context-engine
gate run --readers` re-runs just them). `context-engine commit` refuses a code path until the
scope is green. Every push runs the whole gate. Lint covers the record schemas, append-only bodies, bundles, the working state, the
routes and this contract; it fails on a hand edit to a stamped record or to this file, a broken
record or a dead route. How to run it so its result is true, and the test baselines:
`docs/runbooks/gate.md`. No guard is believed until it has been seen to fail (FRAMEWORK P7):
`docs/runbooks/sabotage.md`.
```

NEW:

```
**The gate** (§11.1) is this repo's own test command, as `CLAUDE.md` § Gate names it, then
`context-engine lint`, from the repo root. Before every commit that touches code or tests, that
change's own tests run green, or the whole gate (§8.5 G-V1). The whole gate runs at a batch's end,
before every push, and whenever the change has outgrown its tests; between pushes it is nagged for,
never forced. A commit of only records and prose (a task, a story, a decision, a doc) needs
`context-engine lint` and, where the scope names readers, the readers, never the test command.
Neither the engine's own commits of its writes nor `context-engine commit` runs the gate. **The
code gate runs only when the code changed** (§8.5 G-V1): where `[gate]` in `context.toml` names the
test command and a code scope, run it as `context-engine gate run`, which records its result
against the scope's content id, and a change's own tests as `gate run --tests <its tests>`, which
runs the readers too; where `[gate] require` names that scope, `commit` refuses a code path until a
whole run, or a `--tests` run naming each changed test file, is green on the scope's current id.
After a hand edit to a file the scope leaves out, `gate status --require <scope>+readers` checks
the tests that read such files (`gate run --readers` re-runs just them). Every push runs the whole
gate (§6.8): a `--tests` run never makes a push green. A green gate is the whole release decision
(FRAMEWORK P19): a check only a human runs is a board item to automate, never an accepted residual.
Lint covers the record schemas, append-only bodies, bundles, the working state, the routes and this
contract; it fails on a hand edit to a stamped record or to this file, a broken record or a dead
route. How to run it so its result is true, and the test baselines: `docs/runbooks/gate.md`. No
guard is believed until it has been seen to fail (FRAMEWORK P20): `docs/runbooks/sabotage.md`.
```

Lines: +3 for the three rows (plan: +2 for row 4, +2 for row 5).

- **Lead.** "The gate" is added, cited §11.1, whose paragraph opens "The gate of an adopting repo is its
  own test command followed by `context-engine lint`" (round 1 cited P7, which is about guards and caps,
  not the gate; § 5 rewords §11.1's opening to match, since it now says what 0.6 said).
- **Row 4.** "Run it before every commit that touches code or tests, and before every push" becomes the
  own-tests sentence and the whole-gate cadence. Both hold with or without `[gate]` (gate.md's cadence
  row, DEC-412). The `--tests` route and `commit`'s refusal sit after the "where `[gate]` ... names ...
  a code scope" sentence, and the refusal is conditioned on `[gate] require`, as
  `gate.py::check_commit` returns at once without it (the kit template ships `require = ""`). Against
  the CE-306 evidence wording: "(the clean close)" after "the end of a batch" is dropped, since DEC-435 has the close state its tier instead (row 6);
  "between pushes it is nagged for, never forced" is DEC-443's; "at a batch's end, before every push,
  and whenever the change has outgrown its tests" follows FRAMEWORK §8.5 G-V1's own words, so the two
  homes agree. `commit`'s refusal now names the `--tests` route (as `gate.py::check_commit` does since
  CE-306). The 0.6 sentence "Before a commit, `context-engine gate status --require <scope>` says whether
  anything but `context-engine lint` is left to run" is dropped, its `+readers` clause kept: with the
  targeted route, a red `--require <scope>` no longer means a commit is blocked, and gate.md § The scoped
  gate keeps the full rule (Call 9). "So run the gate first where the commit carries code or tests" is
  folded into the own-tests sentence. CE-222's contract part (DEC-412: a quick check per commit, the
  full gate per batch and per push) is this same cadence.
- **Row 5.** CE-207's suggested sentence, verbatim, cited FRAMEWORK P19.
- **Row 5b (not a plan row).** The sabotage sentence's cite moves from P7 to P20: P7 now says "Sabotage
  what a guard protects and watch it go red before believing it (P20)", so P20 is the rule's home (Call 5).
- **Emphasis.** Only 0.6's "**The code gate runs only when the code changed**" stays bold inside the
  paragraph; its cite takes the `§n` form. Round 1's four mid-paragraph bold spans ("A commit needs its
  own tests green", "Every push runs the whole gate", "A green gate is the whole release decision", "No
  guard is believed ...") are dropped: under the scaffold's model they were never leads, and a bold
  span a reader takes for a why key that has no section misleads.

### Row 6 (ASK-73, ruled by DEC-435 and DEC-443): the close states its gate tier

OLD (lines 69-74):

```
**Close eagerly.** As soon as every task the owner asked for is done, run the clean close
(procedures § Clean close) in that same turn, before the final reply. Never ask whether to close,
and never leave the session open waiting for instructions: what is left for the owner (an answer,
a check, a push) goes in the close's digest. Stay open only when the owner says so. More work
asked for after the close starts a new session, with `session start --follows <key>` when it
fixes what the closed session left.
```

NEW:

```
**Close eagerly** (§6.3). As soon as every task the owner asked for is done, run the clean close
(procedures § Clean close) in that same turn, before the final reply. Never ask whether to close,
and never leave the session open waiting for instructions: what is left for the owner (an answer, a
check, a push) goes in the close's digest. Stay open only when the owner says so. The close does
not wait for the whole gate: where `[gate] require` is set, it states its gate tier (`whole`,
`targeted`, `red`, `partial` or `not run`), and a red or partial close records what it owes. More
work asked for after the close starts a new session, with `session start --follows <key>` when it
fixes what the closed session left.
```

Lines: +2 (plan: +0..2). DEC-435 (the close states its tier; the whole gate is the push's), DEC-443
(never forced: row 4's "nagged for, never forced"). All five tiers are listed, as `ledger.py::TIERS`,
FRAMEWORK §6.3 item 2 and gate.md do; `not run` is a docs-only close's tier. The tier is stated "where
`[gate] require` is set", FRAMEWORK §6.3 item 2's own condition (and `ops.py`'s session close): a repo
on the kit's template (`require = ""`) states a pass count or "not run", as before. "Records
what it owes" stands for procedures § Clean close step 2's Still owed line and `whole gate` baton,
without naming the mechanism in the contract.

### Row 7 (CE-228): the size floor in the coordinator rule

OLD (lines 94-96):

```
- each task, even a lone one, goes to its own subagent through ultracode; that agent owns the
  task end to end, can persist (not `Explore`), and pushes the work down again, to its own
  subagents or a workflow;
```

NEW (CE-228's suggested bullet, verbatim):

```
- each task, even a lone one, goes to its own subagent through ultracode, unless its edits are
  under the size floor (§6.6); that agent owns the task end to end, can persist (not `Explore`),
  and pushes the work down again, to its own subagents or a workflow;
```

Lines: 0 (plan: +1). AC-33: FRAMEWORK §6.6's `**The coordinator:**` paragraph takes the same three lines
in the same commit (§ 5; checked in § 4.1).

### Row 8 (CE-262): the default subagent type

OLD: none. A new bullet heading the list after the coordinator paragraph (after its blank line, so
AC-33's paragraph match is untouched), before `**Who decides**`.

NEW:

```
- **Every subagent starts as a type without the tools only the top level uses** (§6.6), at every
  depth: the plugin's `context-engine:worker`, which its hooks pick; without the plugin, name one.
```

Lines: +2 (plan: +3). CE-262's sentence, shortened: its workflow example
(`agent(prompt, { agentType: 'context-engine:worker' })`) is left out, since the plugin's Workflow hook
refuses an untyped `agent()` call with that fix in its message, and a session without the plugin has
the kit README.

### Row 10 (CE-229): triage before raising

OLD: none. A new bullet right after `**Who decides**`.

NEW:

```
- **Triage before raising** (§5.3): a question the owner's recorded intent settles (a goal, a live
  story, an owner's decision; not the principles alone) is decided PROVISIONAL with the arbiter's
  agreement, one cheap to undo that leaves the direction unchanged is decided anyway, and only the
  rest reaches the owner, with context and a recommendation.
```

Lines: +4 (plan: +3). CE-229's suggested line, with FRAMEWORK §5.3 item 2's "leaving the direction unchanged" (P8) and DEC-336's clarifying clause folded in ("not the
principles alone": CE-229's log, FRAMEWORK §5.3 item 1 admits the principles while `ask decide` needs
one owner record). `ask decide` is not named; procedures § Session start step 3 names it. FRAMEWORK §5.3
item 1 should take the same clause (Call 4). Its own bullet, not a fourth sentence of Who decides, so it
has its own bold lead and why section. "With the arbiter's agreement" is §5.3 item 1's: if the arbiter
finds the question not derivable, or picks another option, it goes to the owner (fix round 2; round 1's
"opinion" read as consult-then-decide-anyway).

### Row 11 (CE-302, DEC-389/390/394): who reviews a PROVISIONAL call

OLD (lines 116-120):

```
- **Decision status** (FRAMEWORK §6.5): a decision in the owner's own words is born ACCEPTED,
  since it awaits nothing. An agent's call stays PROVISIONAL until the owner has reviewed it; then
  `context-engine decision accept <ids>` (ids and ranges, `D-4..9`, in one call) marks it
  ACCEPTED. Never accept by hand or with `decision set`. BUILT is for a decision a task carried
  out.
```

NEW:

```
- **Decision status** (§6.5): a decision in the owner's own words is born ACCEPTED, since it awaits
  nothing. An agent's call stays PROVISIONAL until it is reviewed, by the arbiter under §6.5's list
  or by the owner; then `context-engine decision accept <ids>` (ids and ranges, `D-4..9`, in one
  call) marks it ACCEPTED and names who accepted it. Never accept by hand or with `decision set`.
  BUILT is for a decision a task carried out.
```

Lines: 0 (plan: 0). The kit README's wording (CE-237) is the model; "names who accepted it" is the
CE-302 trap's "names the reviewer's acceptance apart from the owner's". A reviewer's `--covered-by` /
`--gap` flags stay in the refusal's remedy and the README. The cite takes the `§6.5` form, since the
bullet is reflowed anyway.

### Row 9 (CE-296, DEC-411): when in doubt, escalate

OLD: none. The fable bullet's two lines stay verbatim (AC-33); a new bullet follows it.

NEW:

```
- **When in doubt, escalate** (§6.6): a close call, an unclear requirement or a verifier split goes
  up one tier, never to a guess: reading to most, most to one `fable` reader, fable to the owner.
```

Lines: +2 (plan: +2). Its own bullet, not lines 3-4 of the fable bullet: AC-33 compares only that
bullet's first two lines, so either is green, but a separate bullet needs no FRAMEWORK §6.6 edit and has
its own lead. Tier names (reading, most) rather than models, since §6.6's Model choice rule has the
repo's contract name each tier's model; FRAMEWORK's ladder line names `sonnet -> opus -> fable -> owner`
(Call 7). "Unclear" stands for §6.6's "underspecified", to fit two lines.

### Row 13 (CE-214 R30): commit on green

OLD (lines 123-127):

```
- Commit by path, through `context-engine commit <paths> -m "<message>"`, which takes this
  session's op lines still uncommitted, and another session's only where they name a file the
  commit carries, with the records they name (it says which lines it left behind; a plain `git
  commit -o <paths>` only for paths no uncommitted op line names); never `git add -A`, never
  `git stash`: sessions may share the working tree.
```

NEW:

```
- **Commit on a green gate whenever the session changed something** (FRAMEWORK P9), by path,
  through `context-engine commit <paths> -m "<message>"`, which takes this session's op lines still
  uncommitted, and another session's only where they name a file the commit carries, with the
  records they name (it says which lines it left behind; a plain `git commit -o <paths>` only for
  paths no uncommitted op line names); never `git add -A`, never `git stash`: sessions may share
  the working tree.
```

Lines: +1 (plan: +1). "A green gate" for a code commit is § Gate's own-tests run (row 4), so no new
term. No FRAMEWORK section states this rule today (Call 13).

### Row 12 (CE-301, DEC-417/DEC-431): the release-tag exception

OLD (lines 134-136):

```
- Push (§6.8): gate before every push; push only with permission; a push the owner asks for comes after the clean close and carries its commit; a background CI watcher for
  every push, keyed on the commit hash; the push is not done until the watcher reports; the
  watcher only watches. A release also follows `docs/runbooks/release.md`.
```

NEW:

```
- **Push** (§6.8): gate before every push; push only with permission; a push the owner asks for
  comes after the clean close and carries its commit (a release's tag excepted: its own session
  pushes it while open, on an older commit already on `main` and green on CI, never `HEAD`); a
  background CI watcher for every push, keyed on its hash, and the push is not done until it
  reports; the watcher only watches. A release also follows `docs/runbooks/release.md`.
```

Lines: +2 (plan: +1); 0.6's first line was 160 characters wide, so most of the growth is the reflow.
The exception is FRAMEWORK §6.8's ("it may push a tag while open, only on a commit older than the
session, already on `main` and green on CI, never `HEAD`"). "keyed on the commit hash; the push is not
done until the watcher reports" is shortened to "keyed on its hash, and the push is not done until it
reports", same meaning.

### Lead-only edits (option E; 0 lines each, some reflowed)

- `**Session start:**` -> `**Session start** (§6.1):`.
- `Every other procedure (intake, ...), in order, ... is docs/runbooks/procedures.md in this repo; ...`
  -> `**Every other procedure** (FRAMEWORK P16) has its steps in order, ... in
  docs/runbooks/procedures.md in this repo: intake, ..., housekeeping. Every operation by hand is in
  ...` (paragraph reworded so the cite follows the lead, and reflowed: 6 lines, as 0.6). P16 is cited,
  not §7.5, since P16 states all three of its sentences: the two runbooks, the fallback, and that a
  refusal with a sensible remedy is not a failure. "When the engine errors ..." stays unbolded, as in
  0.6: inside the paragraph it would be emphasis, not a lead (§ 2).
- `- An agent commit's message ends in one trailer paragraph: ...` -> `- **An agent commit's message
  ends in one trailer paragraph** (§6.10): ...` (reflowed, 6 lines).
- `- How to delegate, persist, watch and build in rounds (§6.6): ...` -> `- **How to delegate, persist,
  watch and build in rounds** (§6.6): ...`, the whole phrase as the lead, so the cite follows it.
- `- Never hand-edit what an operation owns: ...` -> `- **Never hand-edit what an operation owns**
  (§8.0.1): ...`. §8.0.1's change-mode table is where the rule lives ("frontmatter changes only through
  operations"; `body_sha`); §7 (round 1's cite) has no hand-edit rule.
- `- Never reuse or renumber an id.` -> `- **Never reuse or renumber an id** (FRAMEWORK P3).` The literal in
  `tests/test_working.py::test_an_imported_contract_that_is_not_the_engines_fails_g_d0` changes with it
  (§ 5).

## 2. The 0.7 contract's rules (option E)

A rule is what `tests/test_contract_why.py::rules` (CE-331's scaffold) reads as one: a top-level bullet
or paragraph under a `## ` heading of the contract, with a list set directly under a paragraph counted
as that paragraph's own. Its key is the bold span that opens it, trailing `:` or `.` dropped, and that
key is its `contract-why.md` heading. So the preamble is no rule, and a bold span inside a paragraph is
emphasis, not a lead: 0.6's "where they narrow or override a rule here, `CLAUDE.md` wins", "The code
gate runs only when the code changed" and "a failing hook is silent" stay as emphasis, and § Gate's
other sentences (own tests, every push, P19, P20) are sentences of its one rule, each with its cite
inline. By that count 0.6 has 18 rules (the scaffold's 18 sections), 8 of them with no bold lead.

One row per rule, in contract order. Status: UNCHANGED (0.6 text), LEAD ADDED (0.6 text with a bold
lead or a cite added), CHANGED or NEW (with its § 1 row). The last column names the scaffold section
it maps to (§ 3).

| # | Section | Bold lead (the why heading) | Cite | Status | Scaffold section |
|---|---|---|---|---|---|
| 1 | Environment | The engine runs from its own environment and is never installed into this repo's | §6.9 | CHANGED (row 2; cite added) | same, rewritten |
| 2 | Environment | The plugin is strongly recommended | §6.9 (FRAMEWORK edit, § 5) | NEW (row 1; replaces 2 rules) | replaces "The MCP server is optional" and "To register it, once per machine" |
| 3 | Environment | Multi-line text goes through a file | §6.2 (FRAMEWORK edit, § 5) | NEW (row 3) | new |
| 4 | Gate | The gate | §11.1 | CHANGED (rows 4, 5, 5b; lead added) | "Gate" (derived), rewritten |
| 5 | Procedures | Session start | §6.1 | LEAD ADDED (cite) | same, stub |
| 6 | Procedures | Close eagerly | §6.3 | CHANGED (row 6; cite added) | same, rewritten |
| 7 | Procedures | Every other procedure | FRAMEWORK P16 | LEAD ADDED | "Other procedures" (derived), stub |
| 8 | Rules | Ultracode | none inline (§6.6; AC-33) | UNCHANGED | same, kept whole |
| 9 | Rules | The coordinator | none inline (§6.6; AC-33) | CHANGED (row 7) | same, rewritten |
| 10 | Rules | Every subagent starts as a type without the tools only the top level uses | §6.6 | NEW (row 8) | new |
| 11 | Rules | Who decides | FRAMEWORK P8 | UNCHANGED | same, kept whole |
| 12 | Rules | Triage before raising | §5.3 | NEW (row 10) | new |
| 13 | Rules | Decision status | §6.5 | CHANGED (row 11) | same, rewritten |
| 14 | Rules | Do not use `fable` subagents unless the owner asks for them or they are really necessary | none inline (§6.6; AC-33) | UNCHANGED | same, kept whole |
| 15 | Rules | When in doubt, escalate | §6.6 | NEW (row 9) | new |
| 16 | Rules | Commit on a green gate whenever the session changed something | FRAMEWORK P9 (Call 13) | CHANGED (row 13; lead added) | "Commit by path" (derived), rewritten |
| 17 | Rules | An agent commit's message ends in one trailer paragraph | §6.10 | LEAD ADDED | "Agent commit trailers" (derived), stub |
| 18 | Rules | Push | §6.8 | CHANGED (row 12; lead added) | "Push" (derived), rewritten |
| 19 | Rules | How to delegate, persist, watch and build in rounds | §6.6 | LEAD ADDED | "Delegating, persisting, watching and building in rounds" (derived), stub |
| 20 | Rules | Never hand-edit what an operation owns | §8.0.1 | LEAD ADDED | same (derived), stub |
| 21 | Rules | Never reuse or renumber an id | FRAMEWORK P3 | LEAD ADDED | same (derived), stub |

21 rules: 3 in Environment, 1 in Gate, 3 in Procedures, 14 in Rules. Against 0.6's 18, row 1 drops two
and rows 1, 3, 8, 9 and 10 add five (18 - 2 + 5 = 21); rows 4 and 5 add sentences to § Gate's one rule,
not rules. Every rule now opens with a bold lead, so no section is left `lead: derived`. Every cite
sits right after its lead (Call 11), except the three AC-33 paragraphs, which carry none: FRAMEWORK
§6.6 would have to carry the same bytes, citing itself (Call 2); their why sections give §6.6 and P11.
The coordinator paragraph's seven bullets are its own list, so one rule under its lead.

## 3. The 0.7 `contract-why.md`: what changes in the scaffold, and the new sections

The scaffold is CE-331's `docs/framework/contract-why.md` (ed964d9: 18 sections for 0.6's 18 rules,
its route and G-D1 caps already in `context.toml`) and `tests/test_contract_why.py` (1961c99), which
pairs the two files rule for rule. Each section there is a `##` heading (the rule's bold lead), then
`- **lead:** derived` where the rule has no bold lead, a `- **rule:**` line (the rule's first words as
the contract has them; the test flattens bold and whitespace and checks that the rule's text starts
with them), one `- **known:**` line, the reasons, and a `- **record:**` line. Below, `###` stands for
that `##`, since this doc nests it. Every section here follows that form, and 0.7 needs one per rule
of § 2, in the same order. Of the scaffold's 18, 3 are kept whole, 6 keep their reasons and change
only their heading, `lead:` or `rule:` line (a stub each below), 7 are rewritten, and 2 are dropped
(their reasons go into the plugin's); 5 are new. 18 - 2 + 5 = 21; 12 full sections follow. Agent-drafted: "known" is this drafter's reading of
the records named, not a re-verified incident.

Unchanged, kept whole (their rule's text is 0.6's): the sections headed "Ultracode", "Who decides" and
"Do not use `fable` subagents unless the owner asks for them or they are really necessary".

Dropped: `## The MCP server is optional` and `## To register it, once per machine` (row 1).

### The engine runs from its own environment and is never installed into this repo's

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

### The plugin is strongly recommended

- **rule:** **The plugin is strongly recommended** (§6.9; kit README § Claude Code plugin): it
- **known:** READ; that the CLI loses nothing: REASONED

Set-up done per machine cannot be the minimum set: a fresh machine, a CI runner and a harness with
no MCP all run the framework, and the CLI carries every operation, so a session without the plugin
loses a convenience, never a capability. Registering the MCP server by hand was such a step, and
sessions forgot it or did it twice; orient's reminder about it fired where the plugin's server was
already connected. The plugin brings the hook, the server and the subagent types with the repo's
pinned engine and no machine paths, so one install replaces the hand steps; the owner judged the
hand registration obsolete and kept the CLI as the fallback. A second server beside the plugin's
starts twice; its hook needs no care, since it stays quiet beside the hook `init` writes.

- **record:** DEC-395 (owner: "isn't the mcp obsoleted by the plugin? ... I would call using the
  plugin strongly recommended but I guess it's possible to get by using just the scripts as a
  fallback"); DEC-360, the plugin enabled everywhere; DEC-25 and DEC-155, how setup names the
  server; DEC-258 to DEC-263 and DEC-397, the reminder machinery, back to PROVISIONAL; CE-77,
  CE-261, CE-280 (python-peass feedback 2026-12-11b and 2026-12-12c: "MCP server not seen" while
  the plugin's server was connected); kit README § Claude Code plugin.

### Multi-line text goes through a file

- **rule:** **Multi-line text goes through a file** (§6.2): write a commit message, owner words
- **known:** READ

A quoting form typed in the other shell does not fail: Bash reads a PowerShell here-string as a
literal `@` and a quote, so the command exits 0 and the damage (a commit titled `@`, owner words
with mangled quotes) surfaces later, in history that cannot quietly be rewritten. Writing the text
with a file tool and passing the file takes the shell out of the path; picking the shell first
catches the rest.

- **record:** CE-223; adhoc's layer-2 note (owner paste, 2026-11-10): a PowerShell here-string used
  in Bash gave a commit message of just `@`; `docs/evidence/global-claude-md-audit-2026-11-07e.md`
  (item 5); `docs/runbooks/manual-mode.md` § context-engine commit.

### The gate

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

- **record:** CE-78, the scoped gate; DEC-11, the sabotage mandate; CE-306 (e836a5f) and DEC-430,
  the targeted `--tests` commit route; DEC-428 (owner: "rely on tests for task completion
  otherwise"); DEC-412, a quick check per commit, the full gate per batch and per push; DEC-443,
  nag, never force; DEC-22, DEC-405 and DEC-435, the whole gate is the push's; CE-10, CI as the
  same gate; US-20, CE-194, CE-207 and DEC-310, the P19 sentence; CE-222;
  `docs/evidence/ce306-contract-gate-0.7-2026-12-10.md` (the run times);
  `docs/evidence/ci-divergence-2026-10-13.md`; `docs/runbooks/gate.md`.

### Session start

- **rule:** **Session start** (§6.1): a `SessionStart` hook (`context-engine init` writes it to
- **known:** READ

Kept from the scaffold's `## Session start`: its reasons and `record:` line. Changed: the `rule:`
line (the cite).

### Close eagerly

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

### Every other procedure

- **rule:** **Every other procedure** (FRAMEWORK P16) has its steps in order, each with its
- **known:** READ

Kept from the scaffold's `## Other procedures`: its reasons and `record:` line. Changed: the heading
(the new bold lead), the `rule:` line, and its `lead: derived` line goes.

### The coordinator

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

### Every subagent starts as a type without the tools only the top level uses

- **rule:** **Every subagent starts as a type without the tools only the top level uses** (§6.6)
- **known:** READ

A subagent's tools come from its own type, not its parent's: started on the general type it loads
every tool the top level has, a remote-control bridge's among them, and pays for their definitions
on every call. Measured 2026-11-26: a general-purpose child started at 79,793 first-call tokens, a
worker child at 39,734. The plugin's hooks pick the worker type; without the plugin, the sentence
is all there is.

- **record:** CE-259, the measurement; CE-261, the worker type and hooks; DEC-358 (owner: "It needs
  to be used for sub sub agents recursively too"); CE-262, this line;
  `docs/evidence/agent-startup-context-2026-11-26.md`.

### Triage before raising

- **rule:** **Triage before raising** (§5.3): a question the owner's recorded intent settles (a
- **known:** READ

A question whose answer the records already hold spends the owner's time, the scarcest there is,
and the work waits while it is spent; a question filed as a bare title costs readers far more to
reconstruct. So a question is triaged first: derived from the owner's own records when a second
opinion agrees, decided anyway when cheap to undo, and raised only otherwise, with context and a
recommendation. The principles alone do not ground a derivation: they are the framework's, not the
owner's intent for this repo.

- **record:** US-24; DEC-325 (audio-workspace D-413); CE-217, FRAMEWORK §5.3; DEC-336, what an
  owner-authored source is; DEC-416, every question goes up the ladder first; CE-229, this line;
  audio-workspace's context-engine feedback item 3 (2026-11-06: about 135k tokens per agent to
  rebuild a question's context).

### Decision status

- **rule:** **Decision status** (§6.5): a decision in the owner's own words is born ACCEPTED,
- **known:** READ

A decision made in the owner's words awaits nothing, so it is born ACCEPTED. An agent's call stays
PROVISIONAL until reviewed, so a reader can tell which decisions a reviewer has seen. 0.6 named
only the owner as reviewer, while FRAMEWORK §6.5 and P8 already let the arbiter review most calls
under a fixed list; naming both, and that `decision accept` records who accepted, keeps an
arbiter's acceptance from reading as the owner's. `decision accept` is the only door to ACCEPTED,
because accepting by hand or by `decision set` would leave no record of who reviewed it. BUILT is
for what a task carried out.

- **record:** DEC-187; DEC-342, fable reviews under the three-tier list; DEC-389 and DEC-390, the
  list stands, the contract reworded at its bump; DEC-394; DEC-436, an owner decision born
  ACCEPTED; CE-237, a fable acceptance never reads as the owner's; CE-302, this rewording.

### When in doubt, escalate

- **rule:** **When in doubt, escalate** (§6.6): a close call, an unclear requirement or a verifier
- **known:** READ

An unsure agent that guesses ships a coin flip; one that asks the owner first spends the scarcest
attention on a call a stronger model could settle. One tier up at a time, each step one agent,
keeps the cost bounded and leaves the owner as the arbiter of last resort. Doubt is named (a close
call, an underspecified requirement, a verifier split) so that slowness is not mistaken for it.

- **record:** DEC-411 (owner: "when in doubt escalate is a good rule of thumb; sonnet to opus and
  opus to fable and fable to (for now) me"); DEC-18, fable as one capped reader; DEC-369, the
  tiers; DEC-416; CE-296; `docs/evidence/engine-feedback-2026-12-06.md` § AH3.

### Commit on a green gate whenever the session changed something

- **rule:** **Commit on a green gate whenever the session changed something** (FRAMEWORK P9), by
- **known:** IMPORTED; by path: READ

A green tree left uncommitted is a resume point that a crash, a concurrent session or a reboot
can take away, and once a code commit's gate is its own tests, a commit costs minutes, not an
hour. Several sessions share one working tree: `git add -A` and `git stash` take or hide another
session's work, so a commit takes only the paths the committing session owns, and the op lines
the engine keeps for each session ride in the same commit, so the log and the files agree. The
engine says which lines it left behind so a skipped one is seen.

- **record:** the owner's global `CLAUDE.md` § Not yet in the framework ("a green tree is the
  cheapest resume point"), audited as R30 in `docs/evidence/global-claude-md-audit-2026-11-07e.md`
  § 3; CE-214, move it into the kit; CE-45, commit the op log with every commit; DEC-22.

### An agent commit's message ends in one trailer paragraph

- **rule:** **An agent commit's message ends in one trailer paragraph** (§6.10): `Session: <key>`
- **known:** READ

Kept from the scaffold's `## Agent commit trailers`: its reasons and `record:` line. Changed: the
heading (the new bold lead), the `rule:` line, and its `lead: derived` line goes.

### Push

- **rule:** **Push** (§6.8): gate before every push; push only with permission; a push the owner
- **known:** READ

A push cannot be taken back and publishes to others, so it is the owner's. A red gate pushed is a
red CI run for everyone. The push comes after the clean close so the pushed history carries the
close. A CI watcher keyed on the commit hash is what turns "pushed" into "known good", and it only
watches so that it cannot change what it reports on. A release cannot follow the close-then-push
order: its tag must name a commit already pushed and green on CI, while the release session's own
`HEAD` holds its open stub. So the tag is the one push made while open, on an older commit.

- **record:** DEC-22; US-25; US-18, CI divergence replicated locally; DEC-405, `gate run --push`
  skips a covered local gate; ASK-63 answered by DEC-417
  (`docs/evidence/fable-rulings-ask63-2026-12-08.md`); DEC-431, the contract half held for 0.7;
  CE-301, the runbooks and FRAMEWORK §6.8; `docs/runbooks/release.md`.

### How to delegate, persist, watch and build in rounds

- **rule:** **How to delegate, persist, watch and build in rounds** (§6.6):
- **known:** READ

Kept from the scaffold's `## Delegating, persisting, watching and building in rounds`: its reasons
and `record:` line. Changed: the heading (the new bold lead), the `rule:` line, and its `lead:
derived` line goes.

### Never hand-edit what an operation owns

- **rule:** **Never hand-edit what an operation owns** (§8.0.1): `body_sha`, `type`, `id`, a
- **known:** READ

Kept from the scaffold's `## Never hand-edit what an operation owns`: its reasons and `record:`
line. Changed: the `rule:` line (the cite), and its `lead: derived` line goes.

### Never reuse or renumber an id

- **rule:** **Never reuse or renumber an id** (FRAMEWORK P3).
- **known:** READ

Kept from the scaffold's `## Never reuse or renumber an id`: its reasons and `record:` line.
Changed: the `rule:` line, and its `lead: derived` line goes.

**What else the 0.7 integration changes in the scaffold and its test:**

- **Same commit as the contract text.** `tests/test_contract_why.py::test_every_contract_rule_has_exactly_one_why_section_in_order`
  reads `docs/framework/contract.md`, so every row's commit that adds, drops or re-leads a rule, or
  changes a rule's opening words, carries its why section's change, or that commit's gate is red.
  Row by row: row 1 (plugin, two sections out, one in), row 2 (engine `rule:`), row 3 (new), rows
  4/5/5b (`## Gate` to `## The gate`), row 6 (Close eagerly), row 7 (coordinator, reasons only),
  rows 8, 9 and 10 (new), row 11 (Decision status `rule:`), row 12 (Push), row 13 (Commit by path
  to Commit on a green gate), and the lead-only edits (Session start, Every other procedure, the
  trailer, How to delegate, hand-edit, reuse).
- **The scaffold's preamble** says a rule with no bold lead gets a derived heading and "the 0.7 text
  gives such rules real leads, CE-330"; at 0.7 every rule has a lead, so that sentence becomes
  "every rule leads with bold text, which is the section's heading" (Call 17).
- **The test** needs no change to pass on 0.7. Optional (Call 17): its `lead: derived` branch becomes a
  failure (option E: a bold lead on every rule), sabotaged by dropping one lead in a copy.
- **G-D1 caps** of the `contract-why.md` route (`max_lines = 340`, `max_bytes = 18000`, width 100):
  the assembled 0.7 file's measurements are in § 4.1.

## 4. The whole proposed 0.7 contract

The text between the fences is the proposed `src/context_engine/kit/contract.md` (and its byte-equal
copy `docs/framework/contract.md`), with the version line already at 0.7 (row 16).

````markdown
# The framework contract

framework: 0.7

This repo runs the context-engineering framework (FRAMEWORK.md, in the engine repo at the
pinned ref) through the record engine, `context-engine`. `§` references below are FRAMEWORK
sections. This file is the framework's, imported by `CLAUDE.md`: an upgrade replaces it whole,
and `context-engine lint` (G-D0) fails when it differs from the installed engine's
`kit/contract.md`. This repo's own rules, its gate command among them, live in `CLAUDE.md`,
outside the kit markers; **where they narrow or override a rule here, `CLAUDE.md` wins**, so the
owner changes a rule there, never in this file. What is true now and what is next live in `HANDOFF.md` and on the board
(`context-engine task list`). Where each component lives is `[[routes]]` in `context.toml`
(`context-engine routes`); the record kinds and their schemas are `[kinds.*]` there too. Each
rule's bold lead keys its reasons in the engine repo's `contract-why.md`, beside FRAMEWORK.md.

## Environment

- **The engine runs from its own environment and is never installed into this repo's** (§6.9).
  `<engine-python>` below is that environment's interpreter. `context-engine` means
  `<engine-python> -m context_engine`, run from this repo's root, with `CE_ACTOR=<harness>/<model>`
  and `CE_SESSION=<key>` set in every command (shell state does not persist between tool calls).
  A record commits the actor by its normalized name (§6.5); `CLAUDE.md` may narrow it further.
- **The plugin is strongly recommended** (§6.9; kit README § Claude Code plugin): it brings the
  `SessionStart` hook below (it stays quiet beside `init`'s), the default subagent type and the MCP
  server (`mcp__plugin_context-engine_engine__<group>_<verb>`; call `session_start(actor=...)`
  first); add no `claude mcp add` server beside it. Without it, the CLI carries every operation.
- **Multi-line text goes through a file** (§6.2): write a commit message, owner words or a body
  with a file tool and pass the file (`-F`, `--file`, `--body-file`), never a here-string; pick the
  shell first.

## Gate

**The gate** (§11.1) is this repo's own test command, as `CLAUDE.md` § Gate names it, then
`context-engine lint`, from the repo root. Before every commit that touches code or tests, that
change's own tests run green, or the whole gate (§8.5 G-V1). The whole gate runs at a batch's end,
before every push, and whenever the change has outgrown its tests; between pushes it is nagged for,
never forced. A commit of only records and prose (a task, a story, a decision, a doc) needs
`context-engine lint` and, where the scope names readers, the readers, never the test command.
Neither the engine's own commits of its writes nor `context-engine commit` runs the gate. **The
code gate runs only when the code changed** (§8.5 G-V1): where `[gate]` in `context.toml` names the
test command and a code scope, run it as `context-engine gate run`, which records its result
against the scope's content id, and a change's own tests as `gate run --tests <its tests>`, which
runs the readers too; where `[gate] require` names that scope, `commit` refuses a code path until a
whole run, or a `--tests` run naming each changed test file, is green on the scope's current id.
After a hand edit to a file the scope leaves out, `gate status --require <scope>+readers` checks
the tests that read such files (`gate run --readers` re-runs just them). Every push runs the whole
gate (§6.8): a `--tests` run never makes a push green. A green gate is the whole release decision
(FRAMEWORK P19): a check only a human runs is a board item to automate, never an accepted residual.
Lint covers the record schemas, append-only bodies, bundles, the working state, the routes and this
contract; it fails on a hand edit to a stamped record or to this file, a broken record or a dead
route. How to run it so its result is true, and the test baselines: `docs/runbooks/gate.md`. No
guard is believed until it has been seen to fail (FRAMEWORK P20): `docs/runbooks/sabotage.md`.

## Procedures

**Session start** (§6.1): a `SessionStart` hook (`context-engine init` writes it to
`.claude/settings.local.json`) prints `context-engine orient` into your context at startup,
resume, `/clear` and compaction. It runs without a session key: if you already hold one (after a
resume, `/clear` or compaction), keep it, do not run `session start` again, and do not show your
own key to the owner as another session. Otherwise run `context-engine session start` (it prints
the key; use it as `CE_SESSION`), then work from that orient output, or run `context-engine
orient` if it is not in your context: **a failing hook is silent**, so when it is missing, say so
to the owner. If
orient opens with a `Contract` section, fix that first. The steps' order is
`docs/runbooks/procedures.md` § Session start: after `session start`, the start-of-session
housekeeping (procedures § Housekeeping, at session start); then show the owner the
other open sessions orient lists (or "none"), one line each, so they can say what to stop before
work starts; then do the batons and pause records it lists, before any other work; raise every
question it lists in chat, one line each, then `context-engine ask raised <ids>`; and read the
top item with `context-engine task show <id>`.

**Close eagerly** (§6.3). As soon as every task the owner asked for is done, run the clean close
(procedures § Clean close) in that same turn, before the final reply. Never ask whether to close,
and never leave the session open waiting for instructions: what is left for the owner (an answer, a
check, a push) goes in the close's digest. Stay open only when the owner says so. The close does
not wait for the whole gate: where `[gate] require` is set, it states its gate tier (`whole`,
`targeted`, `red`, `partial` or `not run`), and a red or partial close records what it owes. More
work asked for after the close starts a new session, with `session start --follows <key>` when it
fixes what the closed session left.

**Every other procedure** (FRAMEWORK P16) has its steps in order, each with its engine command and
its by-hand step, in `docs/runbooks/procedures.md` in this repo: intake, clean close, pause,
resume, push and CI, reconciling foreign commits, housekeeping. Every operation by hand is in
`docs/runbooks/manual-mode.md`. When the engine errors or refuses something it should allow, do
that step by hand from those runbooks, then report the engine bug. A refusal with a sensible remedy
is not an error: follow the remedy.

## Rules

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

- **Every subagent starts as a type without the tools only the top level uses** (§6.6), at every
  depth: the plugin's `context-engine:worker`, which its hooks pick; without the plugin, name one.
- **Who decides** (FRAMEWORK P8): a call that is cheap to undo, in time and tokens, is the
  agent's, recorded PROVISIONAL with its own actor and flagged in the close digest, not raised as
  a question. A local commit or a record write is cheap to undo; a push, a release, a published
  tag, deleting untracked files, owner words and anything outside the repo are not, and stay the
  owner's. A call the owner delegates ("you decide") is still the call of whoever made it:
  recorded with `ruled_by`, apart from the owner's words, never as `actor: owner`, and
  PROVISIONAL like any agent's call (FRAMEWORK §6.5).
- **Triage before raising** (§5.3): a question the owner's recorded intent settles (a goal, a live
  story, an owner's decision; not the principles alone) is decided PROVISIONAL with the arbiter's
  agreement, one cheap to undo that leaves the direction unchanged is decided anyway, and only the
  rest reaches the owner, with context and a recommendation.
- **Decision status** (§6.5): a decision in the owner's own words is born ACCEPTED, since it awaits
  nothing. An agent's call stays PROVISIONAL until it is reviewed, by the arbiter under §6.5's list
  or by the owner; then `context-engine decision accept <ids>` (ids and ranges, `D-4..9`, in one
  call) marks it ACCEPTED and names who accepted it. Never accept by hand or with `decision set`.
  BUILT is for a decision a task carried out.
- **Do not use `fable` subagents unless the owner asks for them or they are really necessary.**
  Never fan out with fable: it wastes tokens.
- **When in doubt, escalate** (§6.6): a close call, an unclear requirement or a verifier split goes
  up one tier, never to a guess: reading to most, most to one `fable` reader, fable to the owner.
- **Commit on a green gate whenever the session changed something** (FRAMEWORK P9), by path,
  through `context-engine commit <paths> -m "<message>"`, which takes this session's op lines still
  uncommitted, and another session's only where they name a file the commit carries, with the
  records they name (it says which lines it left behind; a plain `git commit -o <paths>` only for
  paths no uncommitted op line names); never `git add -A`, never `git stash`: sessions may share
  the working tree.
- **An agent commit's message ends in one trailer paragraph** (§6.10): `Session: <key>` with every
  other trailer (`Co-Authored-By:`, and `Closes:` where FRAMEWORK §6.10 puts it), no blank line
  among them and nothing after. Git reads trailers only from the last paragraph, so a `Session:`
  line anywhere else leaves the commit foreign. `context-engine commit` adds `Session:` and
  `Co-Authored-By:` there, as every engine commit does; the template is in
  `docs/runbooks/manual-mode.md` § context-engine commit.
- **Push** (§6.8): gate before every push; push only with permission; a push the owner asks for
  comes after the clean close and carries its commit (a release's tag excepted: its own session
  pushes it while open, on an older commit already on `main` and green on CI, never `HEAD`); a
  background CI watcher for every push, keyed on its hash, and the push is not done until it
  reports; the watcher only watches. A release also follows `docs/runbooks/release.md`.
- **How to delegate, persist, watch and build in rounds** (§6.6): `docs/runbooks/fan-out.md`.
- **Never hand-edit what an operation owns** (§8.0.1): `body_sha`, `type`, `id`, a board item's
  `state`, `status`, `pri`, `deps`, `moved`, `updated`; a story's or decision's text above
  `## Amendments`.
- **Never reuse or renumber an id** (FRAMEWORK P3).
````

### 4.1 Measurements (2026-12-18, against HEAD b1d83ce; recomputed in fix round 2)

Measured by `.scratch/2026-12-18a/ce330/fix2/check.py` (throwaway, not committed) on the fenced text
above and on this doc's § 2 and § 3, with the engine's interpreter run `-I`; each line is a printed
result, exit 0. No pytest and no gate were run (CPU constraint); the test logic below is the tests' own
functions or regexes, copied or `exec`'d from the test files, run on these texts.

- **Lines:** 157, against 0.6's 141: **+16** (plan: about +12, to ~153; Call 1). Bytes 12,036 against
  10,237. By section: preamble 14 -> 15, Environment 16 -> 15, Gate 20 -> 23, Procedures 32 -> 34,
  Rules 59 -> 70. Of 0.6's 141 lines, 77 survive byte-for-byte; the rest are reflowed or changed.
- **Width:** at most 119 (0.6: 171); only line 11 passes 100, a 0.6 line left as it was (line 10 is
  0.6's again, 96 wide).
- **Leak:** `tests/test_kit.py::LEAK`'s pattern, copied exactly (`[\\/]` included), finds nothing.
- **AC-33** (`tests/test_kit.py::test_the_kit_contract_carries_framework_6_6_verbatim`'s logic, with
  its `_paragraph`): with FRAMEWORK §6.6's coordinator bullet changed as row 7 says, all three slices
  (`**Ultracode**`, `**The coordinator:**`, the fable bullet's first two lines) are substrings of the
  text; against today's FRAMEWORK the coordinator slice is not, so row 7 and its §6.6 edit are one commit.
- **Session-start asserts**
  (`tests/test_kit.py::test_the_contract_pins_the_framework_and_starts_a_session_alone`): all six
  phrases are present in the flattened text; `framework:` reads `0.7`; no `<this repo`.
- **G-D0 negative test** (`tests/test_working.py::test_an_imported_contract_that_is_not_the_engines_fails_g_d0`):
  two of its literals become no-ops on the 0.7 text and the cases would fail: `"Never reuse or renumber an
  id."` (no longer in the text: the lead moves the period) and `t.replace("framework: 0.6", "framework:
  0.7")` (the text already says 0.7); change both (§ 5).
- **§ 1 blocks:** each of the 9 OLD blocks is in the 0.6 contract and each of the 13 NEW blocks is in the
  text above.
- **Rules and why sections** (`tests/test_contract_why.py`'s own `rules`, `why_sections`, `_pair`,
  `KNOWN_RE`, `CITE_RE` and `PATH_RE`, `exec`'d from the file): the text has 21 rules (0.6: 18), and
  § 2's 21 leads equal their keys, in order. The 0.7 `contract-why.md` assembled as § 3 says (the
  scaffold's 3 whole sections, its 6 stubbed ones with § 3's `rule:` line and no `lead:` line, § 3's 12
  full sections) pairs with the text with no complaint (`_pair` returns `[]`; on 0.6 and the scaffold
  it also returns `[]`), every section has one valid `known:` and a `record:` line, and every id and
  path it cites exists. The assembled file is 350 lines and 20,695 bytes, widest line 100: over the
  route's `max_lines = 340` and `max_bytes = 18000` (§ 5, Call 19).

## 5. What must change in the same commits

- **Version mechanics first (plan row 16):** `framework: 0.7` in both contract copies, CLAUDE.md, the kit
  block markers and bootloader, `__version__`, the 0.6 test literals; then one commit per row.
- **Every row's commit carries its `contract-why.md` change** (§ 3): `tests/test_contract_why.py` pairs
  `docs/framework/contract.md` with it rule for rule, so a row that adds, drops or re-leads a rule, or
  changes its opening words, is red without it. The route and test exist (CE-331: ed964d9, 1961c99);
  nothing about them is new. Their changes: the sections per § 3; the scaffold's preamble sentence on
  derived headings (Call 17); the route's G-D1 caps raised with a new MEASURED provenance, e.g.
  `max_lines = 440` and `max_bytes = 26000` for the 350 lines and 20.7 KB of § 4.1 plus about a quarter
  (Call 19); optionally the test's `lead: derived` branch turned into a failure (Call 17).
- **Row 1, FRAMEWORK §6.9, §11.1, §11.2:** no section says the plugin is strongly recommended today.
  §6.9 step 2 ("Setup registers the MCP server (§8.0.2) here, once per machine, and orient names the
  step") becomes: setup installs the engine's Claude Code plugin where the harness is Claude Code
  (strongly recommended: it brings the hook, the server and the subagent types), and registers the
  server by hand only without it. §11.1's Tooling line adds that the plugin, though outside the
  minimum set, is strongly recommended (§6.9). §11.2's plugin row leaves "Add when needed" (Call 15).
- **Row 3, FRAMEWORK §6.2:** item 1 gains "multi-line text (owner words, a body, a commit message) goes
  through a file, never a here-string", so the contract's §6.2 cite names a home that says it (Call 15).
- **Rows 4 and 6, FRAMEWORK §11.1's gate paragraph:** three sentences go stale with § Gate (Call 12).
  (1) Its opening, "The gate of an adopting repo is its own test command followed by `context-engine
  lint`, run from the repo root before every commit that touches code or tests, and before every push
  ... The kit's contract (§6.9) states it", becomes: before every commit that touches code or tests,
  that change's own tests or the whole gate, and the whole gate before every push; "the kit's contract
  states it" is then true again. (2) "A task's commit of code needs a green targeted run ... and the
  close and the push run the whole gate", which DEC-435 overtook, becomes "the push runs the whole
  gate, and the close states its tier (§6.3 item 2)". (3) "A repo without `[gate]` runs the whole gate
  before every commit that touches code or tests" goes the same way as (1) (gate.md's cadence row and
  DEC-412 allow a change's own tests there too).
- **Row 7, FRAMEWORK §6.6:** the `**The coordinator:**` paragraph's first bullet takes the same three
  lines as the contract; the size-floor paragraph drops "A repo takes the floor up by naming it in its own
  contract, which narrows the coordinator rule there." `tests/test_roster.py::test_the_build_ladder_puts_only_a_pinned_code_build_on_the_reading_tier`
  drops its docstring's "names the floor only at the next contract version bump (CE-228)" and asserts
  the kit contract's bullet (CE-228's plan). This repo's `CLAUDE.md` drops "narrows the contract until
  CE-228" (plan row 17, part 2).
- **Row 9:** no FRAMEWORK §6.6 edit is needed (a separate bullet; the fable bullet's two lines are
  untouched), contrary to plan row 9's note.
- **Row 10:** FRAMEWORK §5.3 "Triage before raising" item 1 lists "this document's principles" among
  the derivation sources; give it the contract's clause (Call 4).
- **Row 11:** CE-302's other two texts, `principles-why.md` § P8 and the body `working.py`'s
  `ask.decide` writes ("PROVISIONAL until the owner confirms it"), change with it (plan §4 step 3).
- **Row 12:** RELEASE-NOTES' owed CE-301 line goes in `## 0.7` (plan row 12).
- **Row 2:** optionally FRAMEWORK §6.5's actor paragraph gains "a repo's contract may narrow the
  committed form further" (Call 8).
- **Row 13:** optionally a FRAMEWORK home for commit-on-green (Call 13).
- **Lead-only edits:** none in FRAMEWORK. The hand-edit rule's cite, §8.0.1, already states it (its
  change-mode table); "Every other procedure" cites P16, which states all three of its sentences.
- **G-D0 test literals:** `tests/test_working.py::test_an_imported_contract_that_is_not_the_engines_fails_g_d0`'s
  first edit becomes e.g. `t.replace("Never reuse or renumber an id", "Never reuse an id")`, and its third
  `t.replace("framework: 0.6", "framework: 0.7")` becomes `("framework: 0.7", "framework: 0.8")`.
- **P9 and P16 pins:** the 0.7 contract cites P3, P8, P9, P16, P19 and P20 (no longer P7: § Gate's lead
  cites §11.1, its sabotage sentence P20). `tests/test_principles.py::PINNED` already holds 3, 8, 19 and
  20; it gains 9 and 16, and its comment's "the contract: P7, P8" becomes "the contract: P3, P8, P9,
  P16, P19, P20" (P7 stays pinned for the sabotage runbook), so a renumber cannot silently break a
  contract cite.
- Each new or changed assert above is sabotaged before it is believed (DEC-11).

## Fix round 1

Verifier: `.scratch/2026-12-18a/ce330/verifier-wording.md` (FAIL, 10 defects); each re-checked first-hand
against `ledger.py::TIERS`, `cli.py` (`--body-file`), FRAMEWORK §6.9 and §11.1,
`tests/test_principles.py::PINNED`, `tests/test_working.py`. All ten stood.

| # | Defect | What changed |
|---|---|---|
| 1 | Plugin bullet forbade a second hook, against §6.9 | now "its hook stays quiet beside `init`'s"; "add no `claude mcp add` server"; why section says so |
| 2 | Tier list omitted `not run` | all five tiers listed (§ 1 row 6, § 4, Call 10) |
| 3 | Triage looser than §5.3 | "one cheap to undo that leaves the direction unchanged is decided anyway" (Call 16) |
| 4 | "strongly" dropped | "The plugin is strongly recommended" in § 1, § 2, § 3 and § 4 |
| 5 | Two unflagged cites (§6.2 files, §6.9 wins) | new Call 15 (FRAMEWORK sentence needed in each row's commit) |
| 6 | § 5 omitted `PINNED` | § 5 bullet: add 9 and 16, update the comment |
| 7 | Second stale §11.1 sentence | § 5 Row 6 bullet covers the "repo without `[gate]`" sentence |
| 8 | § 4.1 misstated line 10 | now says line 10 is 0.6's 96-wide line plus " (§6.9)" |
| 9 | Row 3 named a wrong flag | names `-F`, `--file`, `--body-file` (+1 line; Call 14) |
| 10 | Second G-D0 literal unnamed | § 4.1 and § 5 name the `framework: 0.6` -> `0.7` replace (becomes 0.7 -> 0.8) |

Recomputed § 4.1: 158 lines, 12,085 bytes; LEAK 0 hits; AC-33 all three slices (coordinator only with row 7's
edit); session-start asserts present.

## Fix round 2

Verifier: `.scratch/2026-12-18a/ce330/verifier-wording-2.md` (round-1 defects all fixed; 7 new minor
findings). Each re-checked first-hand against FRAMEWORK §5.3, §6.2, §6.3 item 2, §6.9, §7, §8.0.1, §11.1,
§11.2, P7 and P16, `gate.py::check_commit`, `ops.py`'s session close docstring, the kit's
`context.toml.template`, `tests/test_principles.py::PINNED`, and CE-331's `docs/framework/contract-why.md`
and `tests/test_contract_why.py` (ed964d9, 1961c99). All seven stood. Notes:
`.scratch/2026-12-18a/ce330/fix-wording-2.md`.

| # | Finding | What changed |
|---|---|---|
| N1 | Triage "with the arbiter's opinion" looser than §5.3 item 1 | "with the arbiter's agreement" (§ 1 row 10, § 4) |
| N2 | Two `[gate]`-conditional behaviours read unconditionally | close: "where `[gate] require` is set, it states its gate tier" (§ 1 row 6, § 4, Call 10); § Gate: the `--tests` route and `commit`'s refusal moved after the `[gate]` sentence, the refusal "where `[gate] require` names that scope" (§ 1, § 4) |
| N3 | Cites to sections that do not state the rule | hand-edit re-cited §8.0.1 (it states the rule); plugin re-cited §6.9 with §6.9/§11.1/§11.2 edits in § 5 (Call 15). Also found: § Gate's lead cited P7 (guards), re-cited §11.1; "Every other procedure" cited §7.5, re-cited P16 |
| N4 | § 5 lacked Call 15's FRAMEWORK sentences | § 5 bullets for §6.2 item 1 and for the plugin's §6.9/§11.1/§11.2; the §6.9 "wins" sentence is no longer needed (preamble cite dropped, below) |
| N5 | §11.1's gate opening sentence stale | § 5 "Rows 4 and 6" bullet names all three §11.1 sentences; Call 12 updated |
| N6 | Call 1's arithmetic | recomputed per § 1's "plan:" figures: +16 = +12 + 4 (Call 1) |
| N7 | § 2/§ 3 lead model differed from CE-331's scaffold; route called new | § 2 counts rules as `tests/test_contract_why.py::rules` does (21 for 0.7, 18 for 0.6; the preamble no rule; mid-paragraph bold is emphasis); § Gate is one rule "The gate" and round 1's four mid-paragraph bold spans are dropped (Call 18); § 3 rewritten in the scaffold's format (`rule:`, `known:`, `record:`), with what the integration changes per scaffold section, the caps (Call 19) and the test (Call 17); § 5 says the route and test exist (ed964d9, 1961c99). Cites all right after their lead (Call 11) |

Side effects: the preamble's "(§6.9)" (round 1) is dropped, so 0.6's line 10 is back byte for byte, and
§ Gate's sabotage and P19 sentences lose their bold. The `§n` form replaces `FRAMEWORK §n` in the
reflowed Decision status and code-gate cites (the verifier's observation). Recomputed § 4.1: 157 lines
(+16), 12,036 bytes, width 119 (line 11 only), 77 lines kept; LEAK 0; AC-33 all three slices
(coordinator only with row 7's edit); session-start asserts present; 21 rules pair with the assembled
0.7 why file (`_pair` returns `[]`), which is 350 lines and 20,695 bytes.

## Calls for the owner

Each is an agent's call, made in this draft; the recommendation is what the draft does unless noted.

1. **Growth: +16 lines (157), not +12.** Against § 1's own "plan:" figures, which sum to the plan's +12
   with row 6 at its low end (+0) and nothing for the preamble, the 4 over are: the preamble's reasons
   line (+1, not a plan row), rows 1, 3, 10 and 12 (+1 each over plan), row 6 (+2, at the high end of
   its +0..2), less rows 4/5 (+3 against +4), 7 (0 against +1) and 8 (+2 against +3), -1 each:
   1 + 4 + 2 - 3 = 4. Further cuts, if wanted, are all in 0.6 text no row touches: "(a task, a story, a
   decision, a doc)" in § Gate, or the "Lint covers ..." sentence (2.5 lines, also in FRAMEWORK §8.5).
   Recommend accepting 157: each added line is a rule an adopter otherwise lacks.
2. **No inline cite on the three AC-33 paragraphs** (Ultracode, the coordinator, the fable bullet). An
   inline cite there must be added to FRAMEWORK §6.6 too, where it would cite itself. Recommend none;
   their why sections cite §6.6 and P11. (`tests/test_contract_why.py` checks no cites, so nothing
   breaks either way.)
3. **Session start keeps "`context-engine init` writes it"** with no "or the plugin brings it": an
   asserted phrase. The plugin bullet says it brings "the `SessionStart` hook below". Recommend as drafted;
   the other way is to change the test's phrase in the same commit.
4. **FRAMEWORK §5.3 takes "not the principles alone" too** (same commit as row 10), so the contract and
   §5.3 agree, as `ask decide` already behaves. Recommend yes. Not settled here: whether a DEFERRED owner
   decision counts as a source (CE-229's log; the code counts it).
5. **Sabotage cite P7 -> P20** (not a plan row). Recommend yes: P7 now points to P20 for this.
6. **Reflow.** Changed paragraphs are reflowed at 99 columns (77 of 141 lines survive byte-for-byte),
   rather than keeping 0.6's ragged breaks for a smaller diff. Recommend reflow: adopters replace the
   whole file, and the owner reads this draft, not a diff.
7. **Tier names in the escalation bullet** ("reading to most, most to one `fable` reader"), not
   sonnet/opus as DEC-411 and FRAMEWORK §6.6's ladder line say. Recommend tiers: §6.6 has the repo's
   contract name each tier's model, and this repo's `CLAUDE.md` already does.
8. **Row 2's narrowing clause** duplicates in part the preamble's "`CLAUDE.md` wins". Recommend keeping it
   (DEC-324 is not BUILT until it lands) and giving FRAMEWORK §6.5 the same clause, so the contract
   cites a home that says it.
9. **Dropping "Before a commit, `gate status --require <scope>` says whether anything but lint is left to
   run"** from § Gate: misleading beside the targeted route; gate.md keeps the full rule. Recommend drop.
10. **The close's tier list names all five tiers**, `not run` included (fixed in round 1; the draft first
    omitted it). Recommend as drafted: a docs-only close has a tier to state, and the list matches
    `ledger.py::TIERS`, §6.3 item 2 and gate.md, and it is stated "where `[gate] require` is set", as
    §6.3 item 2 says (fix round 2). The alternative is no list ("states its gate tier, gate.md"), one
    line shorter and never stale.
11. **Cite placement after the bold lead**, as 0.6 already does, not at the rule's end as plan §3 put it.
    Recommend after the lead: one form a reader (or a later test) finds at once. Fix round 2 made every
    rule follow it: "Every other procedure" reworded so its cite (now P16) follows the lead, and "How to
    delegate, persist, watch and build in rounds" made one lead.
12. **FRAMEWORK §11.1's gate paragraph** is reworded in rows 4 and 6's commits: its opening (each commit
    of code runs the whole gate, "the kit's contract (§6.9) states it"), "the close and the push run the
    whole gate", and the repo-without-`[gate]` sentence (§ 5). Recommend yes; the second contradicts
    DEC-435 today, and the first two contradict the 0.7 text.
13. **Commit-on-green has no FRAMEWORK home**; the contract cites P9. Recommend adding one sentence to
    FRAMEWORK §6.10 item 1 (beside "One task per commit") in row 13's commit, so P1's one home exists.
14. **The multi-line rule names the three flags** (`-F`, `--file`, `--body-file`; one more line, fixed in round
    1). Recommend as drafted, since bodies take `--body-file`, not `--file`; the alternative is to name no
    flags ("pass the file") and save the line.
15. **Two cites point to sections that do not state the rule yet**: "Multi-line text goes through a file
    (§6.2)" (§6.2 Intake says nothing about files or shells) and "The plugin is strongly recommended
    (§6.9)" (§6.9 names the plugin beside `init`'s hook; §11.2 lists it under "Add when needed"; none
    says "strongly recommended", and §6.9 step 2 still registers the server by hand). Like Call 13, each
    needs FRAMEWORK text in its row's commit, listed in § 5 (§6.2 item 1; §6.9 step 2, §11.1's Tooling
    line, §11.2's plugin row). Recommend adding them; the alternative is to drop the cite. Round 1's
    third, "`CLAUDE.md` wins (§6.9)", is gone: the preamble is no rule (§ 2), so it carries no cite.
16. **Triage clause**: the bullet now carries §5.3 item 2's "leaving the direction unchanged"; the
    owner-kept calls (a push, a release, ...) are covered by Who decides, not repeated. Recommend as drafted.
17. **The scaffold after 0.7.** Every 0.7 rule leads with bold text, so `contract-why.md`'s preamble
    sentence on derived headings ("the 0.7 text gives such rules real leads") becomes "every rule leads
    with bold text, which is its section's heading", and `tests/test_contract_why.py`'s `lead: derived`
    branch is left with nothing to accept. Recommend making that branch a failure in the integration (option
    E: a bold lead on every rule), sabotaged by dropping one lead in a copy; the alternative is to keep it,
    which lets a future rule land with no lead.
18. **§ Gate stays one rule** ("The gate"), as the scaffold has it, with own tests, every push, P19 and
    P20 as sentences under it, cited inline and explained in its one why section. The alternative splits
    it into four or five paragraphs, each with its own lead and why section: about 4 more lines (blank
    lines and reflow) and a why section per gate rule. Recommend one rule: the paragraph is one topic, and
    the scaffold and its test already treat it so.
19. **The why file outgrows its caps.** Assembled as § 3 says, `contract-why.md` is 350 lines and 20,695
    bytes against `max_lines = 340` and `max_bytes = 18000` (set at CE-331 with "room for the 0.7 rules").
    Recommend raising them in the integration, with a new MEASURED provenance (e.g. 440 and 26000, plus
    about a quarter), since the caps' own note says they are wrong "if a rule's reason is cut to stay
    under it"; the alternative is trimming § 3's reasons by about 15%.

## Round 3 verifier notes (PASS, minor findings left open for the integration)

Verifier report: .scratch/2026-12-18a/ce330/verifier-wording-3.md (PASS). Left open, to fix in the integration:

1. § 5 "Row 11" bullet is stale: ask.decide's body text and principles-why P8 landed in ebca995. What still
   names the owner alone: manual-mode § ask decide step 7's body template and step 8's log line (both copies)
   and working.py's ask.decide log line.
2. § 2's closing paragraph and Call 2 say the AC-33 why sections cite §6.6 and P11; only the rewritten coordinator
   section does.
3. Four § 3 record lines cite the wrong home: Decision status (DEC-187 should be CE-187, plus DEC-384, already
   fixed in the committed scaffold); the gate section's run times are in the ASK-73 task body, not the ce306
   evidence; the 79,793 / 39,734 token figures are in worker-hooks-spike-2026-11-26.md and CE-261; "(item 5)"
   belongs to adhoc-layer2-feedback-2026-11-10.md.
4. No commit is named for raising contract-why.md's route caps (340 lines / 18000 bytes; the 0.7 file is 350 /
   20,695, Call 19 proposes 440 / 26000): raise them first, in the version-mechanics commit, or lint reds.

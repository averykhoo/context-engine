# Article ideas: "how I vibe code" (team education on context engineering)

FROZEN 2026-12-20 (session 2026-12-20b): CE-256 closed; below, the plan as it stood

ACTIVE-PLAN while CE-256 is open (session 2026-11-25a, 2026-11-26). Ideas collected for the owner's article; add to it as new ones come up. The owner's aim: not to sell this repo or its harness, but to educate the team on engineering context so Claude can code as well as a human. Everything below came from the 2026-11-25a/26 conversation unless a line says otherwise; numbers carry the date they were measured.

## Framing

- The title's irony is the hook: what this repo does is the opposite of "vibes". Possible line: "how I vibe code, and why it takes more discipline than writing the code myself".
- **Storyline (recommended): the new hire with amnesia, told through scars.** Spine: Claude is a brilliant contractor who forgets everything every morning, so the repo carries memory. Each section is one principle told through one incident ("every rule has a scar"). Close with a "start here tomorrow" ladder.
- Other storylines considered: (3) evolution from prose CLAUDE.md to guards ("mechanical refusal beats a written warning"; risks being about this repo); (4) "my job changed": the human writes intent, not code (better as a section).
- Thesis lines:
  - "I don't verify the code. I verify the spec, and I verify the verifier."
  - "Right isn't a vibe, and it isn't the code passing its own tests. It's your words, turned into criteria, with each step checkable."
  - "Design so /clear is safe": nothing important lives only in the conversation.
  - Context engineering is what lets people talk to Claude like a colleague.

## Include

- **The mental model:** context is the only memory Claude has, so the repo has to carry it.
- **One home per fact** (P1): CLAUDE.md as a routing table, not an encyclopedia.
- **Owner words recorded verbatim and dated**, apart from Claude's reading of them.
- **"No check is believed until it has caught a regression, real or injected"** (P20 from CE-253). The single most transferable idea.
- **The builder never verifies its own work**; reports are evidence, not findings; contradictions are reconciled, not averaged.
- **Delegate to save context, not to go faster**, with the honest cost numbers (below).
- **What stays human:** push, release, deletion, anything hard to undo (P8's "who decides" test).
- **A cheap, explicit session close** so the next session starts warm.
- **Concurrency is normal:** commit by path, never `git stash` (it takes every session's uncommitted changes, and the stash list is shared by the whole checkout).
- **An honest costs-and-overkill section:** which parts pay off at a team's scale.
- **Starter ladder:** day 1, a short routing CLAUDE.md and one gate command; week 1, a handoff note at every stop and owner decisions logged verbatim; later, sabotage-checked tests, an independent verifier, guards that replace prose rules.

## Exclude

- The engine itself (CLI, MCP server, record kinds, id prefixes, schemas, version numbers): implementation, not the idea. A board screenshot at most.
- Specific model tiers and pricing (stale within months): state the principle instead.
- Machine trivia (Windows/WSL/Docker shims, credential loaders), except the `@` commit subject as colour.
- The meta point that the framework builds itself: one line at most.
- Productivity claims without numbers. Commit count (about 1,170 since 2026-10-08, counted 2026-11-24) is not output.

## Section: verifying the LLM did the right thing

Three questions, three kinds of check:
1. **Did it build what I meant?** Owner words verbatim; Claude derives criteria (short, testable statements); a traced chain goal -> story -> criterion -> test -> code, with lint on every link. "A link proves existence, not truth" (FRAMEWORK §3.4).
2. **Does it work?** Sabotage every test; the honesty norm (never edit a criterion or golden to make a test pass; the code is presumed wrong, P14); the green gate is the whole release decision, and a check only a human runs is a gap to automate (P19).
3. **Did it behave?** Planner -> builder -> independent verifier; claims checked against code, not notes (P13); agent calls recorded PROVISIONAL and flagged in the close digest; lint catches tampering.
- **Limits to say out loud:** no tool finds an undeclared deviation (if Claude builds its own version and tests it, only a criteria review catches it); each guard's docstring lists what it does not check; verification costs tokens (one task: about 1.15M, mostly three verifier rounds).

## Section: how "the right thing" is defined

- Layers, vague to executable: charter (goals each with how it is measured, non-goals, ranked principles) -> stories (owner's free prose, verbatim, hashed) -> decisions (choices) -> criteria (the definition of correct) -> tests.
- Criteria are **inform and proceed** by default: live when drafted, the owner sees them in the close digest; sign-off is opt-in per story. The owner's silence never blocks work.
- The form of a criterion depends on the project: BDD scenario (app), property/invariant (library), parity with a reference (port), tolerance against a frozen baseline (perf).
- **Research repos have no pass/fail:** a direction, proxy measures each with its blind spots, a dated frontier; progress is moving the frontier on held-out data without regressing the guard measures, periodically checked against human judgement (when they disagree, the human wins). A built-in defence against Goodhart.
- **The weak spot:** criteria are Claude's reading; a misreading makes everything below consistently wrong. Defences: verbatim words, short criteria, opt-in sign-off. The human's most valuable job: write a clear story and skim the criteria drawn from it.

## Section: token efficiency vs speed

The framework ranks owner attention, then correctness, then tokens, then wall-clock (P8 states the first; the order is the session's reading). Measured 2026-11-08 over 168 agent transcripts (docs/evidence/us23-planner-and-cost-2026-11-08.md):
- Every agent starts at about 60k tokens before doing anything (half tool schemas, half CLAUDE.md, skills list and task prompt), re-read every turn: 24-56% of a typical opus agent's cost. Hence the size floor: small fixes are not delegated (at most 2 files and 30 lines, no new tests, no framework files).
- Cost grows roughly with the square of the turns; the cheapest agent ends at about 150-200k tokens of context. Per 100k tokens of new work: 1 x 500k $4.9, 2 x 250k $3.2, 5 x 100k $3.7. Handoff between agents cost only about 15k tokens.
- **A slow test suite costs tokens, not just time:** builders waiting 10+ minutes on the gate lost their 5-minute prompt cache every time, 20% of the session's whole cost.
- **The cheaper model is not always cheaper:** sonnet planned small, well-pinned tasks worse than opus (it asserted names and locations it had not checked); weak evidence (11 tasks, judges favoured the built plan). Haiku for mechanical close steps saves 96%.
- An outside comparison (XDA, reported 2026-11-07): delegated runs used 23-34% more tokens and took 7-10x longer. Delegation saves context, not tokens or time.
- Rules of thumb: don't delegate small fixes; keep agents mid-sized; parallelise only work on separate files; spend tokens on verification, not re-reading; keep the gate fast. Encourage the team to measure their own transcripts: the method outlives the numbers.

## Section: the coordinator, and compaction

- The main conversation coordinates: tasks to subagents, checks to a different agent; it keeps owner words, the final call on a verifier's report, and one-command bookkeeping. One exception, the size floor (DEC-173), still reviewed by a read-only agent.
- Compaction is mostly safe because nothing important lives only in the chat; the risk is owner words not yet recorded (a summary paraphrases them). Compact at a seam: words recorded, reports persisted, work committed. Better still at a stopping point: close the session and start a new one that links back.

## Section: how to talk to Claude

- **Prompting frameworks put the structure in the human's message; this repo puts it in the files and in Claude's output**, so the human can talk normally. FRAMEWORK §3.2: "No template is ever imposed on the owner... Templates belong to criteria."
- Real owner prompts, verbatim (public repo; the owner's own words): "i havent really thought through this so just write it down first" (US-12); "I feel like decisions could also be handled by the mcp or some tool since they might as well be okf?" (US-7); "Okay to push, to do 79 ..., to lift the freeze, and walk me through 126" (DEC-72); "Get as much as you reasonably can done ... just do what seems reasonably feasible" (DEC-85).
- What the casual-but-effective people convey: what and why (not how); how sure they are; how far Claude may go and where to stop; an invitation to push back ("any better ideas?"); quick answers to Claude's questions.
- Why prompt frameworks stall: they polish one message while the bottleneck is context; the structure sits on the wrong side; they do not accumulate (a correction should become a rule, a decision or a test, not a repeated prompt).
- Caveat: casual works here because the repo carries the structure; in an empty repo it depends on luck.

## Section: eliciting context (vs interview-first processes)

- The framework asks only what Claude cannot decide (P8): derivable -> decided; cheap to undo -> decided PROVISIONAL and flagged; owner-only -> a question, and "never guess at them".
- A question carries: one-line question, context, why it is owner-only, two or more options with a recommendation. **NEEDS CONTEXT** (DEC-343, the owner's addition): no options, no recommendation, says what is missing; its answer becomes a story or charter text.
- Questions persist: board rows, raised at session start, overdue after 5 sessions or 7 days, "later" is never an answer, the close is refused while an overdue question is unraised.
- The one up-front interview: a one-page charter when a repo starts.
- Trade-off: interview-first spends attention on every task; decide-show-ask risks an uncaught misreading. Line: "Claude should only ask questions only you can answer, and those should arrive with a recommendation."

## Section: principles with motivating stories

- Plato's Laws IV: each law carries a preamble that persuades before it commands, addressed to a free citizen; mostly arguments, not histories. Here: one "Because:" line per principle plus a why-file (CE-254, DEC-348).
- The origins census (docs/evidence/principles-origins-census-2026-11-26.md): of P1-P19, 13 have a recorded incident, 2 are mixed, 2 are reasoning only, 2 are imported from Singapore's Design for Safety and Design for Maintainability. The owner: "as far as I recall just about everything has a motivating incident or near miss", most never recorded. Honest point for the article: record your incidents, or the reasons evaporate.
- SQLite contrast: SQLite's testing standard comes from avionics (DO-178B, 100% MC/DC, plus fuzzing and fault injection; verify against SQLite's "How SQLite Is Tested" before quoting). Line: "SQLite proves every branch matters; we only prove every check can catch something."

## Anecdote bank (each with its source; check before quoting)

- "If step 3 does not produce red, you have not added a check. You have added a comment that costs CI time." (zanzibar docs/sabotage-procedure.md, 2026-07-29)
- "Three arcs, one theme: assurance steps that failed by PASSING." (zanzibar commit 49b97a5, 2026-07-27)
- A sabotage "passed" because Python ran stale bytecode: a same-length edit, same mtime second (ledger 2026-10-08d, "Sabotage caught its own harness"). Hence a fresh bytecode cache for every sabotage.
- Local gate green on Windows, CI red on Linux: "626 passed" locally, "3 failed, 623 passed" on CI (docs/evidence/ci-divergence-2026-10-13.md). Hence CI's Linux job runs locally before every push.
- A PowerShell here-string pasted into Bash made a commit whose subject was `@` (global CLAUDE.md, two-shells section): the wrong syntax fails silently.
- An agent type with no write tools was told to persist its output and silently could not (global CLAUDE.md, harness facts).
- `rm -rf tasks/closed` destroyed 58% of the corpus while lint printed clean, exit 0 (zanzibar docs/history/tasktool-proof-2026-08.md).
- "32 of 278 agents completed. The verify and synthesis phases never ran at all." (zanzibar docs/subagent-fanout-runbook.md, 2026-08-10)
- A runbook asserted 974 tests against a tree of 1020: "Undated staleness had been promoted to an instruction to trust it" (audio-workspace docs/decisions.md, D-42, 2026-07-30).
- CLAUDE.md at 39,961 of a 40,000-unit cap: growth had moved into prose nothing capped (audio-workspace D-221, 2026-09-20).
- 762 tests sat outside the verify script entirely (zanzibar 49b97a5).
- Opus turned small fixes into whole subagent teams, hence the size floor (DEC-173, after the XDA article).
- After an engine upgrade, with the owner away from the desk, a session noticed the MCP server was running stale code and fell back to the CLI by hand (owner, DEC-348; banner line on stale MCP code).

## Open questions for the owner

- Title, and whether to lean into the "vibe coding" irony.
- Whether to quote owner prompts verbatim (they are in a public repo, but they are the owner's).
- How much of the measured cost data to include, given it dates quickly.

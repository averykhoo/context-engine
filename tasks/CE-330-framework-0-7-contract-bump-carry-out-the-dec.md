---
type: Task
id: CE-330
title: 'Framework 0.7 contract bump: carry out the DEC-433 epic plan (DEC-435, DEC-436, DEC-447)'
brief: 'plan: .scratch/2026-12-11a/contract-07/plan.md; owner reads the wording draft before integration'
pri: NOW
state: closed
deps: []
goals: [G-7]
source: session 2026-12-18a
created: 2026-12-18
moved: 2026-12-22d
updated: 2026-12-22d
status: deprecated
closed: 2026-12-22d
---

Framework 0.7 contract bump: carry out the DEC-433 epic plan (DEC-435, DEC-436, DEC-447).

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-18a (claude-code/sonnet-5.5): 2026-12-18a step log. Frozen plan 6577b05 (docs/evidence/contract-0.7-plan-2026-12-11.md; census: little had landed, CE-306/CE-309 done). Step 3 halves: CE-223 2757552 (closed 11d7780), CE-222 runbook a5b551a, CE-214 runbook 0257c23, CE-262 fan-out line 29411c9 (verifier PASS); CE-302 code/docs ebca995, CE-271 366cc57 + DEC-449 90d5f2b (PASS); CE-280 engine half a7466e5 (PASS). Step 5: CE-331 ed964d9, 1961c99, 750f02b (PASS, record cites fixed 3c80661). Step 6: wording draft 4ca005f, opus verifier PASS in round 3 (rounds 1-2 FAIL; round-2 fix escalated to opus). Owed: contract halves of CE-222/214/262/280/302/271/223 rows, step 7 integration (owner reads the draft first), step 4 CE-242 not started, RELEASE-NOTES 0.7, whole gate + push gate not run (CPU constraint).
- 2026-12-19a (claude-code/opus-5.5): DEC-452 (owner) settles wording-draft call 19: contract-why.md is not strictly capped (raise or lift its caps), but every section needs a durable, greppable title or tag that returns just that chunk. Calls 1-18 still await the owner.
- 2026-12-19a (claude-code/opus-5.5): DEC-453 (owner): add a contract rule at 0.7: comments and docstrings state the what and invariant in 2-3 lines and name the task or decision holding the why; incidents, dates and rejected options go in task comments. Repeat it in plugin/agents/builder.md. Evidence: .scratch/2026-12-19a/prose-census.md.
- 2026-12-19a (claude-code/opus-5.5): Fable on DEC-450 (accepted under DEC-451): RELEASE-NOTES 0.7 and kit README § 4 owe an upgrade step for fan-out.md max_lines 150 -> 175 (adopters' G-D1 reds otherwise); fan-out.md is at 12260/12500 bytes, so the integration raises max_bytes too; its provenance note says 159 lines, the file is 162.
- 2026-12-19b (claude-code/opus-5.5): DEC-454 (owner): the 0.7 code-prose rule (DEC-453) should cite a new principle (CE-334): everything keeps its backstory, stored separately and never inline (context, loss on overwrite, cheaper agents' navigation, token efficiency), naming Plato's Magnesia as the model.
- 2026-12-20a (claude-code/sonnet-5.5): CE-280 hands this task, left untouched per DEC-394: (1) the contract text about MCP registration and the plugin (docs/framework/contract.md and kit contract.md, the Environment bullets on registering the server by claude mcp add and the MCP-server-optional bullet): plugin strongly recommended, the CLI the fallback (DEC-395, DEC-397); (2) kit README § 1 prose: the 'Register the MCP server as part of setup' paragraph with the claude mcp add block, and the sentence naming orient's 'MCP server not seen: the plugin is recommended' part, which now also has a 'MCP server not seen: plugin enabled, not called yet' form (engine f7a761e; wording in manual-mode.md, orient step 4); (3) docs/evidence/contract-0.7-wording-draft.md rows that cite those, to match. Not touched by CE-280 either: manual-mode.md's generic 'register the server' fallback steps (still by hand, no plugin).
- 2026-12-20a (claude-code/sonnet-5.5): CE-275 note: if the 0.7 contract describes the board rules, add one sentence: promote refuses NEXT/NOW while an open non-epic dep sits below NEXT (label epic exempts; DEC-374).
- 2026-12-20a (claude-code/sonnet-5.5): CE-325 (release 0.7 upgrade note): manual-mode.md is now generated; the by-hand runbook is docs/runbooks/manual-mode/ (92 files, kit copies byte-equal). Adopters: init writes the files, replace manual-mode.md with the kit's. contract.md names manual-mode.md at the same path (stitched copy), so it stays true; if the contract text should point at the per-op files, change it in CE-330. Release note drafted under 0.6 unreleased, stamp 95fba9f. Left as is: claude mcp add wording (CE-280).
- 2026-12-20a (claude-code/sonnet-5.5): From CE-334 (P22, e82ced5): proposed contract sentence, not edited by CE-334: "Every rule and the code keep their backstory in a separate file, a task comment or a decision, never inline (P22), so an agent that needs only the rule or the code never reads the story." Story: DEC-454 and docs/framework/principles-why.md P22.
- 2026-12-20b (claude-code/sonnet-5.5): From CE-335 (ca026e6d): the 0.7 contract sentence on commit must read: "`context-engine commit <paths>` takes only the uncommitted op lines naming a path it carries (any session's or lane's, to a fixed point over the paths those lines name), and leaves the session's other lines uncommitted, naming them in its reply; `commit -m` with no paths takes the session's own lines of its lane." The 0.6 sentence ("takes this session's op lines still uncommitted, and another session's only where they name a file the commit carries", contract.md § Rules) is wrong for a path commit until then; contract.md and kit contract.md were not edited.
- 2026-12-20b (claude-code/sonnet-5.5): 0.7 contract may want one sentence from CE-298: session close runs the gate readers after its last write and commit where the scope names them (docs/runbooks/procedures.md Clean close step 7 says it now).
- 2026-12-20b (claude-code/opus-5.5): Owner on the 0.7 wording calls (DEC-460): call 1 delegated to the agents ("you or fable can decide ... or increase the limit"); agent's call, PROVISIONAL: accept the growth and make both cuts (the "(a task, a story, a decision, a doc)" parenthetical and the "Lint covers ..." sentence), raising the line limit if the new rules still need it. Call 10 delegated; agent's call, PROVISIONAL: keep the five-tier list as drafted. Call 4: a DEFERRED decision does not settle a question at triage; fable decides unless §6.5 keeps it for the owner, and the owner is poked to resolve it; §5.3 wording follows the new task filed for it. Calls 2, 3, 5-9, 11-18: still the recommended batch, not yet answered.
- 2026-12-21a (claude-code/opus-5.5): DEC-461: the kit contract's Environment bullet 'To register it, once per machine: claude mcp add ... then ask the owner to restart' goes in 0.7: replace it with plugin first (claude plugin install context-engine@context-engine --scope local, one restart after install), claude mcp add only as the fallback where the plugin cannot be installed; adopters' agents follow the 0.6 bullet today. Also drop CE-346's orient line once 0.7 lands. README/runbooks/FRAMEWORK move in CE-346, not here.
- 2026-12-22d (claude-code/opus-5.6): DEC-467 (owner): off HOLD, start 0.7; first aim is DEC-461's bullet (plugin first, no claude mcp add). Runs after CE-339, whose push and gate text it shares.
- 2026-12-22d (claude-code/opus-5.6): rerank: sprint order is CE-344's code, CE-330, CE-242, CE-349, CE-340 (task list sorts a tier by id, so it does not show this)
- 2026-12-22d (claude-code/opus-5.6): DEC-468 (owner): the 14 open wording calls go with the draft's recommendations. Release 0.7 here only: no adopting repo is upgraded, messaged or touched until the owner says they are free.
- 2026-12-22d (claude-code/sonnet-5.5): From CE-339: contract.md § Gate and § Push need one sentence each: where context.toml declares [gate.ci] CI on the exact commit is the whole gate (no local whole run before a push); otherwise the local whole run stays the push gate and CI is a partial check. Contract text was left untouched by CE-339.
- 2026-12-22d (claude-code/opus-5.6): DEC-470: the owner says pushing to a branch needs no permission. The 0.7 Push rule still says 'push only with permission'; show the owner a branch/main split with the reworded rules before 0.7 is pushed. Procedures § Push and CI, FRAMEWORK 6.8 and the push-and-ci skill say the same and follow it.
- 2026-12-22d (claude-code/opus-5.6): DEC-470 (owner's amendment): branch pushes without permission are part of the framework, so 0.7 carries it: a branch needs no permission; main, tags, releases and pull requests do (DEC-471). Built on branch push-rule, from ce-330 at 40214c5a; merged after ce-330.
- 2026-12-22d (claude-code/opus-5.6): closed: Framework 0.7 is on main (46e8f6b5, 40214c5a, bfd11f46, 9fe3715f); not frozen, no repo upgraded; verified independently; CI green on bfb34f80 (run 51237426368)
  residual risk: none

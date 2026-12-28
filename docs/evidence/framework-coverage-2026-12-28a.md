# Framework coverage map, 2026-12-28a (CE-395)

FROZEN 2026-12-28 (session 2026-12-28a): the map of that day, checked against the 0.7-beta text.

Supersedes `docs/evidence/framework-coverage-2026-12-10b.md`, which stays frozen and unedited;
G-D12 reads only the newest map (DEC-287).

**Method.** §2 to §11 were read whole beside the last map's rows. A script resolved every file and
`file::symbol` named here; what each one does was not re-tested. Guards lint reports now have a
home too. `(built)` means the element is built whatever open item names it (DEC-424). Coverage
cannot see an unbuilt part inside a built section, so the last table lists those by hand.

**Classes.** `EXISTING CE-n (built)`: built, its home named; `PROSE-ONLY`: a rule that needs no
tool; `DEFERRED`: with the reason and what un-defers it.

## Components (FRAMEWORK §2)

| # | Component | § | Class | Home | Reason |
|---|---|---|---|---|---|
| 1 | Charter | §3.1 | EXISTING CE-25 (built) | `docs/charter.md` (hand-written); G-I1 reads its goal ids | Goals are prose no tool reads; G-I1 guards the ids. |
| 2 | Stories | §3.2 | EXISTING CE-8 (built) | `working.py::Engine.record_new`, `Engine.amend`, `Engine.stamp`; `[kinds.story]`; `tests/test_working.py::test_record_stamp_is_all_or_nothing_and_amend_appends` | Verbatim body and `body_sha`, or an agent's statement over words records where `[guards] words` is set (CE-349); G-I1 and G-I2 check them. Stories kept as PRD sections are not read (last table). |
| 3 | Criteria (the spec) | §3.3 | EXISTING CE-25 (built) | `docs/criteria.md`; `guards.py::criteria_rows`; `ops.py::criterion_new`, `ops.py::criterion_set` | G-T1, G-T2, G-T6 and G-T8 check them. Not built: the sign-off hold, and criteria in `.feature` files (last table). |
| 4 | Non-functional requirements (NFRs) | §2, §11.2 | DEFERRED | none | Optional. Un-defer: the first cross-cutting requirement or data law (§11.2), then a doc with its invariant to test map. |
| 5 | Deviation register | §3.5 | DEFERRED | none | No criterion is `deviates`. Un-defer: the first deliberate departure from the spec (§11.2); it brings that half of G-T7. |
| 6 | Contract | §2 | PROSE-ONLY | `CLAUDE.md`; `docs/framework/contract.md` | Written by hand; G-D0 and G-D1 check it. |
| 7 | Routing map | §2, §11.4 | EXISTING CE-8 (built) | `context.toml` `[[routes]]`; `working.py::Engine.lint_routes` | `routes` prints it; G-R1 guards it. |
| 8 | Residual-risk register | §7.4 | EXISTING CE-23 (built) | `ops.py::register_show`, `ops.py::register_retire` | The register file and its operations. |
| 9 | Runbooks | §7.5 | EXISTING CE-26 (built) | `docs/runbooks/` (gate, sabotage, fan-out, release, procedures, manual-mode); kit copies kept byte-equal by the gate | Every runbook §7.5 names exists. |
| 10 | Orientation note | §5.1 | EXISTING CE-2 (built) | `ledger.py::Banner`; `working.py::Engine.banner_set` | Banner stamped, written only if unchanged since read; G-D8 is CE-14. |
| 11 | Tasks and the board | §5.2, §5.3 | EXISTING CE-2 (built) | `working.py::Engine` task and ask operations; `BOARD_OWNED` | Questions are board rows; caps G-W5. |
| 12 | Batons and pause records | §5.4 | EXISTING CE-2 (built) | `working.py::Engine.expire_batons`; `[kinds.baton]`, `[kinds.pause]` | Expiry into tasks is built (G-W3); other housekeeping is CE-6. |
| 13 | Unverified hazards | §7.4 | EXISTING CE-29 (built) | the `hazard` label on a board row; `context.toml` (its `mode` line) | A board row labelled `hazard`, resolved at its close (§7.4). |
| 14 | Decisions | §6.5 | EXISTING CE-5 (built) | `[kinds.decision]`; `ops.py::decision_supersede`, `ops.py::why`, `ops.py::decision_accept` | Supersede, why, and a listing printed on demand. |
| 15 | Session ledger | §7.1 | EXISTING CE-2 (built) | `ledger.py::Ledger`; `working.py::Engine.session_start`, `session_close`, `session_pause` | Ledger rotation (§7.1) is deferred (CE-169): the ledger is one file of 269,932 bytes, read in about 2 ms, so its size costs nothing yet. A cap of 400,000 bytes is set in `context.toml`. Un-defer: `lint --headroom` names the ledger (380,000 bytes, about 30 to 34 days away at 3,200 to 3,700 a day); so act at that warning. The close that would cross the cap is refused; a session start that crosses it is not, and from then on lint is red while closes still go through. |
| 16 | Evidence and plan docs | §7.2 | EXISTING CE-27 (built) | `docs/evidence/`; `ops.py::doc_freeze` | `doc freeze` freezes an ACTIVE-PLAN doc on close. |
| 17 | Archive | §7.3 | EXISTING CE-27 (built) | `ops.py::doc_archive`; `archive.py::freeze` | Archive operation with ARCHIVED line. |
| 18 | Tests and proofs | §2 | EXISTING CE-1 (built) | `pytest -q` gate; `criterion` marker in `pyproject.toml` | The gate exists; criterion claims are checked by G-T2 (CE-25). |
| 19 | Trace and existence guards | §8.2 | EXISTING CE-14 (built) | see guards table | G-T4, G-T5 and G-T7 have their own DEFERRED rows. |
| 20 | Doc and working-state guards | §8.3, §8.4 | EXISTING CE-14 (built) | see guards table | The guards table carries each. |
| 21 | Verification state | §8.5 | EXISTING CE-17 (built) | `gate.py` run ledger; `gate run`, `gate status`; `gate.py::check_commit` | G-V2 is deferred (its own row). |
| 22 | Scratch | §2 | PROSE-ONLY | global `CLAUDE.md` § `.scratch/`; optional `.scratch` route in `context.toml` | A throwaway area needs a rule (gitignored, evidence out the same hour), not a tool. |
| 23 | Memory | §2, §6.7 | PROSE-ONLY | Claude Code auto-memory, outside the repo; FRAMEWORK §6.7's promotion table (a lesson is promoted to a contract rule or pruned) | A rule, no tool: memory sits outside the repo. |

## Procedures (FRAMEWORK §5.6, §6.1 to §6.14)

| Procedure | § | Class | Home | Reason |
|---|---|---|---|---|
| Owner digest | §5.6 | EXISTING CE-28 (built) | `working.py::Engine.session_close`; `xrepo.py::publish`, `xrepo.py::overdue_line` | The digest is built, and so is the cross-repo question index (off until `[working] question_index` is set). The answer-in-place question file is deferred in the text (last table). |
| Session start | §6.1 | EXISTING CE-2 (built) | `working.py::Engine.session_start`, `Engine.orient`; the SessionStart hook | Built, but for the background check pass: deferred, likely never (DEC-516), its lock with it (CE-277). Un-defer: a stale criterion causes a real mistake. |
| Intake | §6.2 | EXISTING CE-25 (built) | `Engine.record_new`, `Engine.amend`, `ask answer`, `criterion new`, `Engine.session_tasks` | Built; the criteria census (item 6) is judgement, by hand. CE-397 (capture of the owner's messages) refines it. |
| Clean close | §6.3 | EXISTING CE-2 (built) | `Engine.session_close`, `Engine.banner_set`, `Engine.hk_run` | Built; the ordered steps are in `docs/runbooks/procedures.md`. |
| Pause | §6.4 | EXISTING CE-2 (built) | `Engine.session_pause`; `pause open` / `pause resume` | Built. |
| Decision recording | §6.5 | EXISTING CE-5 (built) | `ops.py::decision_accept`, `ops.py::decision_supersede`; `store.py::ACTOR_RE` | Built. CE-193 refines. |
| Delegation and build rounds | §6.6 | EXISTING CE-26 (built) | `docs/runbooks/fan-out.md`; `plugin/agents/` (worker, lead, builder, reader, verifier, watcher, housekeeper); `hook.py` | Built. CE-327 refines. Models are named by the agent types and the contract, not by `context.toml`. |
| Promotion and demotion | §6.7 | EXISTING CE-27 (built) | `ops.py::doc_freeze`, `ops.py::doc_archive` | `doc freeze` and `doc archive` are the two rows with an operation; the others are the session's judgement at a close. |
| Push and CI | §6.8 | EXISTING CE-10 (built) | `.github/workflows/gate.yml`; `ci.py`; `gate status --require code+push`; `plugin/agents/watcher.md` | CI is the whole gate here (`[gate.ci]`); elsewhere the local gate and `gate run --push`. |
| Bootstrap | §6.9 | EXISTING CE-15 (built) | `bootstrap.py::init` | Built. |
| Humans outside the procedures | §6.10 | EXISTING CE-12 (built) | `ledger.py::foreign_commits`; `Engine.hk_reconcile` | Built; what a human's commit made stale is checked by hand. CE-255 refines. |
| Housekeeping | §6.11 | EXISTING CE-6 (built) | `working.py::Engine.hk_run` (tiers 0 and 1) | Tiers 0 and 1 are built (`plugin/agents/housekeeper.md` is tier 1). `hk.ratchet` is deferred with G-V2; edit agents are deferred in the text. |
| Keeping FRAMEWORK current, AAR | §6.12 | DEFERRED | `CLAUDE.md` § Rules | Keeping the document current is a rule. The after-action review and the periodic review are deferred (CE-90): the owner starts them by hand and does not need them built yet (US-12). Un-defer: the owner asks. |
| Rollback and close | §6.13 | DEFERRED | `docs/runbooks/procedures.md` § Rollback and close is the by-hand procedure | By hand, drilled in a throwaway clone. The engine operation is deferred (CE-215). Un-defer: the first real rollback, or the owner asks. |
| Rerank (the sprint) | §6.14 | EXISTING CE-99 (built) | `docs/runbooks/procedures.md` § Rerank | A by-hand procedure the runbook carries; the board is its record. |

## Guards (FRAMEWORK §8.0, §8.1 to §8.5)

| Guard | § | Class | Home | Reason |
|---|---|---|---|---|
| G-I1 | §8.1 | EXISTING CE-25 (built) | `guards.py::goals` |  |
| G-I2 | §8.1 | EXISTING CE-25 (built) | `guards.py::story_fields` |  |
| G-I3 | §8.1 | EXISTING CE-113 (built) | `guards.py::delegated_rulings` |  |
| G-I4 | §8.1 | EXISTING CE-189 (built) | `guards.py::decision_titles` |  |
| G-T1 | §8.2 | EXISTING CE-25 (built) | `guards.py::specified` |  |
| G-T2 | §8.2 | EXISTING CE-25 (built) | `guards.py::claims` |  |
| G-T3 | §8.2 | EXISTING CE-14 (built) | `guards.py::existence` |  |
| G-T4 | §8.2 | DEFERRED | none | Un-defer: the spec's first structural claim that needs a pin (§11.2). There is none. |
| G-T5 | §8.2 | DEFERRED | none | CE-34. Every new test is broken by hand before it is believed (`docs/runbooks/sabotage.md`), so this would only re-check old ones. Un-defer: a behaviour breaks while the test of its `tested` criterion stays green. |
| G-T6 | §8.2 | EXISTING CE-25 (built) | `guards.py::sources` |  |
| G-T7 | §8.2 | DEFERRED | none | Two halves. `deviates`: no such criterion exists; it comes with the deviation register. `retired`: it applies now, a retired row must name a decision, and nothing checks it (INV-87); a small code task (CE-398), waiting only for its turn on the board. |
| G-T8 | §8.2 | EXISTING CE-206 (built) | `guards.py::unautomated` |  |
| G-D0 | §8.3 | EXISTING CE-21 (built) | `working.py::Engine.lint_contract` |  |
| G-D1 | §8.3 | EXISTING CE-14 (built) | `guards.py::caps` |  |
| G-D2 | §8.3 | EXISTING CE-14 (built) | `guards.py::ids` |  |
| G-D3 | §8.3 | EXISTING CE-14 (built) | `guards.py::links` |  |
| G-D4 | §8.3 | EXISTING CE-14 (built) | `guards.py::liveness` |  |
| G-D5 | §8.3 | EXISTING CE-14 (built) | `guards.py::numbers` |  |
| G-D6 | §8.3 | EXISTING CE-5 (built) | none | Nothing to check here: the engine stores no index (§6.5); the id is kept so a config may name it. |
| G-D7 | §8.3 | EXISTING CE-14 (built) | `guards.py::signals` |  |
| G-D8 | §8.3 | EXISTING CE-14 (built) | `guards.py::layer_failures` |  |
| G-D9 | §8.3 | EXISTING CE-14 (built) | `guards.py::provenance` |  |
| G-D10 | §8.3 | EXISTING CE-1 (built) | `store.py::Store.body_problem` |  |
| G-D11 | §8.3 | EXISTING CE-1 (built) | `store.py::Store.lint_bundles` |  |
| G-D12 | §8.3 | EXISTING CE-30 (built) | `guards.py::coverage` | It cannot see an unbuilt part inside a built section; the last table lists those. |
| G-D13 | §8.3 | EXISTING CE-233 (built) | `guards.py::reader_ids` |  |
| G-D14 | §8.3 | EXISTING CE-269 (built) | `guards.py::okf_keys` |  |
| G-D15 | §8.3 | EXISTING CE-247 (built) | `guards.py::control_bytes` |  |
| schema | §8.3 | EXISTING CE-1 (built) | `store.py::Store.lint` |  |
| G-R1 | §8.3 | EXISTING CE-8 (built) | `working.py::Engine.lint_routes` |  |
| G-W1 | §8.4 | EXISTING CE-2 (built) | `working.py::Engine.lint_working` |  |
| G-W2 | §8.4 | EXISTING CE-2 (built) | `working.py::Engine.lint_working` |  |
| G-W3 | §8.4 | EXISTING CE-2 (built) | `working.py::Engine.lint_working` |  |
| G-W4 | §8.4 | EXISTING CE-2 (built) | `working.py::Engine.lint_working` |  |
| G-W5 | §8.4 | EXISTING CE-2 (built) | `working.py::Engine.lint_working` |  |
| G-W6 | §8.4 | EXISTING CE-2 (built) | `working.py::Engine.lint_working` |  |
| G-W7 | §8.4 | EXISTING CE-14 (built) | `guards.py::tool_owned` |  |
| G-W8 | §8.4 | EXISTING CE-2 (built) | `working.py::Engine.session_close` | A refusal at the close, not a lint. |
| G-W9 | §8.4 | EXISTING CE-6 (built) | `guards.py::mechanical_closes` |  |
| G-W10 | §8.4 | EXISTING CE-6 (built) | `working.py::Engine.hk_run` | A count, and an optional cap. |
| G-W11 | §8.4 | EXISTING CE-351 (built) | `working.py::Engine._stale_stub_failures` | Its window (3 later closes or pauses) is a constant of the engine, `working.py::ABANDON_AFTER`. |
| G-W12 | §8.4 | EXISTING CE-23 (built) | `working.py::Engine.lint_review` |  |
| G-W13 | §8.4 | EXISTING CE-23 (built) | `working.py::Engine.lint_review` |  |
| G-W14 | §8.4 | EXISTING CE-324 (built) | `guards.py::banner_cites` |  |
| G-W15 | §8.4 | EXISTING CE-341 (built) | `guards.py::untracked_todos` |  |
| G-V1 | §8.5 | EXISTING CE-17 (built) | `gate.py::check_commit` | With `[gate.ci]`, CI's run is the whole gate. |
| G-V2 | §8.5 | DEFERRED | none | CE-168. A tested criterion that loses its last test is already red (G-T2). Un-defer: a suite's total is found to have dropped with no commit saying why. |
| G-V3 | §8.5 | EXISTING CE-135 (built) | `lock.py::RunLock` | The background check pass's lock is deferred with the pass (CE-277). |
| G-V4 | §8.5 | PROSE-ONLY | `docs/runbooks/gate.md` | How a command is typed: a rule, not a tool. |
| G-V5 | §8.5 | EXISTING CE-273 (built) | `guards.py::tests_in_scope` |  |
| G-M1 | §8.5 | EXISTING CE-8 (built) | `tests/test_repo_records.py::test_this_repos_records_pass_lint` | Lint runs inside the gate on this repo's records. |

## Operations (FRAMEWORK §8.0.2)

| Operation | Class | Home | Reason |
|---|---|---|---|
| hk.ratchet | DEFERRED | none | No ratcheting floor exists until G-V2's; CE-168 holds both. Un-defer: G-V2's floors. |

## Parts not built inside the sections above

What each guard deliberately does not check is in its own paragraph of §8, not here.

| Part | § | State | Why, and what would start it |
|---|---|---|---|
| Background check pass | §6.1 | deferred, likely never | DEC-516. Its lock: CE-277. A stale criterion causes a real mistake. |
| Ledger rotation | §7.1 | deferred | CE-169. The headroom warning on the ledger's cap. |
| The `retired` half of G-T7 | §8.2 | not built | INV-87. A small code task, CE-398: nothing holds it but its turn on the board. |
| Holding a `sign-off: required` story's criteria at `planned`; the shape of `verified` | §3.3, §9.3 | not built, no check | INV-87. The shape is settled at the first owner endorsement; no story carries the tag. |
| The engine's `upgrade` beyond `--dry-run` | §8.0 | not built | The text gives the by-hand steps. AC-258 asks for more and stays `planned`. |
| Answer-in-place question file | §5.6 | deferred in the text | Such a file is needed. |
| `hk.ratchet`; edit agents | §6.11 | deferred in the text | With G-V2 (CE-168); when the script and MCP prove insufficient. |
| After-action and periodic review | §6.12 | deferred | CE-90. The owner asks. |
| Rollback as an engine operation | §6.13 | deferred | CE-215. The first real rollback, or the owner asks. |
| Stories as PRD sections; criteria in `.feature` files | §3.2, §8.0.1 | not built; the text reads as if it were | The engine reads story records and criteria tables only. Found in this check; no task holds it. A repo that keeps either adopts the framework. |
| A guard that starts as a warning with a dated deadline | §11.4 | not built; the text reads as if it were | A guard is on, or off through `[guards] off`. Found in this check; no task holds it. An adoption that needs it. |
| A generated test-to-code map, and the source graph over it | §3.4, §9.4 | not built; "Later" in the text | An aid for impact analysis; no rule rests on it. |
| Attested results as the form of G-V1's run-ledger rows | §9.3 | not built; "later" in the text | A candidate format; the run ledger works without it, and the text names no trigger. |
| Vector search; a memory architecture | §9.4 | not built; "Later" in the text | Derived and disposable; no rule rests on them, and the text names no trigger. |

## Totals

`context-engine coverage` generates them on demand (CE-141).

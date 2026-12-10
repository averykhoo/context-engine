# Framework coverage map, 2026-12-10b (CE-252)

FROZEN 2026-12-10 (session 2026-12-10b): CE-252 closed; below, the plan as it stood

ACTIVE-PLAN while CE-252 is open; freeze it when CE-252 closes.

Supersedes `docs/evidence/framework-coverage-2026-11-07e.md`, which stays frozen and unedited;
G-D12 reads only the newest map (DEC-287).

**Method.** The 2026-11-07e map's tables are copied; every component, procedure and guard row that
lint does not report was re-checked at `c64f326` (2026-12-10): its home was grepped first-hand and
the row rewritten. `context-engine coverage` reads a row whose class carries `(built)` as built,
whatever open board item names it (DEC-424): an open item naming a built element is a refinement,
shown in the Board cell, not counted. A `(built)` row may carry a deferred sub-part in Reason, with
its item and what un-defers it. Rows lint reports are copied unchanged (lint wins). The deferred rows
(NFRs, deviation register, §6.12, §6.13, G-T4, G-T5, G-T7, G-V2, G-W11, `hk.ratchet`) say why and what
un-defers them. CE-228 and CE-262 wait on ASK-67 and are refinements of §6.6, listed, not counted.

**Classes.** `EXISTING CE-n (built)`: the element is built, its home named; `EXISTING CE-n` and
`NEW CE-n`: an item owns the work; `PROSE-ONLY` (a rule that needs no tool, with where it lives);
`DEFERRED` (with the reason and what un-defers it).

## Components (FRAMEWORK §2)

| # | Component | § | Class | Home | Reason |
|---|---|---|---|---|---|
| 1 | Charter | §3.1 | EXISTING CE-25 (built) | `docs/charter.md` (hand-written); G-I1 reads its goal ids | Goals are prose no tool reads; G-I1 guards the ids. |
| 2 | Stories | §3.2 | EXISTING CE-8 (built) | `working.py::Engine.record_new`, `Engine.amend`, `Engine.stamp`; `[kinds.story]`; `tests/test_working.py::test_record_stamp_is_all_or_nothing_and_amend_appends` | Story kind, verbatim body, `body_sha`; story guards G-I1/G-I2 are CE-25. CE-270 is a BDD design call (a refinement). |
| 3 | Criteria (the spec) | §3.3 | EXISTING CE-25 (built) | `docs/criteria.md`; `guards.py::criteria_rows`; `ops.py::criterion_new`, `ops.py::criterion_set` | Criteria checked by G-T1, G-T2, G-T6. |
| 4 | Law / NFRs | §2, §11.2 | DEFERRED | none | Optional; §11.2 trigger "cross-cutting NFRs or data law" not hit. Un-defer: the first such law, then a law doc with its invariant to test map. |
| 5 | Deviation register | §3.5 | DEFERRED | none | §11.2 trigger "the code deliberately departs from the spec" not hit; no `deviates` criterion exists. Un-defer: the first deviation; it brings G-T7. |
| 6 | Contract | §2 | PROSE-ONLY | `CLAUDE.md` | Hand-written by design (changes by promotion only). Its checks are G-D0 (CE-21) and G-D1 caps (CE-14). |
| 7 | Routing map | §2, §11.4 | EXISTING CE-8 (built) | `context.toml` `[[routes]]`; `working.py::Engine.lint_routes` | `routes` prints it; G-R1 guards it. |
| 8 | Invariants (residual-risk register) | §7.4 | EXISTING CE-23 (built) | `ops.py::register_show`, `ops.py::register_retire` | The register file and its operations. |
| 9 | Runbooks | §7.5 | EXISTING CE-26 (built) | `docs/runbooks/` (gate, sabotage, fan-out, release, procedures, manual-mode); kit copies kept byte-equal by the gate | Every runbook §7.5 names exists. |
| 10 | Orientation note | §5.1 | EXISTING CE-2 (built) | `ledger.py::Banner`; `working.py::Engine.banner_set` | Banner stamped, written only if unchanged since read; G-D8 is CE-14. |
| 11 | Tasks and the board | §5.2, §5.3 | EXISTING CE-2 (built) | `working.py::Engine` task and ask operations; `BOARD_OWNED` | Questions are board rows; caps G-W5. |
| 12 | Batons and pause records | §5.4 | EXISTING CE-2 (built) | `working.py::Engine.expire_batons`; `[kinds.baton]`, `[kinds.pause]` | Expiry into tasks is built (G-W3); other housekeeping is CE-6. |
| 13 | Unverified hazards | §7.4 | EXISTING CE-29 (built) | the `hazard` label on a board row; `context.toml` (its `mode` line) | A hazard is a board row labelled `hazard`, resolved at its close (FRAMEWORK §7.4). CE-249 is README fixes. |
| 14 | Decisions | §6.5 | EXISTING CE-5 (built) | `[kinds.decision]`; `ops.py::decision_supersede`, `ops.py::why`, `ops.py::decision_accept` | Supersede, why, generated index. |
| 15 | Session ledger | §7.1 | EXISTING CE-2 (built) | `ledger.py::Ledger`; `working.py::Engine.session_start`, `session_close`, `session_pause` | Ledger rotation (§7.1 "rotate by period when it passes its cap") is DEFERRED: §11.4 adopts it by trial, and no ledger cap is set. Un-defer: a ledger cap is set (G-D1, CE-14) and the ledger passes it; then trial it as housekeeping (CE-6). `kind: abandoned` is built (CE-6, G-W11's repair aside). |
| 16 | Evidence and plan docs | §7.2 | EXISTING CE-27 (built) | `docs/evidence/`; `ops.py::doc_freeze` | `doc freeze` freezes an ACTIVE-PLAN doc on close. |
| 17 | Archive | §7.3 | EXISTING CE-27 (built) | `ops.py::doc_archive`; `archive.py::freeze` | Archive operation with ARCHIVED line. |
| 18 | Tests and proofs | §2 | EXISTING CE-1 (built) | `pytest -q` gate; `criterion` marker in `pyproject.toml` | The gate exists; criterion claims are checked by G-T2 (CE-25). |
| 19 | Trace and existence guards | §8.2 | EXISTING CE-14 (built) | see guards table | G-T5 has its own DEFERRED row. |
| 20 | Doc and working-state guards | §8.3, §8.4 | EXISTING CE-14 (built) | see guards table | The guards table carries each. |
| 21 | Verification state | §8.5 | EXISTING CE-17 (built) | `gate.py` run ledger; `gate run`, `gate status`; `gate.py::check_commit` | G-V2 is deferred (its own row). |
| 22 | Scratch | §2 | PROSE-ONLY | global `CLAUDE.md` § `.scratch/`; optional `.scratch` route in `context.toml` | A throwaway area needs a rule (gitignored, evidence out the same hour), not a tool. |
| 23 | Memory | §2, §6.7 | PROSE-ONLY | Claude Code auto-memory, outside the repo; FRAMEWORK §6.7's promotion table (a lesson is promoted to a contract rule or pruned) | A rule, no tool: memory sits outside the repo; promotion is the owner's call (CE-29 log). |

## Procedures (FRAMEWORK §5.6, §6.1 to §6.13)

| Procedure | § | Class | Home | Reason |
|---|---|---|---|---|
| Owner digest | §5.6 | EXISTING CE-28 (built) | `working.py::Engine.session_close` (1 to 7 line summary, built) | The digest is built; the cross-repo question index and its nag are not. |
| Session start | §6.1 | EXISTING CE-2 (built) | `working.py::Engine.session_start`, `Engine.orient`; the SessionStart hook | Built. The tier-1 sync pass and its lock are deferred (CE-277, CE-135 ruling 1a). Un-defer: the sync pass is built or the owner drops it. |
| Intake | §6.2 | EXISTING CE-25 (built) | `Engine.record_new`, `Engine.amend`, `ask answer`, `criterion new` | Steps 2 to 6 (goal link, criteria, census) need the intent chain. |
| Clean close | §6.3 | EXISTING CE-2 (built) | `Engine.session_close`, `Engine.banner_set`, `hk_expire_batons` | Built; the ordered steps are in `docs/runbooks/procedures.md`. |
| Pause | §6.4 | EXISTING CE-2 (built) | `Engine.session_pause`; `pause open` / `pause resume` | Built. |
| Decision recording | §6.5 | EXISTING CE-5 (built) | `ops.py::decision_accept`, `ops.py::decision_supersede`; `store.py::ACTOR_RE` | CE-193 and CE-216 refine. |
| Delegation and build rounds | §6.6 | EXISTING CE-26 (built) | `docs/runbooks/fan-out.md`; `plugin/agents/` (lead, builder, reader) | CE-220, CE-228, CE-262 refine (CE-228 and CE-262 wait on ASK-67). |
| Promotion and demotion | §6.7 | EXISTING CE-27 (built) | `ops.py::doc_freeze`, `ops.py::doc_archive` | The table is checked by nobody; archive and freeze have no operation. |
| Push and CI | §6.8 | EXISTING CE-10 (built) | `.github/workflows/gate.yml`; `gate run --push` | CI runs the gate; the watcher is a plugin agent. |
| Bootstrap | §6.9 | EXISTING CE-15 (built) | `bootstrap.py`; `init` | CE-15's brief names bootstrap (§6.9) and adoption (§11). |
| Humans outside the rituals | §6.10 | EXISTING CE-12 (built) | `ledger.py::foreign_commits`; trailers: `CLAUDE.md` § Rules | CE-255 is a P2 redesign (a refinement). |
| Housekeeping | §6.11 | EXISTING CE-6 (built) | `working.py::Engine.hk_run` (tiers 0 and 1) | `hk.ratchet` is deferred with G-V2 (CE-168; see its Operations row). |
| Keeping FRAMEWORK current, AAR | §6.12 | DEFERRED | `CLAUDE.md` § Rules (DEC-19, US-12) | Keeping FRAMEWORK current is the rule in `CLAUDE.md` § Rules (DEC-19); the AAR and the periodic review are triggered by the owner by hand, who said "i don't need it built right now" (US-12, amended 2026-10-15c; CE-90). Un-defer: the owner asks for them built. |
| Rollback and close | §6.13 | DEFERRED | `docs/runbooks/procedures.md` § Rollback and close is the by-hand procedure | The engine operation is deferred (DEC-322, CE-215). Un-defer: the first by-hand rollback, or the owner asks (CE-215). |
| Rerank (the sprint) | §6.14 | EXISTING CE-99 (built) | `docs/runbooks/procedures.md` § Rerank | A by-hand procedure the runbook carries; the board is its record. |

## Guards (FRAMEWORK §8.0, §8.1 to §8.5)

| Guard | § | Class | Home | Reason |
|---|---|---|---|---|
| G-I1 | §8.1 | NEW CE-25 | none | Needs charter goal ids. |
| G-I2 | §8.1 | NEW CE-25 | `[kinds.story]` schema covers part | Story actor/date/status are schema keys; the `unconfirmed` actor rule is not checked. §11.1 minimum set. |
| G-T1 | §8.2 | NEW CE-25 | none | Needs criteria as data. §11.1 minimum set. |
| G-T2 | §8.2 | NEW CE-25 | `criterion` marker exists, unchecked | §11.1 minimum set. |
| G-T3 | §8.2 | EXISTING CE-14 | none | Existence check over normative prose. |
| G-T4 | §8.2 | DEFERRED | none | §11.2 trigger "the spec makes structural claims" not hit. Un-defer: the first pinned structural claim. |
| G-T5 | §8.2 | DEFERRED | none | §11.2 trigger "the suite is large" not hit; the hand sabotage rule (DEC-11, `CLAUDE.md` § Sabotage rule) covers it until then. Un-defer: CE-34's trigger. |
| G-T6 | §8.2 | NEW CE-25 | none | Needs criteria refs as data. |
| G-T7 | §8.2 | DEFERRED | none | Comes with the deviation register (component 5); un-defer with it. |
| G-D0 | §8.0 | EXISTING CE-21 | none | Contract `framework:` against the engine version. |
| G-D1 | §8.3 | EXISTING CE-14 | none | Caps with provenance. |
| G-D2 | §8.3 | EXISTING CE-14 | partial: `store.py::Store.ids_in_use`; `tests/test_store.py::test_ids_count_closed_and_legacy_records_and_are_never_reused` | Allocation never reuses an id (CE-1); no at-rest uniqueness lint. |
| G-D3 | §8.3 | EXISTING CE-14 | none | Links and `file::symbol` resolve. |
| G-D4 | §8.3 | EXISTING CE-14 | none | Liveness near the top. |
| G-D5 | §8.3 | EXISTING CE-14 | none | Typed counts. |
| G-D6 | §8.3 | EXISTING CE-5 | none | The decision index is CE-5's; its check is regeneration equality. |
| G-D7 | §8.3 | EXISTING CE-14 | none | Signal budgets. |
| G-D8 | §8.3 | EXISTING CE-14 | none | `banner set` stamps one key at write time; no at-rest check. |
| G-D9 | §8.3 | EXISTING CE-14 | none | Provenance on tuned config. |
| G-D10 | §8.3 | EXISTING CE-1 (built) | `store.py::Store.body_problem`; `tests/test_store.py::test_editing_an_append_only_body_fails_lint_and_amend_passes` | Built in `682b0fc`. |
| G-D11 | §8.3 | EXISTING CE-1 (built) | `store.py::Store.lint_bundles`; `tests/test_store.py::test_an_md_without_type_in_a_bundle_directory_fails_lint` | Built in `682b0fc`; the index list shape is not checked. |
| schema | §8.3 | EXISTING CE-1 (built) | `store.py::Store.lint`; `tests/test_store.py::test_a_new_record_that_breaks_its_schema_is_refused_and_nothing_is_written` | Built in `682b0fc`. |
| G-R1 | §8.3 | EXISTING CE-8 (built) | `working.py::Engine.lint_routes`; `tests/test_working.py::test_routes_print_and_a_missing_routed_path_fails_lint` | Built in `d5c36be`. |
| G-W1 | §8.4 | EXISTING CE-2 (built) | `working.py::Engine.lint_working`; `tests/test_working.py::test_a_banner_older_than_the_newest_close_fails_lint` | Built in `eef8fdc`. |
| G-W2 | §8.4 | EXISTING CE-2 (built) | `Engine.lint_working`; `test_working.py::test_more_than_two_pauses_in_a_row_fail_lint` | Built in `eef8fdc`. |
| G-W3 | §8.4 | EXISTING CE-2 (built) | `Engine.lint_working`, `Engine.expire_batons`; `test_working.py::test_a_baton_older_than_two_sessions_fails_lint_and_housekeeping_files_a_task` | Built in `eef8fdc`. |
| G-W4 | §8.4 | EXISTING CE-2 (built) | `Engine.lint_working`; `test_working.py::test_state_and_status_disagreeing_fails_lint` | Built in `eef8fdc`. |
| G-W5 | §8.4 | EXISTING CE-2 (built) | `Engine.lint_working`; `test_working.py::test_tier_caps_fail_lint` | Built in `eef8fdc`. |
| G-W6 | §8.4 | EXISTING CE-2 (built) | `Engine.session_close`, `Engine.lint_working`; `test_working.py::test_the_newest_close_needs_its_receipts_at_rest` | Built in `eef8fdc`. |
| G-W7 | §8.4 | EXISTING CE-14 | partial: `working.py::BOARD_OWNED` refused by `task set` | Write-time refusal is built; the at-rest check against the op log is not. |
| G-W8 | §8.4 | EXISTING CE-2 (built) | `Engine.session_close`; `test_working.py::test_close_refuses_while_an_overdue_question_is_unraised` | Built in `eef8fdc` (write-time refusal). |
| G-W9 | §8.4 | EXISTING CE-6 | none | Comes with `hk.close`. |
| G-W10 | §8.4 | EXISTING CE-6 (built) | `working.py::Engine.hk_run`; `tests/test_housekeeping.py` | Counted into `hk run`'s reply, capped by `[housekeeping] max_writes` (AC-177). |
| G-W11 | §8.4 | DEFERRED | none | Its window is to be measured in the §8.0.3 trial (CE-7). Un-defer: the trial reports; stub repair itself is CE-6. |
| G-V1 | §8.5 | EXISTING CE-17 (built) | `gate.py` run ledger keyed on the scope's content id; `gate.py::check_commit` refuses a code path until green | Run ledger and tiles. |
| G-V2 | §8.5 | DEFERRED | none | §11.2 trigger "the suite is large" not hit. Un-defer: a suite whose drops go unnoticed. |
| G-V3 | §8.5 | EXISTING CE-135 (built) | `lock.py::RunLock` through `gate.py::_run_lock` | The background-agent lock is deferred with the sync pass (CE-277). Un-defer: the sync pass is built or the owner drops it. |
| G-V4 | §8.5 | PROSE-ONLY | global `CLAUDE.md` § Assurance traps; `CLAUDE.md` § Gate | Exit-code hygiene is how a command is typed; a rule, not a tool. |
| G-M1 | §8.5 | EXISTING CE-8 (built) | `tests/test_repo_records.py::test_this_repos_records_pass_lint` | Built in `c96ec5b`: lint runs inside the gate on this repo's records. |

## Operations (FRAMEWORK §8.0.2)

| Operation | Class | Home | Reason |
|---|---|---|---|
| hk.ratchet | DEFERRED | none | No ratcheting floor until G-V2's (§8.5); CE-168 holds both. Un-defer: G-V2's floors. |

## Totals

Not counted here: `context-engine coverage` generates them, with each item's status, from the
spec, this map, the board, lint and the engine's registry, on demand (CE-141).

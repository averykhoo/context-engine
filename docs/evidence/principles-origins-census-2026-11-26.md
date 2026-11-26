# Principles origins census, 2026-11-26

FROZEN 2026-11-25a (dated 2026-11-26). On the owner's "Lmk which are to be recorded reasoned" (DEC-348 amendments), one sonnet census agent (251k tokens) searched the archived FRAMEWORK copies, decisions, stories, evidence, the ledger, the global CLAUDE.md and the zanzibar and audio-workspace repos for the incident behind each of P1-P19 and the sabotage rule. Agent findings, not owner words; two quotes spot-checked first-hand by the coordinator (P5 audio-workspace docs/decisions.md D-42, P11 zanzibar docs/subagent-fanout-runbook.md). Every cite is re-verified before it enters the spec (the why-file task).


## P1 One home per statement
- Verdict: READ (weak-to-medium; the same ZT-P3-5 incident is cited for P5).
- Origin: zanzibar docs/README.md §1 (2026-08-16 redesign). Argument: "Duplication is not redundancy — the copies rot independently, and the reader cannot tell which one is live."
- Incident 1 (zanzibar docs/gate-runbook.md ~line 281, 2026-08-11): "on 2026-08-11 it still said `MIN_CONF_ALL` 465 and `MIN_TESTS_ALL` 762 while the tree was at 494 and 857. That is `ZT-P3-5` ... recurring in a doc that ... has no generator" (a restated copy rotting).
- Incident 2 (zanzibar docs/history/handoff-redesign-2026-08.md ~line 280, 2026-08-16): "Without this the two boards drift apart" (design-time argument, not an incident).
- Also: v0.1 cites audio-workspace CLAUDE.md "§ Where the authority lives: This table is a POINTER and nothing more." (rule, no incident).

## P2 Every artifact declares how it changes + its liveness
- Verdict: READ (medium). Two separate properties: change mode (replaced/append-only/generated/stamped) and liveness (LIVING/ACTIVE-PLAN/FROZEN).
- Incident 1 (zanzibar docs/history/handoff-redesign-2026-08.md §1, measured 2026-08-16): "**The growth mechanism is append-layering**: updates arrive as new dated layers instead of edits in place, so the same fact is stated 3-4 times" => the "Boards replace; ledgers accrete" rule (§2 item 2).
- Incident 2 (zanzibar docs/README.md §2 "Freeze at landing"): "A design doc that still says 'nothing in the repo was modified' months after the leg landed is the failure this rule prevents." (undated, unnamed doc: UNCLEAR as an incident.)
- Incident 3 (zanzibar docs/README.md §2, "Not yet adjudicated", measured 2026-08-29): "a set of always-living docs declares no state at all ... `formal/README.md`, `formal/CORRESPONDENCE.md`..." (a violation, not a harm).
- Also: ACTIVE-PLAN exists because "live scope docs sit under formal/history/ for filing reasons" (README §2); "stamped" mode (batons/pause records) arose in this repo (US-8, DEC-14), not searched.
- Searched: zanzibar docs/README.md, handoff-redesign; not searched: intervals/adhoc LIVING/FROZEN origins.

## P3 Stable ids, never reused or renumbered; an id is cited only once it exists or is reserved
- Verdict: READ for the "cite only once it exists/reserved" clause; REASONED for the core "never reuse / never renumber / cite keys not lines" (the core is argued in the redesign, no incident of harm found).
- Core (zanzibar handoff-redesign-2026-08.md §2 item 5, 2026-08-16): "Ids are carried forward forever and never reused — B1, P3, ZT-P3-5, R6-4 are cited from append-only ledgers, frozen archives, and test docstrings, so the board must keep them." (argument, no incident.)
- Near-incident that the rule caught (zanzibar docs/history/session-log.md ~l.9226, ~2026-09): "I first filed the new row as `P16`, **which already exists** ... ids are never reused, and `task.py new` refused it." (an application of the rule, not its origin.)
- Clause incident (context-engine docs/evidence/adhoc-feedback-2026-10-21.md items 31-32, 2026-10-21, adhoc AD-16): item 31 "a batch of linked tasks cited each other's ids before the ids existed" and item 32 "agents draft records with a literal `DEC-<NEW>` placeholder ... AD-16's 2026-10-19a log entry, which is append-only, guesses instead: 'DEC-82 if numbered so'. The guess held. Nothing mechanical stops a placeholder or a wrong guess from being committed." => CE-105 `id_reserve`, CE-119 (docs/evidence/engine-feedback-2026-11-17.md F19).
- Not searched: origin of "one standard id form" (CE-n DEC-n etc.); the 2026-10-08 id-prefix collision check (DEC-7, "zero collisions") is a design check, not an incident.

## P4 Provenance (who / when / how known: READ/REASONED/UNVERIFIED)
- Verdict: READ (medium; the labels come from an owner instruction, the harm shown is wrong agent claims).
- Origin of the labels: zanzibar CLAUDE.md "SCOUTING IS A DELIVERABLE" (user instruction 2026-09-13g): "Label every claim by provenance: first-hand READ, REASONED, or UNVERIFIED, naming the agent/probe. A subagent report is evidence, not a finding." Session-log "## 2026-09-13g" (docs/history/session-log.md l.6371-6376): "Two nine-agent sweeps (~2M subagent tokens) are reconciled ... every claim tagged READ / VERIFIED / REASONED / UNVERIFIED, contradictions between agents recorded rather than averaged".
- Incident 1 (same entry title, 2026-09-13g): "two standing claims on the row are REFUTED" and "the false `## Traps` paragraph struck and replaced in place" (a stale/false claim on a board row).
- Incident 2 (zanzibar docs/history/session-log.md "## 2026-09-18", l.4954-4960): "the flag two agents put on it was wrong ... Both finder agents returned `is_wrong_answer_bug: true`; all four skeptics said false. Reconciled, not averaged".
- Note: "who" with model id for agents (actor vocabulary) came from this repo (DEC-?; global CLAUDE.md `CE_ACTOR`); adhoc-feedback-2026-10-21.md item 35: "`CE_ACTOR` is free text, so the same agent signs under several names." and item 24 "a decision taken on the owner's delegation is stamped as the owner's" (READ for the who clause).

## P5 Derivable numbers generated; measurements dated
- Verdict: READ.
- Incident 1 (zanzibar CLAUDE.md "no figures here" bullet, 2026-07/08): "a count in this file once understated the suite by hundreds of tests within weeks (`ZT-P3-5`)".
- Incident 2 (zanzibar docs/gate-runbook.md ~l.281, 2026-08-11): "it still said `MIN_CONF_ALL` 465 and `MIN_TESTS_ALL` 762 while the tree was at 494 and 857."
- Incident 3 (zanzibar docs/README.md §1, enforced 2026-09-08, task TK58): "it was prose-only for the eight months before that, which is why `ZT-P3-5` kept recurring". Also FINAL_REVIEW.md:104 "263 and 326 conformance tests and BOTH 19 and 15 corpora (`ZT-P3-5`, 2026-07-26)".
- Incident 4 (the "measurements may be typed with a date" half; audio-workspace docs/decisions/D-42, decided 2026-07-30, actor "unrecorded"): "this round found `docs/testing-runbook.md` asserting 974 node tests against a tree measuring 1020, while `HANDOFF.md` — edited in the same round — declared the runbook 'the most reliable numeric source in the repo … do not fix it back'. Undated staleness had been promoted to an instruction to trust it." Owner words quoted there: "Old info is better than no info, but then a timestamp would be helpful."
- Strongest overall for P5: Incident 4 (dated, names both numbers) or Incident 2.

## P6 Cap the growing dimension, target the mechanism, give an exit
- Verdict: READ (strong).
- Incident 1 (zanzibar docs/history/handoff-redesign-2026-08.md §1 "Diagnosis (measured 2026-08-16)"): "`HANDOFF.md` is **979 lines** and still growing (+13 during the redesign discussion itself)... **The growth mechanism is append-layering**: updates arrive as new dated layers instead of edits in place, so the same fact is stated 3-4 times at different ages". Also "formal/HANDOFF.md: same disease, 1005 lines — its line 3 still claims '~250 lines top to bottom.'"
- Incident 2 (audio-workspace docs/decisions/D-221, 2026-09-20): "`CLAUDE.md` at **39,961 of the 40,000-unit ceiling** ... The growth had moved into the prose, **which nothing caps** ... mandate 4 alone was 5,183 — 13% of the entire file". "The general lesson: a guard bounds what it measures, and the growth moves to what it does not." (the exact P6 first bullet.)
- Incident 3: FRAMEWORK-v0.1.md §1 P6 (2026-10-07): "a 1.77 MB `decisions.md` (audio-workspace); uncapped `CLAUDE.md` files (zanzibar, 45 KB and growing ~4 KB a week)"; "session logs kept inside HANDOFF (intervals, adhoc)". The v0.1 audits (A-zanzibar.md etc.) are not on disk (the PycharmProjects/.scratch/context-framework dir does not exist), so these numbers are cited-not-verified here.
- Incident 4 (audio-workspace docs/decisions/D-157, owner, 2026-09-03): "`HANDOFF.md` was 4463 lines. The section headed 'the board — start here' was **1238** of them, of which the ranked open list was **229** — you scrolled past **830 lines of finished rounds** to reach the list the heading points at." and "It was not being followed" (the owner's rule that HANDOFF is volatile and finished work moves to a log).
- Not found: the "no exit path" incident for intervals/adhoc HANDOFF session logs (audit reports gone). Also v0.1 §0.2 cites "D-157 ... 'because three doc warnings lost'": that phrase is NOT in D-157 or anywhere in audio-workspace/*.md (grep), so that attribution is unverified.

## P7 Schema+cap, guard for every rule, guards shown to fail; guard the guards
- Verdict: READ (strong; several incidents).
- Incident 1 (zanzibar git 49b97a5, commit message, 2026-07-27): "Three arcs, one theme: assurance steps that failed by PASSING." ... "tests/ (762 tests ...) was OUTSIDE verify.sh entirely" ... "`theorem graph_correct : True := trivial` built, carried no sorry token, and audited clean".
- Incident 2 (zanzibar docs/sabotage-procedure.md, Why table, commit 7fce0f1 2026-07-29): "`HYPOTHESIS_SEED` fuzz sweep | six seeds | ran the **same** seed six times"; "BoolStarBridgeParityMachine ... ran the graph index ... on ZERO boolean draws, ever ... it fuzzed 3-way and reported green for its whole life. FIXED 2026-08-10".
- Incident 3 (the "guard the guards / floor" clause; zanzibar docs/history/tasktool-proof-2026-08.md l.80-82, FROZEN 2026-08-29): "it shipped at `5`, which left 94 files of slack, and `rm -rf tasks/closed` destroyed 58% of the corpus while lint printed `clean (10 checks, 42 task file(s) parsed)`, exit 0."
- Also: v0.5 P7 room/write-time/rest-time structure is owner words (2026-10-08, quoted in FRAMEWORK-v0.5.md ~l.169): "a place for everything and everything in its place is a good plan, but that place needs to have the space for the thing and checks that run on the things inside" (design statement, no incident).
- "Each guard's docstring says what it does NOT check": audio-workspace requirementsFreshness.test.ts "It does NOT claim to catch semantic drift" (rule, no incident found).

## P8 Owner attention is the scarcest resource (who-decides test; ration what is raised)
- Verdict: READ for "ration what is raised"; the core "agents decide engineering calls" is an owner instruction (words, not an incident).
- Core (zanzibar CLAUDE.md "## Who decides (user instruction, 2026-09-12b)"): "The user does not read or write Lean proofs and is not going to. All key architectural decisions ... are DELEGATED to the model. Do not hand a Lean-shaped choice back to the user". (instruction; no recorded failure behind it found.)
- Incident 1 (zanzibar docs/history/session-log.md "## 2026-09-22 — `## Still owed` had no checker and became a backlog; `ASK-*` is the new user-question channel", FINDING 1): the user-decision badge "had decayed ... Censused first-hand: of four live uses, the two in `HANDOFF.md` had decayed into meaning 'see also' ... zero live correct uses."
- Incident 2 (audio-workspace docs/context-engine-feedback.md item 3, 2026-11-06): "ASK-97..ASK-106 (filed 2026-11-05a) all kept the `ask new` template's placeholders ... Each question was one title line. Before the owner could answer, session 2026-11-06a/b sent read-only subagents to rebuild the context from the tasks and the code, about 135k tokens per agent." (cost of an unrationed/uncontextualised question; led to US-24.)
- Incident 3 (adhoc-feedback-2026-10-21.md item 24, 2026-10-19): "DEC-80, DEC-81 and DEC-82 all carry `actor: owner`, and each body says 'Ruled by fable on the owner's delegation'. No field records who ruled under a delegation." and "fable's entire ruling sits inside what reads as the owner's words" (who-decides provenance harm; led to `ruled_by`).
- Not found: a quote of the owner saying attention is scarce (searched US-*, DEC-10, DEC-12).

## P9 Skip what can be recovered; never skip what would be lost
- Verdict: READ for "never skip" items, as near-misses/losses recorded AFTER the principle was written (v0.1, 2026-10-07); the principle's own origin (zanzibar's two-session baton rule, per v0.1 §6.4) is design. The "owner is fine with the full ritual being skipped" half is an owner statement (v0.1 §6.4: "The owner is fine with the full ritual being skipped when the work continues next session.").
- Incident 1 (docs/evidence/adhoc-feedback-2026-10-21.md item 22, adhoc, 2026-10-17..19): "The owner's delegation words existed only in the working tree from 2026-10-17 19:07 to 2026-10-19 10:33." (session 2026-10-17a died; "2026-10-17a's four op lines ... were never committed").
- Incident 2 (same file item 19, 2026-10-17): "session 2026-10-17a died when the laptop ran out of commit memory ... This item transcribes the forensic note, `.scratch/ad16-r1/forensics.md`, which is gitignored, so this item is its only tracked copy." Item 21: "That makes two session deaths between 2026-10-14 and 2026-10-17, and neither was closed or paused."
- Incident 3 (same file item 21, 2026-10-14d): "work was 'on branches ultra/AD-5, ultra/AD-1, ultra/AD-2 (uncommitted, worktree wf_85ee98e5-d4c-4) ... and in .scratch/ultra-14d/'".
- Not found: an incident behind the "pause marker" rule in zanzibar (the baton rule); zanzibar docs/README.md has no "baton" hit. The v0.1 audits (A-zanzibar.md) are not on disk.

## P10 Evidence into a tracked file the same hour
- Verdict: READ (strong).
- Incident 1 (zanzibar docs/history/scratch-salvage-2026-10-05.md, FROZEN 2026-10-05): "The `.scratch/` directory (285 files ...) was swept ... (its report counted 154 SUPERSEDED, 128 DERIVABLE, 3 SALVAGE, 0 UNCLEAR)" and, for one of the three: "Tracked before this file: only the verdict, 'ACCEPT, with an independent literal revert' ... The per-mutation table and its two GREEN results existed only in `.scratch/`."
- Incident 2 (zanzibar docs/promote-next-triage-2026-10-03.md l.24-27): "Their probe scripts sat in the gitignored `.scratch/promote-next/` and are not preserved, so the probe RESULTS recorded here are the only copy."
- Incident 3 (zanzibar docs/ledger/session-log.md l.32): "Owner: pick a TK-43 draft in .scratch/s25a/tk43-drafts.md (gitignored, only copy)".
- Origin of "same hour": zanzibar CLAUDE.md "SCOUTING IS A DELIVERABLE, NOT A BYPRODUCT (user instruction 2026-09-13g)": "The measurement lands in a TRACKED file the same hour it is made ... not `.scratch/`".
- Also zanzibar session-log l.510 (date not read): a script `rm -rf` "on its parent. That deleted the session scratchpad." (UNCLEAR; no detail read.)

## P11 Delegate reading for context; parallel building only with disjoint ownership; judgement stays with the session
- Verdict: READ (strong).
- Incident 1 (zanzibar docs/subagent-fanout-runbook.md, "Written 2026-08-10, immediately after a fan-out audit **failed in a way that lost almost everything it had done**" ... "**Outcome: 32 of 278 agents completed. The verify and synthesis phases never ran at all.** 26 audits landed out of ~200. The run died on the session token limit."). Origin of "every agent persists to its own file" and "scope a fan-out".
- Incident 2 (same file, "The third fan-out (2026-09-06) — verification RAN, and was thrown away anyway", Fault 3): "the verify phase completed, and the orchestrator never read it" (an agent report not read = judgement not kept; l.216-226).
- Incident 3 (zanzibar session-log "## 2026-09-18", l.4954-4960): "Both finder agents returned `is_wrong_answer_bug: true`; all four skeptics said false. Reconciled, not averaged" (a report is evidence, not a finding).
- Incident 4 (this repo, docs/ledger/session-log.md "## 2026-10-23a · kind: close", l.1551): "AAR: worktree builders' gates were partly false greens (subprocess tests ran the main tree's editable install); trust only gates run on main."
- Incident 5 (adhoc-feedback-2026-10-21.md item 6, 2026-10-16/17): "the haiku babysitters did not babysit (round 1). Both watchers returned within about a minute ... AD-19's sonnet write-up agent waited out the run itself: 44 min, 143k tokens" (cost of the cheap tier).
- Housekeeping exception: DEC-129/DEC-136..145 (hk) are design; not searched for incident.

## P12 Concurrency is normal; commit by path; never git stash in a shared tree
- Verdict: READ (medium; one verified near-collision, the "27 files" detail unverified).
- Incident 1 (zanzibar docs/history/session-log.md l.1384-1385, 2026-10-07, VERIFIED with git: 578d5f4 17:12:05, e8b340b 17:14:36): "A concurrent session committed `e8b340b` (context-framework audit, `HANDOFF.md` + one doc) on top of `578d5f4`, unpushed. Its `HANDOFF.md` lines were kept. This session commits by path only." (FRAMEWORK v0.4/0.5 add "another session's commits absorbed 27 uncommitted files": NOT verified; git shows the nearest commit b1f8c3c 15:26 touching 29 files.)
- Incident 2 (zanzibar session-log "## 2026-09-13g" l.6338-6345, 2026-09-13): "The session opened by finding step 3b already half-done and ungated. The previous session's background workflow was *still running* when this one started, and had landed plan steps 1-2 uncommitted. The first `verify.sh lean` came back `EXIT=1 / build failed` ... that workflow's bare `lake build`, mid-write of the `.olean`."
- Incident 3 (this repo, adhoc-feedback-2026-10-21.md item 22, 2026-10-19): "`commit` takes 'the op lines still uncommitted', whoever wrote them. With two live sessions on one tree, one session's commit would carry the other's op lines." (a risk found, not an incident; it was harmless since the other session was dead.)
- "never git stash": the stash rule's recorded origin found is autocrlf (zanzibar session-log l.4466 "never `git stash` / `git checkout --`, because `core.autocrlf` rewrites LF -> CRLF on the way back"), NOT shared-tree swallowing; audio-workspace docs/runbooks/fan-out.md:93 asserts "in a shared tree it swallows another session's work (P12)" without an incident. So the stash clause is REASONED.
- The owner's "running sessions in parallel is a goal to build toward" (owner, 2026-10-07, FRAMEWORK-v0.4 l.187) is a goal statement, not an incident.

## P13 Behaviour claims are checked against the code, never the decision log
- Verdict: READ (strong, a clean incident).
- Source: audio-workspace docs/decisions/D-174-five-renames-the-owner-unparked-and-the.md (decided 2026-09-06): "D-173 rewrote FR-23 with a warning block stating 'the implementation does not match this yet, and that is a DEFECT' ... **None of that was true on the day it was written.** D-147 BUILT (c) fixed it on **2026-09-01**, five days earlier." and "The rewrite inherited a stale claim from a stale source and promoted it into the requirements doc as current." and "**Neither guard could see it.**" and the rule: "*rewriting a requirement against the decision log is not the same as checking it against the code.*"
- Also: the same file says three other documents carried the same dead claim (docs/issues/enrichment-one-pipeline/PRD.md, HANDOFF.md, mock_api_backend/app/routes.py).
- Related: zanzibar docs/README.md/CLAUDE.md "A proof that describes something other than the shipped code is a proof of nothing (formal/CORRESPONDENCE.md §8)". (rule.)

## P14 Honesty norm: criteria/goldens/oracles never edited to make a test pass
- Verdict: REASONED (no recorded incident found). It is an owner-adjudicated house rule.
- Source (zanzibar formal/HANDOFF.md "## House rules (non-negotiable, user-adjudicated)" rule 1): "**Honesty norm.** Never fake a proof, never postulate the thing being proven ... Never edit a golden/oracle/snapshot to make something pass." and zanzibar CLAUDE.md "Who decides" (2026-09-12b): "If the two backends disagree, **the default assumption is that the Python is wrong and should be fixed** — not that the Lean fragment should be narrowed ... and not that a golden or oracle result should be edited to match."
- Near-miss, deliberately refused (zanzibar session-log "## 2026-09-13g", l.6366-6369, 2026-09-13): "A three-line alternative route existed and was deliberately REFUSED: its provider narrows the Lean fragment below what the Python compiler accepts, the wrong direction". (a refusal of a shortcut, no harm done; application not origin.)
- Searched without finding an incident: zanzibar docs + session-log (patterns: make it pass, golden edited/regenerated, weakened test), audio-workspace CLAUDE.md/decisions/testing-runbook, context-engine decisions/evidence/ledger (P14, honesty norm), global CLAUDE.md. Possibly the owner remembers an unrecorded case ("agent loosened an assertion").
- Related, not the same: audio-workspace D-33: "Two claims fixed by strengthening the test, not weakening the sentence".

## P15 Design for an agent that starts with no context
- Verdict: READ for the "stamped with what it is true for" clause; REASONED for the umbrella (the owner named an existing pattern).
- Naming event: DEC-12 (owner, 2026-10-08): the owner asked "designing for context clears? or designing for handoffs?" and "yup so any agent that starts with no context". DEC-12 body: "P15 names a principle the existing design already followed (P4, P5, P9, P10, P12, `orient()`, batons, G-V1) and changes no mechanism." => the umbrella is REASONED/naming.
- Incident for the hash-stamp clause (zanzibar git dbf51eb, 2026-08-16, commit message): "verify.sh left no trace of having run ... So 'were the nine tile phases run, and do they apply to the code in front of me?' was carried across sessions by memory, as HANDOFF.md's `Still owed:` line." and "pytest's .pytest_cache/v/cache/lastfailed is CUMULATIVE ... all six of its entries today name node ids that no longer exist".
- Incident for a fresh reader acting on a stale note (zanzibar session-log "## 2026-09-22", l.3465-3471): "The `P6` bullet called the four ... verdicts 'reasoned, never kernel' — contradicted by `P6`'s own ... log entry ... Seven days stale when read: a session trusting the note over the row would have re-derived a settled blocker."
- Incident for "cannot tell whether another session is live" (adhoc-feedback-2026-10-21.md items 1, 21, 25, 2026-10-16..19): "That makes two session deaths between 2026-10-14 and 2026-10-17, and neither was closed or paused." and "the owner had to ask: 'Is the stuff from that session done? Can you close that session?'"

## P16 Every programmatic process has a by-hand fallback
- Verdict: REASONED (an owner-supplied precaution; no incident behind it).
- Source 1: docs/stories/US-11 (owner, 2026-10-08): "I think we need to document the working rituals somewhere as a sort of fallback in case the place we want to use this context framework doesn't have python. So everything the engine does should be doable (albeit painfully and expensively) with rituals". Amendment 2026-10-08e: "so if the engine fails or errors the agent will know what the correct action or answer was and why, and be able to fix the engine".
- Source 2: DEC-20 (owner, 2026-10-09): "framework.md should mention ritual based fallbacks for programmatic processes. think of it as a sort of business continuity". No failure is cited in DEC-20.
- Later uses of the fallback (post-origin, so not a motivating incident): docs/evidence/adhoc-trial-score-2026-10-21.md §3 row 5: "An owner answer given through the chat tool needed a hand-built `record new decision`."; docs/evidence/ce167-zanzibar-cutover-2026-11-03.md l.63: "doc freeze refuses a log that has no liveness line ... I wrote the FROZEN line by hand per manual-mode. Fix: let freeze write that line itself." Also claude-code-hooks-2026-10-13.md l.29: "a failing `orient` hook is quiet; the contract still needs its 'run orient' fallback." (design finding.)

## P17 Design for safety
- Verdict: IMPORTED. Source: docs/stories/US-14 (owner, 2026-10-10): "i just discovered the idea of design for safety and design for maintainability (from architecture). design for safety is an actual law ... DESIGN FOR SAFETY) REGULATIONS 2015".
- Local motivating datum (not an incident): FRAMEWORK-v0.5.md ~l.309 "the `Session:` commit trailer, as a written rule, held on 2 of 25 commits (counted 2026-10-09); CE-22 moves it up the ladder." This is a READ example for the *ladder* (rung 4 individual rules fail), used as the worked example.

## P18 Design for maintainability (F.A.M.E.)
- Verdict: IMPORTED. Source: docs/stories/US-14 (owner, 2026-10-10): "dfm is a bca thing (https://www1.bca.gov.sg/...design-for-maintainability/) that makes things maintainable." and "Add the principles too, and the FAME acronym ... if something goes wrong with the process we can re-derive the intent from the principles".

## P19 Green gate is the whole release decision
- Verdict: READ (a recorded gap, not a failure; the owner's stated wish is the driver). The earlier-assumed ci-divergence doc is a different principle (see note).
- Source 1: audio-workspace docs/context-engine-feedback.md item 2 (2026-11-06): "the framework has no such principle ... a manual-only check or a hand-run smoke driver can stand as an accepted residual (here the offline cold-reload smoke driver is run only by hand, and nothing re-runs it on a push)."
- Source 2: audio-workspace docs/decisions/D-407 (owner, 2026-11-06): "all tests should be as comprehensive as possible and always automated, so that i can have maximal confidence that any change made blindly, with no human playtest, can be pushed to prod ... as long as the gate passes". Story: context-engine US-20.
- Note on ci-divergence-2026-10-13.md: the incident there is "passed the gate locally (Windows 11 ...: `626 passed`) and was pushed; CI ... reported `3 failed, 623 passed`". That is a real incident, but it is about a green gate that was not the CI gate (the local gate != the release gate). It supports P19's "the gate is the whole release decision" only indirectly (a gate that differs from the CI check is a false green); it is the origin of CLAUDE.md "run CI's job on Linux before push" (CE-67, US-18), not of P19's human-check clause. Suggest citing it as secondary for P19 or as primary for a "local gate must equal CI gate" clause.

## P20 (proposed) Sabotage rule: no check believed until seen to fail
- Verdict: READ. Earliest recorded origin found: zanzibar commit 49b97a5, 2026-07-27 (git log -i --grep sabotage, first hit). Message: "Three arcs, one theme: assurance steps that failed by PASSING." and "Every check was verified by sabotage -- red, then green." The habit became a written procedure on 2026-07-29 (commit 7fce0f1): "The habit that produced every real finding of the last three sessions was living as prose inside one CLAUDE.md bullet." (so it pre-dates 07-29 as a habit; no earlier recorded incident than 07-27 found).
- Procedure doc: zanzibar docs/sabotage-procedure.md l.16 "An assurance step that fails by PASSING is this project's house failure mode." and l.61-62 "If step 3 does not produce red, you have not added a check. You have added a comment that costs CI time." (VERIFIED, file added 2026-07-29).
- Zanzibar catalogue (l.21-35): twelve checks "already in this repo, green, and trusted" that were hollow, e.g. "the whole `tests/` suite | 'the gate' | was **outside** `verify.sh` entirely".
- In this repo: DEC-11 (owner, 2026-10-08): "also i want the test sabotage rule to be in there somewhere" (mandate; no incident). The first own incident: docs/ledger/session-log.md "## 2026-10-08d · kind: close" summary (l.2928, VERIFIED): "Sabotage caught its own harness: a same-length edit ran stale bytecode and passed green. Fixed with a fresh cache per run; rule in CLAUDE.md." (a P20 incident, post-origin: the rule catching itself.)
- Further traps (post-origin): docs/evidence/adhoc-feedback-2026-10-21.md item 29 (2026-10-17 AD-22): "the first clean run imported `ad22_distance_probe.py` while a sabotage check had it temporarily rewritten"; same file item 13: "a subagent ran a non-script file through bash" (that one is the global-CLAUDE.md `bash <file>` trap, not sabotage).
- intervals tools/sabotage.py: added 2026-10-05 (git 076ad32, "T1: tools/sabotage.py, a sabotage engine on a private copy"), i.e. the rule was implemented in another repo before this one.
- audio-workspace: D-157 (2026-09-03) "because three doc warnings lost" (cited by FRAMEWORK-v0.1 §0.2 for mechanical refusal, see P-stance) and D-173/D-174 "house failure mode" (not opened).

## Summary

Searched 2026-11-26, read-only. Note: the v0.1 audit reports (A-zanzibar.md ... D-light-and-global.md, said to be in PycharmProjects/.scratch/context-framework/) are NOT on disk; v0.1 citations that depended on them are marked cited-not-verified. Nothing tracked was edited.

| P | headline | verdict | strongest source (path, date) | quote |
|---|---|---|---|---|
| P1 | one home per statement | READ (medium) | zanzibar docs/gate-runbook.md l.281, 2026-08-11 | "it still said `MIN_CONF_ALL` 465 and `MIN_TESTS_ALL` 762 while the tree was at 494 and 857" |
| P2 | declare change mode + liveness | READ (weak-medium) | zanzibar docs/history/handoff-redesign-2026-08.md §1, 2026-08-16 | "The growth mechanism is append-layering: updates arrive as new dated layers instead of edits in place, so the same fact is stated 3-4 times at different ages" |
| P3 | stable ids, never reused; cite only existing/reserved | MIXED: clause READ, core REASONED | docs/evidence/adhoc-feedback-2026-10-21.md items 31-32, 2026-10-21 | "AD-16's 2026-10-19a log entry, which is append-only, guesses instead: 'DEC-82 if numbered so'. The guess held. Nothing mechanical stops a placeholder or a wrong guess from being committed." (core: only the redesign's argument, 2026-08-16) |
| P4 | provenance READ/REASONED/UNVERIFIED | READ (medium) | zanzibar docs/history/session-log.md "2026-09-18", l.4954-4960 | "Both finder agents returned `is_wrong_answer_bug: true`; all four skeptics said false. Reconciled, not averaged" |
| P5 | derive numbers; date measurements | READ (strong) | audio-workspace docs/decisions/D-42, 2026-07-30 | "asserting 974 node tests against a tree measuring 1020 ... Undated staleness had been promoted to an instruction to trust it." |
| P6 | cap growing dimension, target mechanism, exit path | READ (strong) | audio-workspace docs/decisions/D-221, 2026-09-20 | "`CLAUDE.md` at 39,961 of the 40,000-unit ceiling ... The growth had moved into the prose, which nothing caps" |
| P7 | schema+cap, guard, guards shown to fail, guard the guards | READ (strong) | zanzibar git 49b97a5, 2026-07-27 (+ docs/history/tasktool-proof-2026-08.md l.80-82) | "Three arcs, one theme: assurance steps that failed by PASSING." / "`rm -rf tasks/closed` destroyed 58% of the corpus while lint printed `clean (10 checks, 42 task file(s) parsed)`, exit 0." |
| P8 | owner attention scarcest; who-decides; ration | READ for ration; core is an owner instruction | audio-workspace docs/context-engine-feedback.md item 3, 2026-11-06 | "ASK-97..ASK-106 ... Each question was one title line. Before the owner could answer ... subagents to rebuild the context ... about 135k tokens per agent." (core: zanzibar CLAUDE.md "Who decides (user instruction, 2026-09-12b)") |
| P9 | skip what can be recovered, never what would be lost | READ (post-hoc, weak-medium) | adhoc-feedback-2026-10-21.md item 22, 2026-10-17..19 | "The owner's delegation words existed only in the working tree from 2026-10-17 19:07 to 2026-10-19 10:33." |
| P10 | evidence into tracked file same hour | READ (strong) | zanzibar docs/history/scratch-salvage-2026-10-05.md | "The per-mutation table and its two GREEN results existed only in `.scratch/`." |
| P11 | delegate reading; parallel building only disjoint; judgement stays | READ (strong) | zanzibar docs/subagent-fanout-runbook.md, 2026-08-10 | "Outcome: 32 of 278 agents completed. The verify and synthesis phases never ran at all." |
| P12 | concurrency normal; commit by path; no stash | READ (medium; stash clause REASONED) | zanzibar docs/history/session-log.md l.1384-1385, 2026-10-07 (git-verified 17:12 / 17:14) | "A concurrent session committed `e8b340b` ... on top of `578d5f4`, unpushed. Its `HANDOFF.md` lines were kept. This session commits by path only." |
| P13 | check behaviour against code, not the log | READ (strong) | audio-workspace docs/decisions/D-174, 2026-09-06 | "None of that was true on the day it was written. D-147 BUILT (c) fixed it on 2026-09-01, five days earlier." |
| P14 | honesty norm: never edit criteria/goldens to pass | REASONED | zanzibar formal/HANDOFF.md House rule 1 (user-adjudicated) | "Never edit a golden/oracle/snapshot to make something pass." (no incident found) |
| P15 | design for the agent with no context | MIXED: hash-stamp clause READ, umbrella REASONED | zanzibar git dbf51eb, 2026-08-16 | "'were the nine tile phases run, and do they apply to the code in front of me?' was carried across sessions by memory" (umbrella: DEC-12, 2026-10-08: "names a principle the existing design already followed") |
| P16 | by-hand fallback for every process | REASONED | docs/stories/US-11, 2026-10-08; DEC-20, 2026-10-09 | "in case the place we want to use this context framework doesn't have python" / "think of it as a sort of business continuity" |
| P17 | design for safety | IMPORTED | docs/stories/US-14, 2026-10-10 | "design for safety is an actual law (... DESIGN FOR SAFETY) REGULATIONS 2015)" ; local worked datum FRAMEWORK-v0.5.md l.309: the `Session:` trailer "held on 2 of 25 commits (counted 2026-10-09)" |
| P18 | design for maintainability (F.A.M.E.) | IMPORTED | docs/stories/US-14, 2026-10-10 | "dfm is a bca thing ... that makes things maintainable" |
| P19 | green gate is the whole release decision | READ (a recorded gap, not a failure) | audio-workspace docs/context-engine-feedback.md item 2 + D-407, 2026-11-06 | "the offline cold-reload smoke driver is run only by hand, and nothing re-runs it on a push" ; owner: "with no human playtest, can be pushed to prod ... as long as the gate passes" |
| P20 (sabotage) | no check believed until seen to fail | READ (strong) | zanzibar git 49b97a5, 2026-07-27; docs/sabotage-procedure.md (added 2026-07-29) | "Three arcs, one theme: assurance steps that failed by PASSING." ; "If step 3 does not produce red, you have not added a check. You have added a comment that costs CI time." |

### Counts (P1-P19)
- READ: 13 (P1, P2, P4, P5, P6, P7, P8, P9, P10, P11, P12, P13, P19)
- MIXED (a clause READ, the core REASONED): 2 (P3, P15)
- REASONED: 2 (P14, P16)
- IMPORTED: 2 (P17, P18)
- UNCLEAR: 0 outright. Weak READ (incident exists but is thin or post-dates the principle): P2, P9, P12 (stash clause), P1, P19.
- P20: READ (strong).
- Strong (dated concrete failure with numbers): P5, P6, P7, P10, P11, P13, P20.

### REASONED or MIXED, and what the principle guards against (for the owner to recall an unrecorded incident)
- P14 REASONED: guards against an agent, with a red test or a mismatching oracle, "fixing" the test/golden/criterion to agree with the code instead of fixing the code. Did an agent ever loosen an assertion, regenerate a golden, or narrow a spec to turn a gate green?
- P16 REASONED: guards against the engine (or hook, or MCP server) being missing, broken or wrong, leaving a session unable to do a procedure. Did a session ever get stuck because the engine was unavailable or refused wrongly before US-11 (2026-10-08)? (Recorded later by-hand uses exist, but none is the cause.)
- P3 core REASONED: guards against an id being reused or renumbered so that old citations (in append-only ledgers, frozen archives) point at the wrong thing. Was there ever a reused or renumbered id? (Only the near-miss "filed as P16, which already exists" is recorded.)
- P15 umbrella REASONED: guards against a fresh reader (cleared context, next session, subagent) acting on a record it cannot trust or place. The owner named it on 2026-10-08 from US-10; no single incident.
- P12 stash clause REASONED: guards against `git stash` swallowing another session's uncommitted work in a shared tree. The only recorded stash trap is autocrlf (zanzibar session-log l.4466), not concurrency. Did a stash ever eat another session's work?
- P2 (weak): guards against a document whose status nobody can tell (stale plan read as current). Recorded failure is the append-layering growth; the "design doc still says 'nothing in the repo was modified' months after landing" case is undated and unnamed.
- P9 (weak): guards against losing unrecorded owner words, scratch-only evidence, or an undescribed dirty tree when a session stops. All recorded losses (2026-10-14d, 2026-10-17a) post-date the principle (v0.1, 2026-10-07).

### Notes on §0.2 "every component exists because its absence caused a recorded failure"
- Holds with a quotable record for: P1, P4-P7, P10, P11, P13, P19, P20 (and the clauses of P3 and P15 above).
- Does not hold, as written, for: P14, P16, the core of P3 and P15, and P17/P18 (imported). Also: the v0.1 audit reports that §0.2's archived copies cite are not on disk, so the v0.1-era numbers (1.77 MB decisions.md, 45 KB CLAUDE.md, "27 files absorbed", "three doc warnings lost") are cited-not-verified here. Verified instead: 4463-line HANDOFF (D-157), 39,961/40,000 CLAUDE.md (D-221), 578d5f4/e8b340b commit pair (git).
- The ci-divergence doc (docs/evidence/ci-divergence-2026-10-13.md) is a real incident ("passed the gate locally ... `626 passed` ... CI ... reported `3 failed, 623 passed`") but about a local gate that differs from CI's. It motivates "run CI's job locally before push" (US-18/CE-67), not P19's human-check clause. If P19 is read as "the gate is the whole release decision", it is a legitimate second incident; zanzibar git 49b97a5 ("tests/ (762 tests ...) was OUTSIDE verify.sh entirely") is a better second one.
- Verified quote check: ledger "Sabotage caught its own harness" is under "## 2026-10-08d · kind: close"; zanzibar docs/sabotage-procedure.md (2026-07-29) l.61-62 contains "You have added a comment that costs CI time." Both confirmed.

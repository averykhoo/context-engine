FROZEN: collation of context-engine feedback from audio-workspace (14-16), adhoc, zanzibar and intervals, session 2026-12-06k (reader: sonnet). Owner rulings: DEC-410, DEC-411, DEC-412.

# Feedback collation, 2026-12-06 (reader: sonnet)

Read-only except this file. Sources read whole from the working trees. Board read with `task list` at HEAD f570b93.

## Taken-in check (what was already picked up)

- audio-workspace entries 1-13: CE-193 Log ("2026-11-07e ... entries 1-12" and "2026-11-17b ... entries 13 onward taken (entry 13 -> F7, F13, F14) ... next pick-up starts at entry 14"). So new = 14, 15, 16.
- adhoc, zanzibar, intervals: their feedback files were created by CE-274 on 2026-12-03 (`docs/evidence/ce274-feedback-setup-2026-12-03.md`: header only, 6 lines). Every entry now in them is dated 2026-12-05 or 2026-12-06, after `docs/evidence/engine-feedback-2026-11-17.md` and `docs/evidence/adhoc-layer2-feedback-2026-11-10.md`. grep of tasks/ and docs/decisions/ for the headings' phrases ("kept", "READ claim", "verdict-critical", "fast-checked", "frozen ledger", "close call") finds no taking-in. All entries new.
- No entry carries a "fixed by" mark. intervals: header only, no entries.

Ids used below: aw14-16; AH1-4 (adhoc, in file order: temp-not-ephemeral tier, skimmed summaries, close calls to fable, verdict-critical on opus); ZK1 (fast gate + stale writes, two parts a/b), ZK2 (hook refuses reader), ZK3 (frozen ledger lint).

## Entries

### aw14 audio-workspace 14: 0.6 upgrade, G-D3 misses a `**§2 ...**` bold lead; waiver runbook and notes disagree
- Reports: G-D3 counts a bold lead only when its first char is a digit, so correct citations of `**§2 ...**` sections were waived; and `record waive` step 1 in the runbook says waive only what "is not a real mis-citation that an amendment could correct", while the release notes say waive "cites a section its target really lacks".
- Part 1: board covers it. CE-250 (open, LATER) is exactly this; `guards.py::BOLD_SECTION_RE` still requires a digit right after `**` (grep confirmed, line 1067). Weave into CE-250.
- Part 2 (runbook vs notes): real and unfiled. `docs/runbooks/manual-mode.md` § context-engine record waive step 1 (and the kit copy, byte-equal) says "not a real mis-citation that an amendment could correct"; `docs/framework/RELEASE-NOTES.md` (0.6, `record waive` paragraph) says it covers "cites a section its target really lacks". Append-only bodies cannot be fixed by an amendment, so the notes are right and step 1 is wrong. Weave into CE-250 as a second change (edit both runbook copies together), unless the lead prefers a separate trivial task.
- Verdict: WEAVE CE-250 (add: reword step 1 of record waive in both copies to match the notes; test that the two texts agree is optional).

### aw15 audio-workspace 15: actor naming and the commit trailer's model name
- Reports: one model has three actor spellings (`claude-code/opus`, `opus-5-5`, `claude-opus-5-5`); `session start` only warns. And `context-engine commit` wrote `Co-Authored-By: Claude Opus` where the harness asks for `Claude Opus 5.5`.
- Spellings: CE-122 (closed) added the warning (`working.py::actor_spellings`, normalising spelling helpers near line 110). Normalising instead of warning is CE-216 (open, LATER, DEC-324). Weave into CE-216: `session start` stores the canonical form, and an actor without a version (`claude-code/opus`) cannot name the harness's version.
- Trailer: partly fixed. `commit.py::co_author` takes `given` (`--co-author` / `CE_CO_AUTHOR`, "Name <email>") first, then `--model`, then the actor, and `commit.py::model_name` maps `claude-opus-5-5` to `Claude Opus 5.5`. So the harness line can be passed verbatim today; the miss came from the versionless actor `claude-code/opus`. Residual ask (take the harness attribution line by default without env each command) is not built: shell state does not persist, so each command must set `CE_CO_AUTHOR`.
- Verdict: WEAVE CE-216 (add the trailer line: a versionless actor gives a versionless trailer; consider a persisted per-session co-author set at `session start`, so `CE_CO_AUTHOR` is not needed per command). Part fixed: verbatim attribution via `commit.py::co_author`.

### aw16 audio-workspace 16: `session pause` leaves no pause record; paused session can be neither closed nor followed
- Reports: `session pause --rows --deferred` wrote only the ledger entry; orient listed no pause; `session start --follows <paused key>` and `session close` on the old key were both refused; a fresh unlinked session had to carry the close.
- Engine: `working.py::Engine.session_pause` writes only the `kind: pause` ledger entry; the pause record is a separate op `ops.py::pause_open` (`pause open`), which `docs/runbooks/procedures.md` § Pause lists as step 3 before the ledger entry (step 2 row). So the by-design path is two commands; the session used one. Refusals: `working.py` line ~394 ("resume its pause record instead") and the touch refusal at ~821. No board item covers this (grepped tasks for pause/follows).
- Verdict: NEW TASK. Title: "session pause without a pause record strands the session: close and --follows refuse it". Brief: "session pause alone must not leave a session neither resumable nor closable" (73 chars... keep <=120). Tier LATER (NEXT if the owner finds it recurring): friction that cost one extra session, workaround known (run `pause open` as well). Fix options: `session pause` refuses unless a pause record exists (or writes one); or `session close` supersedes the session's own pause; or `--follows` accepts a paused key.

### AH1 adhoc 2026-12-05: a "temp but not ephemeral" storage tier, with a why and a delete-when per item
- Reports: framework has tracked and `.scratch/` only; adhoc built `data/kept/<E>/` plus an index `docs/kept-data.md` (path, size, what, why kept naming a task id or `file:line`, delete-when trigger). Suggestions: (1) a route plus record kind `kept` with lint (entry with no row, row with no entry, row naming a closed task or a dead `file:line`); (2) housekeeping lists rows whose trigger fired as delete candidates; (3) lint any tracked file or open task pointing into `.scratch/`; (4) global `.scratch/` sweep gets a fifth class KEEP.
- Owner words: yes, the owner said "the idea of temp but not ephemeral storage should be something we use more, write it into the context engine feedback with details of how we did it" (recorded in adhoc as DEC-211). That is owner intent about a framework feature: route through intake as a story (coordinator records verbatim; I do not write records).
- Board: nothing covers a kept tier. CE-214 (open LATER, "Move the .scratch sweep classes ... into the kit runbooks") is adjacent: suggestion 4 (fifth class KEEP) weaves into CE-214. Suggestions 1-3 are a design: new task.
- Verdict: NEW TASK "Specify a kept-data tier beside .scratch: a route, an index with why and delete-when, lint and housekeeping". Brief: "Design first (FRAMEWORK change); lint can only check what a row names" (<=120). Tier LATER (spec work, no breakage; adhoc runs it by hand and works). Plus WEAVE suggestion 4 into CE-214. Plus OWNER INTAKE: the quoted words.

### AH2 adhoc 2026-12-06: paper summaries by a skimming agent carried invented "READ" claims
- Reports: a sonnet builder filed 15 PDF summaries from a skim; a verifier found factual errors labelled READ in 2 of 5 sampled, 4 more in the other 10, one more in a second pass. Suggestions: every READ claim names its `text/` line; the add-a-document procedure ends with an independent verifier sampling READ claims; lint flags a READ label with no locator.
- This is adhoc's own invariant 2 (documents and summaries), a repo-side procedure: the engine kit has no document/summary procedure (grepped FRAMEWORK.md: "invariant" occurs only as NFR/charter text). Engine-side residue is generic: "a claim an agent writes from a skim carries a locator; a verifier samples it before commit".
- Owner words: the owner's line ("If the summaries are so wrong was the research done right?") is a question to the agent, not a rule; nothing to record.
- Verdict: MERGE with AH4 items 2-3 into one NEW TASK (see AH4): "Verifier practice lines in fan-out.md and the verifier prompt". Repo-side: adhoc adds the locator rule to its own procedure (not engine work). Tier SOMEDAY alone; LATER merged.

### AH3 adhoc 2026-12-06: close calls go to one fable arbiter
- Reports: adhoc's owner ruled "pass all the close calls to fable" (DEC-225, CLAUDE.md § Autonomy there). A pre-registered test missed a bar by one talker; the arbiter ruled INCOMPLETE rather than FAIL. Suggestions: (1) FRAMEWORK §6.5 and the subagent-model rule name the close call as a trigger for a fable arbiter, with a definition (within a margin of a bar, or a rule text with two readings); (2) a pre-registration's bars script prints the margin and flags CLOSE; (3) a kit prompt template for an arbiter on a verdict.
- Board: the arbiter role exists (FRAMEWORK §6.6 table, line ~1835: "one agent, never a fan-out"; fable "where the owner asked for it for this role (a standing ask counts)"). No task names "close call" as a trigger (grepped tasks/ and DEC text; CE-237, CE-229 are about provisional-decision review and question triage, not verdict near-misses). CE-226/227 are plan-reader and second-verifier trials, not it.
- Owner words: adhoc's owner standing ask is repo-scoped. Whether it applies to every framework repo is an OWNER QUESTION. Existing FRAMEWORK rule: fable only where the owner asked; a standing ask counts. So suggestion 1 as a default is a change of that rule.
- Verdict: NEW TASK (needs the owner question first). Title: "Name the close call as an arbiter trigger in FRAMEWORK 6.5/6.6, with a margin definition and an arbiter prompt template". Brief: "Only where the owner's standing ask covers fable (DEC-18 / 6.6); template is kit prose" (<=120). Tier LATER. Suggestion 2 (bars script prints CLOSE) is repo/pre-registration side: not engine work; mention in the task as a template line only.

### AH4 adhoc 2026-12-06: build verdict-critical code on opus; where defects came from
- Reports: one day's defects sorted by origin; builders of code a pre-registered verdict depends on (bars, scoring, validity, held-out guards, truth definitions) now run on opus (DEC-226). Suggestions: (1) the subagent-model rule (FRAMEWORK, context-engine DEC-369) names "verdict-critical code" as an opus-builder class; (2) a pre-registration template section "edge cases the guards must fail closed on"; (3) the verifier prompt asks of every new guard "what input makes it pass vacuously?".
- Owner words: yes, "Yeah okay and add this with cited examples to the engine feedback." (adhoc DEC-226). Applies to adhoc.
- Board: DEC-326 (adopt sonnet builders for pinned-design code) and DEC-369 (tiers) are the rules suggestion 1 would amend; CE-230 (open LATER) mechanically checks framework-file builds by tier, a neighbouring check. Whether to add a class to a tier decision is the OWNER's (model tiers are owner decisions, DEC-45/326/369). Evidence is REASONED, "no controlled comparison", per the entry itself.
- Verdict: split. (1) OWNER QUESTION: add "verdict-critical code" to the opus-builder class in DEC-369 / FRAMEWORK §6.6? Option yes (cost: more opus tokens on pre-registered builds only); option no (leave as repo rule in adhoc's CLAUDE.md). My lean: no engine change until CE-198-style numbers exist; the engine has few pre-registered verdicts. (2) and (3) merge with AH2 into one NEW TASK: "fan-out.md and the verifier prompt: claim locators, a vacuous-pass probe, fail-closed edge cases". Brief: "Kit prose only: edit the kit runbook and the repo copy together (byte-equal gate)" (<=120). Tier LATER.

### ZK1 zanzibar 2026-12-06: full gate per commit too slow; engine writes to `tasks/` stale the code gate
- Reports: (a) cadence: the full gate takes most of an hour, so zanzibar now fast-checks each commit and runs the full gate per batch and before a push; asks the framework to name a "fast" tier instead of each repo overriding in CLAUDE.md. (b) every `task close`/`comment`/`new` touches `tasks/`, which zanzibar's own `scripts/gate_status.py::CODE_SCOPE_MD_KEEP` lists as code scope, so bookkeeping staled the whole test tier; asks for engine help telling which record edits tests read.
- Owner words: yes, "Should we build more and run the gate less often? The full gate takes a lot of time and I think we can afford to rely on the faster tests for most tasks", then "Yes okay" (zanzibar DEC-33). Cadence is the owner's call for zanzibar; for the framework it is an owner question.
- (b) is already supported by the engine and is repo-side: `docs/runbooks/gate.md` (table, "Exclude only what no test reads but the readers ... keep a guard that fails any other test that opens an excluded path") and `context.toml [gate.scopes.code]` here excludes records and prose, `gate status --require code+readers` covers readers. zanzibar uses its own `scripts/gate_status.py`, not the engine's scopes, so the engine cannot help until the repo moves to `[gate]`. (CE-267's third clause, "engine ledger writes do not stale the gate", is the same shape for ledger writes only.)
- (a) the engine has scopes, parts and a push gate (`[gate.push.linux]`, `gate run --push`, CE-279) but gate.md has no "tiers per cadence" guidance: per-commit scope-limited check vs per-batch full gate.
- Verdict: (b) FIXED-BY-EXISTING-MECHANISM, repo-side: weave a comment into CE-267 noting zanzibar's case (a repo-owned gate script that lists `tasks/` in code scope needs the move to `[gate.scopes]`; the engine could say so in kit README § 4 for repos with their own gate script). (a) WEAVE into CE-222 (Gate runbook): add a "cadence tiers" row (per-commit scope-limited check, per-batch and per-push full gate, and when a change forces the full gate at once), keyed to the owner's words in zanzibar DEC-33. OWNER QUESTION: should the framework contract say per-commit fast-check is allowed? Today's contract says run the gate before every commit that touches code; `CLAUDE.md` narrows it, which zanzibar already did.

### ZK2 zanzibar 2026-12-06: a hook refuses a reader agent's report file, against persist-as-you-go
- Reports: a `context-engine:reader` agent's Write to `.scratch/2026-12-05c/tk323-refetch/report.md` was refused ("Subagents should return findings as text, not write report files"); the coordinator persisted by hand.
- Evidence: the string is the Claude Code harness's, not the engine's. The plugin's own hook (`plugin/hooks/hooks.json`) has only SessionStart and a PreToolUse matcher `Agent|Task|Workflow`; it does not touch Write. The same message appears in an unrelated repo's subagent transcript (`~/.claude/projects/...acoustic-condition-metric/.../subagent .jsonl`, 2026-11-10), so it is a fourth sighting with aw9, and the file there was `report.md` too. All three engine-repo sightings (aw9 `report.md`, zanzibar `report.md`) name a file `report.md`; the other aw agents "wrote their files fine" (no names given). Hypothesis worth a 1-minute test: the harness refuses a Write to a path named like a report. This collation's own file is `collation.md`; if my Write succeeds it supports (but does not prove) the hypothesis.
- Board: CE-210 (open LATER) covers the guidance part (on-return check binds every delegation). The engine cannot remove the harness refusal.
- Verdict: DUPLICATE of aw9; WEAVE into CE-210: add this sighting, the filename hypothesis, and an option: the kit's persisted-output convention names `findings.md`/`notes.md` rather than `report.md`; plugin `reader.md` already says "writes only the files its task names", which the harness does not honour for report-like names.

### ZK3 zanzibar 2026-12-06: a repo lint still reads the frozen pre-engine ledger for `asked:` receipts
- Reports: `context-engine ask raised` writes the asked receipt to the engine ledger stub (`docs/ledger/session-log.md`); zanzibar's own `scripts/handoff_lint.py` still demands an `asked:` line in the FROZEN `docs/history/session-log.md` for NEXT/NOW asks, so a fresh NEXT question turns the gate red; worked around by filing at LATER.
- Repo-side fix (a TK in zanzibar); the engine's contribution is adoption guidance: a check that a repo's own scripts do not read a frozen ledger. Related: CE-249 (kit README § 4 fixes from the adhoc 0.6 rehearsal) and F37 in `docs/evidence/engine-feedback-2026-11-17.md` (repo-side lint). Nothing on the board names this.
- Verdict: WEAVE into CE-249: add to kit README § 4 / the adoption step "grep your repo's own scripts and hooks for the frozen ledger path (`docs/history/session-log.md` in zanzibar) and for the old `asked:` convention; repo lints must read the engine ledger". Repo-side TK in zanzibar is not ours.

## Duplicates and merges
- aw9 (CE-210) = ZK2 = a harness-refusal sighting in acoustic-condition-metric: one fix, CE-210.
- aw14 part 1 = CE-250 (filed from the same upgrade).
- aw15 spelling half = F9 (CE-216 already tracks); trailer half is new but small.
- AH2 + AH4(2,3) merged into one task.
- ZK1 (b) and aw's old item 11 (CE-211) are the same family (a repo's gate scope staled by record writes): CE-211 is the engine-side bug, ZK1 (b) is repo-side config.

## Proposals

| Entry | Verdict | Target |
|---|---|---|
| aw14 (bold lead) | weave | CE-250 |
| aw14 (waiver wording) | weave | CE-250 (reword step 1 in both copies) |
| aw15 (spellings) | weave | CE-216 |
| aw15 (trailer) | part fixed (`commit.py::co_author`), residue weave | CE-216 |
| aw16 (pause) | new task, LATER | "session pause without a pause record strands the session: close and --follows refuse it" |
| AH1 (kept tier) | new task LATER + weave CE-214 (KEEP class) + owner intake | "Specify a kept-data tier beside .scratch: route, index with why and delete-when, lint, housekeeping" |
| AH2 (skimmed summaries) | merge into AH4 task, repo-side rest | "fan-out.md and the verifier prompt: claim locators, vacuous-pass probe, fail-closed edge cases" LATER |
| AH3 (close calls) | owner question + new task LATER | "Name the close call as an arbiter trigger in FRAMEWORK 6.5/6.6 with a margin definition and prompt template" |
| AH4 (opus verdict-critical) | owner question (1); merged task (2,3) | DEC-369 class; the merged task above |
| ZK1a (fast tier) | weave CE-222 + owner question | cadence tiers row in gate.md |
| ZK1b (tasks/ stales gate) | exists (scopes + readers, gate.md); repo-side | comment on CE-267, kit README § 4 line |
| ZK2 (hook refuses) | duplicate of aw9, weave | CE-210 (add sighting, filename hypothesis) |
| ZK3 (frozen ledger) | weave | CE-249 |
| intervals | no entries | none |

## Next pick-up marks
- audio-workspace: next is entry 17.
- adhoc: entries are dated headings; taken through "2026-12-06: build verdict-critical code on opus; where defects actually came from" (4 entries); next is whatever follows it.
- zanzibar: taken through "2026-12-06: a repo lint still reads the frozen pre-engine ledger for `asked:` receipts" (3 entries); next follows it.
- intervals: nothing to take; file is header only.

## Open points for the lead
- Owner questions: (1) AH4 opus class for verdict-critical code; (2) AH3 close call as a general arbiter trigger; (3) ZK1a per-commit fast tier in the contract. (4) AH1 owner intake: the quoted words (US via intake).
- CE-193's brief says "entries 1-10 ... and any since"; its Log is the place for "taken 14-16" and the adhoc/zanzibar picks; CE-193 itself names only audio-workspace, so adhoc, zanzibar and intervals have no standing pick-up task except CE-274 (setup). Suggest CE-193's title is widened or a sibling task is filed to own all four files.

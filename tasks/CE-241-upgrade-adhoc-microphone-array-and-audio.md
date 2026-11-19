---
type: Task
id: CE-241
title: Upgrade adhoc-microphone-array and audio-workspace to 0.6
brief: adhoc first as the rehearsal; each repo through its own session; the owner pushes
pri: NOW
state: closed
deps: [CE-238, CE-239, CE-240]
goals: [G-6]
source: session 2026-11-17b
created: 2026-11-17
moved: 2026-11-19b
updated: 2026-11-19b
status: deprecated
closed: 2026-11-19b
---

Upgrade adhoc-microphone-array and audio-workspace to framework 0.6.

Owner, 2026-11-17: "collate all the feedback, let's handle that now and then we can upgrade those to 0.6". At engine 5d806f7 a dry lint is red 6 times in adhoc (pin 9f0e8ca) and 141 times in audio-workspace (pin 4f2cef2), and neither can get green legally until CE-238 and CE-239 land (docs/evidence/engine-feedback-2026-11-17.md, § Upgrade hazards).

1. adhoc first, as the rehearsal (6 lint lines, newer pin, the banner-note fix already in), through its own session and its AD-113: kit README § 4 as CE-240 leaves it, then the hazards list for adhoc. Note in this Log every step the checklist missed.
2. Then audio-workspace (141 lines, a stacked banner, `gate_receipt` to set, 41 commits ahead of origin), through its own session: the hazards list for audio-workspace. This is also the re-pin CE-193 still owes for entry 3 (guards.py::ask_problems).
3. In each repo: rename the old env to `env-<oldref>` and delete it once lint and gate are green; remove `[working] decision_index` and the stored index; a ledger line naming the new ref.
4. The owner pushes each repo (DEC-22); every push gets a CI watcher where the repo has CI (adhoc has none).

## Traps

- Not before CE-238, CE-239 and CE-240: without them adhoc's 3 and audio-workspace's 137 G-D3 lines have no legal fix, and turning G-D3 off is not one.
- Each repo's work is done by that repo's own session, under its own CLAUDE.md, not from this repo; this task tracks it.
- audio-workspace's `gate_receipt`: a pattern on "engine gate green" leaves its newest close (2026-11-15b) red; use `''` or a pattern that also matches the 15b wording (F34).
- Deleting `.context-engine/env-309641b` in intervals and graph-reachability-zanzibar-index is the owner's (deleting untracked files), and so is removing their dead `decision_index` files once pushed (F41): list them in the digest, do not do them.
- The pins cross all three 0.5 sections of RELEASE-NOTES and 0.6: read them all, not only kit README § 4 (F33).

## Read first

- docs/evidence/engine-feedback-2026-11-17.md: § Upgrade hazards (adhoc, audio-workspace), F7, F21, F24, F30, F34, F41
- src/context_engine/kit/README.md § 4 (after CE-240); docs/framework/RELEASE-NOTES.md
- CE-193 (entry 3's owed re-pin); CE-166 (adhoc's `gate_receipt`)

## Log

- 2026-11-19a (claude-code/claude-opus-5-5): adhoc rehearsal (adhoc session 2026-11-19a): re-pinned 9f0e8ca -> 5e38301 (github), lint 6 reds -> clean, gate green (1774 passed, 1 xfailed), 3 waivers (DEC-17 one, DEC-93 two), 27 owner decisions accepted, AD-112/AD-113 closed; adhoc HEAD 4d25743, not pushed. Independent opus verifier PASS on all but gate_receipt (too broad: records only / no code change); fix sent back. [gate] not adopted, filed adhoc AD-125. Checklist misses filed as CE-249.
- 2026-11-19a (claude-code/claude-opus-5-5): adhoc gate_receipt narrowed in adhoc 4c1923d (session 2026-11-19b; sabotage seen); lint clean rc 0 re-checked by the coordinator; adhoc HEAD da4ebf9, 11 commits ahead of origin, push owed to owner. adhoc done; audio-workspace next, after CE-249 items 1 and 4.
- 2026-11-19b (claude-code/claude-opus-5-5): Correction: the rehearsal brief's 'one exact text per record' for record waive is wrong: each waiver signs off one exact text, and a record can need several (adhoc DEC-93 took two, for (M-4)(S-3) and (M-3)(S-2)). Kit README § 4 Steps by pin now says one waiver per text (CE-249, 6c7a373).
- 2026-11-19b (claude-code/claude-opus-5-5): audio-workspace done 2026-11-19 in its own sessions 19b/19c: 0.5 (4f2cef2) -> 0.6 (5e38301); HEAD 4f325554, 6 ahead of origin, not pushed (owner). 137 G-D3 lines: 131 cleared by CE-238, 6 by 5 waivers (2 are CE-250's engine gap); decision accept --owners took 112 (14 hold agent calls in amendments, CE-251); gate_receipt FAILED verification once (a re-run branch accepted receipts with no result), narrowed in 9669d762 with sabotage seen, then PASS. Gate (tsc+lint) green on 9669d762's tree, lint clean at HEAD. Evidence: .scratch/ce241-audio/log.md, verify.md. adhoc pushed 1e7bb13..da4ebf9.
- 2026-11-19b (claude-code/claude-opus-5-5): closed: Both repos on 0.6: adhoc da4ebf9 (pushed), audio-workspace 4f325554 (owner pushes); each verified by an independent agent after one gate_receipt fix round; gaps filed as CE-249 comments, CE-250, CE-251
  residual risk: none

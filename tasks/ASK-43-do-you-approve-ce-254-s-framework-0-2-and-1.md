---
type: Question
id: ASK-43
title: Do you approve CE-254's FRAMEWORK §0.2 and §1 reasons, the why-file's shape and the moved prior-art sentences (DEC-353..355)?
brief: Owner approval of CE-254's why-file wording and shape; DEC-353..355 stay PROVISIONAL until answered
pri: LATER
state: closed
deps: []
source: session 2026-11-25a
created: 2026-11-26
moved: 2026-11-25a
updated: 2026-12-01b
last_asked: 2026-12-01b
status: deprecated
closed: 2026-12-01b
answered: {on: 2026-12-01, session: 2026-12-01b, decision: DEC-371}
---

**Question:** Do you approve the FRAMEWORK §0.2 and §1 wording that CE-254 wrote (DEC-353), the shape of the new why-file and its guard (DEC-354), and moving P17's and P18's "Adapted from" sentences into the why-file (DEC-355), so all three can be accepted?

**Context:** CE-254 gives every principle P1-P21 a reason in `docs/framework/principles-why.md`, linked from FRAMEWORK §1, with a test that keeps the two in step (DEC-348: "it would probably be good if all principles had motivating stories behind them, like the laws in platos magnesia"). The work is built and verified (gate green, 2236 passed; the verifier's verdict is PASS). Your recorded words in DEC-348 already settle the labels for P3, P14, P15, P12's no-stash clause ("Okay we'll keep the never stash rule"), P2 and P9, and §0.2's direction ("It's likely true that many failures were not recorded, but as far as I recall just about everything has a motivating incident or near miss"). The review (FRAMEWORK §6.5 list, rule A4: the diff rewrites §1 and §0.2 and edits `[gate.scopes.code] readers`, which §6.13 counts as `[gate]`) found agent wording and structure that none of your sentences has approved yet. All three decisions are PROVISIONAL, refs DEC-348, and stay so until you answer.

**1. DEC-353, the texts (verbatim from FRAMEWORK).** The 21 `Because:` sentences, each followed in §1 by a "why" link to that principle's own section of the why-file:

  - **P1:** "Because: copies are edited on different days and drift apart, and a reader cannot tell which one is live."
  - **P2:** "Because: a reader who cannot tell a page kept current from a dated record trusts whichever it finds first, and a writer who does not know how a page changes adds a layer where an edit was meant."
  - **P3:** "Because: records that cannot be edited cite ids for good, and a reused or renumbered id points each of them at something else without a trace."
  - **P4:** "Because: a claim with no author, date or source cannot be weighed, so the next reader either trusts it blindly or pays to find it out again."
  - **P5:** "Because: a typed number is true on the day it is typed, and nothing on the page says which day that was."
  - **P6:** "Because: a file meant to be read in one sitting grows until nobody reads it, and what nobody reads stops being followed."
  - **P7:** "Because: a rule kept only as prose holds only while every reader remembers it, and a guard can pass by checking nothing."
  - **P8:** "Because: the owner reads alone while the agents run many at once, and every question the records already settle spends time no session can buy back."
  - **P9:** "Because: a session can end at any moment, and what it skipped costs the next session a little time if it can be rebuilt and the work itself if it cannot."
  - **P10:** (link alone) "`.scratch/` is throwaway space: anything recorded only there is already lost"
  - **P11:** "Because: a session that reads everything itself has little context left to decide with, and builders sharing files undo each other's work."
  - **P12:** "Because: in a shared tree, anything that moves every uncommitted change at once moves another session's work too."
  - **P13:** (link alone) "Decisions say what was *meant*; only the code says what *is*"
  - **P14:** "Because: a test edited to agree with the code no longer checks it, and still looks like assurance."
  - **P15:** "Because: every session and subagent starts from the files alone, and whatever they do not hold, stamped with what it is true for, is gathered again from scratch, by reading or by trial and error."
  - **P16:** "Because: a program can be missing, stale or wrong on the day it is needed, and a session that has the steps can still do the work and then fix the program."
  - **P17:** "Because: a rule each reader must remember is the control that fails first, and the harm lands on someone who was not there when the change was made."
  - **P18:** "Because: most of what a component costs is paid after it is built, by whoever upgrades, adopts, migrates or rolls it back, and the cheap provisions are the ones made at design time."
  - **P19:** "Because: a check that only a human runs is skipped on the day nobody runs it, and a change that waits on one cannot ship while the owner is away."
  - **P20:** (link alone) "A check that has never gone red is not a check; it is a comment that costs CI time"
  - **P21:** "Because: a repo that edits the engine's own files to add what it needs loses the edits at the next upgrade, and drifts from every other repo."

The labels the decision owns as agent calls, not yours: P2's liveness clause, P8's who-decides clause, P16 REASONED, P17 and P18 IMPORTED, P21 REASONED.

§0.2, "Not too simple" (reworded from "every component exists because its absence caused a recorded failure"): "Nearly every component is here because something went wrong without it, or nearly did, and most of those failures are on record; the rest are argued, or taken from prior art, and say so. Each principle's reason, and how it is known, is in the principles' reasons (`principles-why.md`) beside this file; the archived copies hold the dated incidents behind other components. "Simple" means no infrastructure, not few concepts." Plus one new bullet in §6.12 pointing at the why-file. Your recollections (P2, P9, P15, P16) are cited as "owner recalls (DEC-348)", marked UNVERIFIED, with no detail added.

**2. DEC-354, the shape.** One file, `docs/framework/principles-why.md`, LIVING, routed as "Principles' reasons" with size caps: one `## Pn.` section per principle (a label line READ, REASONED or IMPORTED, a short preamble, `- **record:**` pointers); a test guard in `tests/test_principles.py` (every Pn has a section and a label, every cited in-repo id and path resolves, every §1 link resolves) registered as a gate reader in `context.toml`; the why-file added to `[guards]` links and numbers; one RELEASE-NOTES line. In §1 the link form is "Because: ... (why: `principles-why.md#pn-...`)", P4's headline colon became a full stop followed by "Each such claim carries:", and P18's because sits before its colon. Only (f), keeping the never-stash rule, rests on your words. CE-254's body attributes to you "Maybe the reasoning / story can go in a separate file, that the principles link to? Kind of like dogfooding the framework into itself?", but that sentence is in no record. If you said it, please say so, and it is recorded as a DEC-348 amendment first. Until then the separate file rests on fable's advice (`docs/evidence/principles-rework-advice-2026-11-25a.md` § 2, advice, not owner words) and the agent's call.

**3. DEC-355, the prior art.** P17's Singapore-regulation sentence and five bullets, and P18's BCA "Adapted from" sentence, moved word for word from §1 into the why-file (P17 and P18 sections). §1 keeps "Here maintenance includes day-2 operations", and P18's Use line now reads: "When a process here breaks or a rule is unclear, re-derive the intent from P17 and P18, and from what each was adapted from (P17's and P18's reasons, linked as `principles-why.md#p17-design-for-safety` and `principles-why.md#p18-design-for-maintainability`), and fix the process from them, not from the broken process." You said of P17 only that it "could be phrased better since we're not designing physical systems, but it's probably fine"; no sentence of yours says where the prior art lives. The call rests on FRAMEWORK §6.12 (origin stories and prior art go to decisions, evidence docs or an archived copy) and goes one step past DEC-350.

**Why owner-only:** A4 makes any change to §0.2 and §1 an owner matter (FRAMEWORK §6.5), and the arbiter shares the maker's priors, so it cannot approve agent wording of a principle on your behalf.

**Options:**

- A. Approve all three as built: DEC-353, DEC-354 and DEC-355 are accepted with `--covered-by` your answer (and DEC-354 only after the separate-file shape is confirmed or your words are recorded).
- B. Approve some and change others (name the text and how): the wording is amended in a follow-up commit and the affected decision stays PROVISIONAL until then.
- C. Reject a decision (name it): it is superseded by a new decision in your words and the matching text or file is reverted.

**Recommendation:** A. The 21 sentences carry out DEC-348's "motivating stories" and its labels, every cite was opened first-hand by the verifier, and tests pin the structure. The wording can still be amended later without renumbering (P3), and the why-file's move of the prior art is word for word, so reversing any of the three stays cheap.

**Blocks:** none (the three decisions are linked to this question with `decision link`; CE-254 closes without the answer)

## Log

- 2026-12-01b (claude-code/claude-opus-5-5): answered by the owner: DEC-371

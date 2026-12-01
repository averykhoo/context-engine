---
type: Question
id: ASK-42
title: Do you approve the FRAMEWORK §1 wording CE-253 committed in 1edf476 (DEC-349..352) so all four can be accepted?
brief: Owner approval of CE-253's FRAMEWORK §1 wording; DEC-349..352 stay PROVISIONAL until answered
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
answered: {on: 2026-12-01, session: 2026-12-01b, decision: DEC-370}
---

**Question:** Do you approve the FRAMEWORK §1 wording CE-253 committed in 1edf476 (DEC-349, DEC-350, DEC-351, DEC-352), so all four can be accepted?

**Context:** CE-253 rewrote FRAMEWORK §1 under DEC-348 and its amendments. Your "Okay to recommended p18 and 20 and 21", the P18 letters (the A as "as simple as possible", the E on standard components), P20's "caught a regression, real or injected" and the reword of "fail" in P7 are recorded and cover most of it. The review (FRAMEWORK §6.5 list, rule A4: the diff touches §1) found four texts no sentence of yours has approved yet, and the sabotage sentence for P20 is adapted from the zanzibar line you remembered. All four decisions are PROVISIONAL, refs DEC-348, and stay so until you answer. The texts, verbatim from FRAMEWORK §1:

- **P7 headline (new parenthesis):** "Every tracked text component has a schema and a cap; every rule that matters has a guard; every guard has caught a regression, real or injected (P20 widens this to every check)." Its sabotage bullet stays, ending "(P20)".
- **P17 headline (fable's draft, advice doc item 3):** "Design for safety: foresee whom a change can hurt, and remove the harm by design rather than by asking anyone to remember a rule." The ladder, "Here:" mapping and regulation bullets are unchanged.
- **P20 body:** every kind of check (test, guard, refusal, hook, CI watcher, verifier's claim); inject exactly the regression, read the failure and not only the exit code, restore and see green; record `Sabotage: <what was broken> -> <check> red`; "A check that cannot be made to go red is a finding: fix it or remove it, never keep it as assurance"; the word is sabotage, the procedure is docs/runbooks/sabotage.md, G-T5 mechanises it and the runbook stays its fallback (P16).
- **P21 body:** repos extend through config (a kind is a schema in `[kinds.*]`, a component one `[[routes]]` entry, guard inputs a list in `[guards]`); an adopting repo maps the framework onto its own files; the kit is replaced whole at a pinned version; "What only the engine can add (a guard, an operation, a change mode) is added once, in the engine, for every repo, never copied into one repo" (DEC-352 d); "It pulls against P18: P18's A wants the fewest moving parts, and an extension point is a deliberate one. Where they pull apart, less context per procedure wins over more features (the engine's charter, its fourth rank): a seam is added when a real second use needs it, not ahead of one" (DEC-352 e).

Also decided, with no §1 text of its own: DEC-350 leaves P17's Singapore-regulation bullets in §1 until CE-254 moves them into the why-file (you said only that P17 is "probably fine", so no sentence of yours places them; nothing was moved, so it is cheap to undo). DEC-351 makes the design-review template's F, A and E placeholders follow P18's new meanings (kit path, default an adopting repo inherits; the keys stay F/A/M/E, `review.py::FAME` unchanged, no stored review carries the old A text). DEC-352 (a) to (c) and (f) move sabotage pointers in §0.1, §6.6, §7.4, §7.5 and §8.2 to P20, which your "the sabotage rule should probably be a principle too" covers.

**Why owner-only:** A4 makes any change to §1 an owner matter (FRAMEWORK §6.5), and the arbiter shares the maker's priors, so it cannot approve agent wording of a principle on your behalf.

**Options:**

- A. Approve all four as committed: DEC-349, DEC-350, DEC-351 and DEC-352 are accepted with `--covered-by` your answer's decision (DEC-350 as a gap call until CE-254 moves the bullets).
- B. Approve the headlines but change a body (name which text and how): the committed wording is amended in a follow-up commit under CE-253's follow-up, and the affected decision stays PROVISIONAL until then.
- C. Reject a decision (name it): it is superseded by a new decision in your words and the matching text is reverted.

**Recommendation:** A. Every headline and P18's meanings are already your approved wording, the new bodies carry out DEC-348's content (advice doc item 3) and are pinned by tests, and the §1 text can still be amended later under P3 (no renumbering) if you dislike a sentence.

**Blocks:** none (the four decisions are linked to this question with `decision link`; CE-253 closes without the answer)

## Log

- 2026-12-01b (claude-code/claude-opus-5-5): answered by the owner: DEC-370

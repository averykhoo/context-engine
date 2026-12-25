---
type: Task
id: CE-209
title: 'ask answer over several questions: one quote, one commit, each decision names what it accepted (audio-workspace items 5, 10)'
brief: CE-113's --ruling is for delegations only; this is the owner's own 'okay to all'
pri: LATER
state: closed
deps: []
goals: [G-2]
source: session 2026-11-07e
created: 2026-11-08
moved: 2026-12-25a
updated: 2026-12-25a
status: deprecated
closed: 2026-12-25a
---

`ask answer` over several questions: one quote, one commit, and each decision names what the owner's words accepted (audio-workspace feedback items 5 and 10).

**What happened** (audio-workspace `docs/context-engine-feedback.md`, agent-raised, 2026-11-06): entry 5, the owner answered three questions there with "okay to all" (its questions 98, 99 and 100, recorded as its D-404..D-406); the verbatim words say nothing of what was approved, only the agent-written `--title` does, and nothing ties it to the Recommendation the owner saw. Entry 10, four answers in one reply made four commits; a batch of answers is one owner act.

**At HEAD cb362ca:** working.py::Engine.ask_answer takes one id and is a milestone, so one commit per answer (DEC-36). Its `--ruled-by`/`--ruling` (CE-113) cover only a ruling the owner delegated (guards.py::delegation_problems, G-I3), not the owner's own "yes to all".

**The ask:** (1) `ask answer` takes several ids with one `--file` of words and one title per id, refuses every id before writing any if one is closed, already answered or not a question, and commits once. (2) A flag (e.g. `--accepts-recommendation`) copies each question's Recommendation part, verbatim, into its decision, outside the owner's quote, so the decision says what the words approved.

## Traps

- The copied Recommendation is agent text: never inside the owner's quote, never read as `actor: owner` words (the same rule as CE-113's `## Ruling` section).
- Atomic: a refusal on the third id must leave the first two unanswered, with no op line, record or commit written.
- Adjacent, not the same: CE-190 (`ask answer --grant`, closed) and CE-113 (delegated rulings, closed).

## Read first

- src/context_engine/working.py::Engine.ask_answer
- src/context_engine/working.py::Engine._answer_decision
- src/context_engine/guards.py::delegation_problems
- tasks/CE-113-delegated-rulings-are-not-stamped-actor-owner.md
- C:/Users/user/PycharmProjects/audio-workspace/docs/context-engine-feedback.md entries 5 and 10

## Log

- 2026-11-17b (claude-code/claude-opus-5-5): 2026-11-17 feedback F5, F6 (adhoc AD-112 items 5-6, audio-workspace entries 5, 10): owner words and ruling share one field, and every ask answer is its own commit; still open; evidence docs/evidence/engine-feedback-2026-11-17.md
- 2026-12-25a (claude-code/sonnet-5.6): Built in 76a81f48 (DEC-505; AC-319, AC-320). The one-commit half already came with CE-363. Leftovers: CE-384, CE-385.
- 2026-12-25a (claude-code/opus-5.6): closed: ask answer takes several questions in one call and can accept the recommendation (76a81f48, 7c0c20fa)

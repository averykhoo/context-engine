# A reader without CLAUDE.md and the contract: tokens and answers (CE-390, 2026-12-26)

FROZEN 2026-12-26 (session 2026-12-26b). **The reader starts 61% smaller, and its answers were no worse.** Asked for in
SAID-50; the choice is DEC-510. Agent findings, not owner words.

**Method.** The questions, key and code snapshot of `reader-scoping-trial-2026-12-26.md`, two runs each on Sonnet, with the
same prompt as its bare arm, by a test plugin's copy of the reader with `omitClaudeMd: true`. The 20 new answers were
shuffled with that trial's 20 bare ones, four to a question, and graded together by three opus verifiers that did not
know which was which, told to refute each sentence against the code.

| | bare reader (that trial) | reader without the rules |
|---|---|---|
| starting context, one probe of each | 15,011 | 5,827 |
| median input tokens a question | 106,854 | about 50,000 |
| mean cost a question, list prices | $0.095 | about $0.07 |
| correct / wrong / misleading / missed | 18 / 1 / 0 / 1 | 19 / 0 / 0 / 1 |

**Limits.**

- One answer's difference shows nothing: the result is "no worse", not "better".
- The new runs also took slightly fewer steps, and were started from a nested session rather than a workflow, so part of the
  saving may be chance or that difference. The starting context is the firm number.
- Every question is about code. Plans, rankings, reviews and rulings, where the prompt sends the reader to both files
  first, were not tried, and save nothing.
- After the runs a review changed the prompt: where the engine's Python is, and reviews and rulings added to the work that
  reads the rules first. The runs used the prompt before that.
- A plugin agent honours the setting: the probe with it could not quote a rule from `CLAUDE.md`, the one without it could.
  An agent type is read at session start, so a running session keeps the old one.

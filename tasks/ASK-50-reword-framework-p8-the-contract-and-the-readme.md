---
type: Question
id: ASK-50
title: Reword FRAMEWORK P8, the contract and the README to state DEC-342 (reviewed agent calls are accepted with accepted_by)?
pri: LATER
state: open
deps: []
source: session 2026-12-05c
created: 2026-12-05
moved: 2026-12-05c
updated: 2026-12-05c
last_asked: 2026-12-05c
---

**Context:** FRAMEWORK P8, the Decision status bullet of kit/contract.md and the kit README still say an agent's call stays PROVISIONAL until the owner has reviewed it, and prescribe a bare `context-engine decision accept <ids>`. Since DEC-342 the engine refuses that for an agent caller (with a remedy: `--covered-by` or `--gap`). The texts and the engine now disagree. The contract is replaced whole on upgrade and changes only at a contract version bump (with CE-207, CE-228, CE-229).

**Options:**

- A. Reword all three to state DEC-342 now; the contract change waits for the next contract version bump.
- B. Reword FRAMEWORK P8 and the README now; the contract at the bump.
- C. Leave all three as they are.

**Recommendation:** B, since P8 and the README are not version-pinned and mislead today, while a contract edit outside a version bump breaks the byte-equal lint on every adopter; A is the same without that care, and C leaves a prescribed command that is refused.

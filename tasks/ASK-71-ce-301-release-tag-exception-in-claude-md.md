---
type: Question
id: ASK-71
title: "CE-301: release-tag exception in CLAUDE.md beside 'close, then push'?"
brief: Optional owner edit of CLAUDE.md; contract sentence waits on ASK-67 (0.7)
pri: NEXT
state: closed
deps: []
source: session 2026-12-10b
created: 2026-12-10
moved: 2026-12-10b
updated: 2026-12-11a
last_asked: 2026-12-11a
blocks: [CE-301]
status: deprecated
closed: 2026-12-11a
answered: {on: 2026-12-11, session: 2026-12-11a, decision: DEC-431}
---

**Context:** CE-301 carries out DEC-417 (a release is its own session; it may push a tag while open, only on a commit older than the session, already on `main` and CI-green, never HEAD). The runbooks and FRAMEWORK now say so. Two sentences still say the opposite: the kit contract's Rules sentence "a push the owner asks for comes after the clean close and carries its commit" (changes only at the 0.7 contract bump, already raised as ASK-67), and this repo's `CLAUDE.md` § Procedures "close, then push (US-25)", which only the owner edits. Until then the contract is the stricter rule (close, then push), so the conflict is benign: its worst case is a release whose install trial runs after the close, as today. Plan and rulings: `.scratch/board-2026-12-10b/CE-301/plan.md`, `.scratch/board-2026-12-10b/CE-301/rulings.md`.

**Options:**
- **A. Wait for 0.7 only.** Leave `CLAUDE.md` as is; CE-301 stays open until ASK-67 lands the contract sentence. No action now.
- **B. Add a release-tag exception to `CLAUDE.md` now.** You add, beside "close, then push (US-25)", a clause that a release tag push may happen in an open release session on an older CI-green commit (DEC-417). `CLAUDE.md` then agrees with the runbooks before 0.7; the contract sentence still waits for ASK-67.

**Recommendation:** B is optional; choose A unless releases are imminent. Agents may not edit `CLAUDE.md`, the contract says only the owner changes a rule there, and the stricter existing order is safe, so waiting costs little. If a release is soon, B removes the disagreement between `CLAUDE.md` and the runbooks at the price of one owner edit.

## Log

- 2026-12-11a (claude-code/opus-5.5): answered by the owner: DEC-431

---
type: Question
id: ASK-62
title: Does every push re-run a local gate already green on the same code (gate run --push or --push --fresh)?
pri: LATER
state: closed
deps: []
source: session 2026-12-06c
created: 2026-12-06
moved: 2026-12-06c
updated: 2026-12-06d
last_asked: 2026-12-06d
blocks: [CE-279]
status: deprecated
closed: 2026-12-06d
answered: {on: 2026-12-06, session: 2026-12-06d, decision: DEC-405}
---

**Context:** CE-279 built `gate run --push`: the local gate, then each push check (here the Linux check) on HEAD's commit. The contract and CLAUDE.md say "every push runs the whole gate". Read literally, that means a fresh local run at every push (`--push --fresh`, about 20-25 minutes), and that is what the docs name for now (DEC-399). G-V1 says a scope already green on its current content ids needs no re-run.

**Options:**
- A. `--push`: skip the local gate when a green run already covers the current content ids. The Linux check in a fresh clone and a fresh env covers environment drift. Saves about 20-25 minutes a push.
- B. `--push --fresh`: re-run the local gate at every push, the literal reading.

**Recommendation:** A. The content id already proves the tested code is the pushed code, and the Linux check runs the whole suite fresh. Choosing it changes one flag in CLAUDE.md, gate.md and procedures.md, and no code.

## Log

- 2026-12-06d (claude-code/claude-opus-5-5): answered by the owner: DEC-405

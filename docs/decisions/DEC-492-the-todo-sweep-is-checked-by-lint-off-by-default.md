---
type: Decision
id: DEC-492
title: The todo sweep is checked by lint, off by default
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-341]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:696e27473bbb4c635a1e8b670ef87014a66ba6b9b7921c67e5a14cad804d9785
---

**Decision:** adoption sweeps every todo source onto the board and clears it there; G-W15 names each task-shaped line in the paths `[guards] todos` lists that names no open board item, baton or pause.

- A line naming only closed items is red.
- Off by default; a lint check, not housekeeping.
- The marker must follow a comment leader; `- [ ]` boxes are not read.
- An engine feedback file's entries go to the engine's issues, not the board.

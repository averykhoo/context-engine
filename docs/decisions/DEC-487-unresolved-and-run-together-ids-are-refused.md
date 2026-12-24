---
type: Decision
id: DEC-487
title: Unresolved and run-together ids are refused where the text is written
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-312]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:6b034cbf29fccc2b5d9a1a578e8b84fb9e93da24dd8a2ea726256eed2dd8a2b8
---

**Decision:** `task comment` and `session close` (rows, summary, Still owed) refuse an id that no record has, or ids run together, before any write; `record new`, `ask answer` and `task new` refuse run-together ids, and lint reds them at rest.

- Narrower than the task text, as the plan says: ids glued to a word or joined by a hyphen, `session pause`, `task close` messages, batons and close receipts are not checked, and series that are not record kinds (AC, INV, G) are not resolved.
- A mechanical comment (housekeeping) is not checked; inline code, fenced code and blockquotes are not read, so a bad token can be quoted as an example.
- A refusal rather than a warning: nothing was written, so the remedy costs nothing.

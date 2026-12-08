---
type: Decision
id: DEC-417
title: A release is its own session; it may push a tag while open, only on an older commit already on main and CI-green
actor: owner
decided: 2026-12-08
session: 2026-12-08c
decision_status: ACCEPTED
answers: ASK-63
body_sha: sha256:a14bf7d039ef20b46b87cf3ccdbae45905996f075b46b0d637d5f23b66abebb1
---

Owner, answering ASK-63: *""Okay to fables recommendations for 63 and 64, okay to the decisions too"

(Owner, session 2026-12-08c. Context, agent: fable's recommendations, docs/evidence/fable-rulings-ask63-2026-12-08.md. ASK-63: option A, a release is its own session; it may push a tag while open, only on a commit older than the session, already on main and CI-green, never HEAD; release.md and one contract sentence are reworded. ASK-64: B1, key the Linux push check on the code scope's content id so a records-only push runs lint and the record readers and skips the Linux run; not B5, a records-only push still owes its CI verdict to the next session. "The decisions" are the two owed for review: DEC-415 and DEC-413.)"*

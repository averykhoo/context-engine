---
type: Decision
id: DEC-415
title: CI status read through an optional repo-declared command; the rule is that every check's key covers what it reads
ruled_by: fable
actor: owner asked
refs: [ASK-63, DEC-414]
decided: 2026-12-08
session: 2026-12-08b
decision_status: ACCEPTED
body_sha: sha256:d06dc804451130ae3eb776a0a15fd6c2ebb297a3003dbf42520bb64632a82253
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-418
---

"Get fable to look at the things you asked me to make calls on, if it can't decide (or it falls in the list of things that it shouldn't rule on) lmk and give some context and a recommendation"

(Owner, session 2026-12-08b; see also DEC-414.)

## Ruling

Ruled by fable (one capped reader, session 2026-12-08b, at the owner's request; DEC-414), on two of the open calls from the close/push sequencing brainstorm (docs/evidence/close-push-sequencing-fable-2026-12-07.md §4). Rulings: docs/evidence/fable-rulings-ask63-2026-12-08.md.

1. **The engine may read CI status, in one form only** (fable's B4, flagged F1, F3): an optional repo-declared `[ci]` command that `session close` runs as a subprocess to fill `--ci`, absent by default. The engine opens no connection and holds no token; a failure falls back to today's "CI verdict owed" and the hand-given `--ci`. No task is filed for it yet; it becomes the owner's (A7) if it would run on every close unasked.
2. **The framework rule on what checks may read is "every check's freshness key covers what it reads"** (fable's B3, flagged F3), enforced by the scope guard, with record-shape checks in lint; not the stricter "repo tests never read engine records", which this repo's own reader tests break rightly. This ruling covers runbook and kit prose only; writing it into FRAMEWORK §1 is the owner's (A4).

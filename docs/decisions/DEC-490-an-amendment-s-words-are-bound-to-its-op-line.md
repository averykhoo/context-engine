---
type: Decision
id: DEC-490
title: An amendment's words are bound to its op line by a hash
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-304]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:2c2618b588a3c7e47062cd1937505b4404174590bf42bb8e6aa6d9bf4d8742cb
---

**Decision:** every `amend` op line carries a hash of its entry's text, and lint (G-D10) fails a record whose entry no longer matches.

- A hash rather than the words keeps the op log small; it covers plain entries and `--see` pointers as well as spoken ones.
- Lines without a hash are not checked and nothing is backfilled, so history is not rewritten.
- A hand-written entry under an owner's header on an agent's decision needs its amend op line. The rule covers decisions only, since story amendments are written by other ops and migrated words records have no amend line under their own id.
- Still unbound: lines from before the hash, a forged op line, and text written by `record retire`, `record confirm` and `decision import`.

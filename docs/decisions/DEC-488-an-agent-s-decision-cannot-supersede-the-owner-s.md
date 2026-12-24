---
type: Decision
id: DEC-488
title: An agent's decision cannot supersede the owner's
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-360]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:8e33b089e2ddaf096d3b8abe3baec87ce09de03de2d0c2358b3106024bb5544e
---

**Decision:** `decision supersede` refuses to replace an owner's own decision unless the replacement is the owner's own or a well-formed ruling on their delegation (`ruled_by`, with their delegating words).

- A refusal, not a lint: no past supersede here would be flagged, and a lint could turn an adopter's imported log red with no way to fix it.
- Citing owner words in `refs` is not enough, since any old id would pass; the remedy is to record the owner's words as a decision.
- An agent's call can still supersede a delegated ruling that itself superseded the owner's decision; that is intended.
- Not covered: an agent can still end an owner's decision by `decision set` REJECTED or DEFERRED.

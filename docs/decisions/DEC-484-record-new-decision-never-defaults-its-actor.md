---
type: Decision
id: DEC-484
title: '`record new decision` never defaults its actor'
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-321]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:752b8d7d459980c9357e4d1e28d3d55655f80edd237b8eb40eeafaf8165c325a
---

**Decision:** a decision written with no actor is refused, naming both flags to pass (`actor=owner` for the owner's words, the caller's own actor for its own call). It is not defaulted from CE_ACTOR, which the task title asked for.

**Why:** a default would let the owner's words be recorded as an agent's call, or the reverse, with nothing said; the refusal writes nothing and its remedy is one flag.

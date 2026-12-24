---
type: Decision
id: DEC-497
title: record new checks its other id links, and unlink keeps the last closed task
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-368]
refs: [DEC-485]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:e6a6dad6ccd099f0fa429cc62d77f94afba17ced214186e510a2af14a7924ced
---

**Decision:** `record new` checks `refs`, `creates`, `amends` and `retires` as `decision link` does, or takes an id the session reserved; `decision unlink` also keeps the last closed task of an agent's BUILT call.

This changes DEC-485, which left those fields unchecked by `record new`.

---
type: Decision
id: DEC-495
title: Session close warns about commits on no remote, from local refs
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-366]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:a0743c4f6be1fca813beb83264a7ba64d190e7fc55dec31340261b10668b4301
---

**Decision:** `session close` counts HEAD's commits that no remote-tracking ref holds, before its own commit, and warns in its reply only.

- A warning, never a refusal; no network call.
- Quiet with no remote, or when only the close's own commit is unpushed, since otherwise nearly every close would warn.

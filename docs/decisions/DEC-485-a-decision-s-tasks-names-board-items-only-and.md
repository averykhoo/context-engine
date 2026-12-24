---
type: Decision
id: DEC-485
title: A decision's tasks names board items only, and decision unlink removes one
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-329]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:70ce8376c447b61a0e0c44db98317a035a9f7cd24b15a9e29cfd8ab76872b6f5
---

**Decision:** `decision link` and `record new` refuse a `tasks` value that is not a board item (or an id the session reserved), writing nothing, and `decision unlink <id> <target>` removes one entry.

- Unlink takes an entry whether or not it names a record, leaves the body and `body_sha` alone, and refuses a link in another field and the last task of an agent's BUILT call.
- The other link fields (refs, creates, amends, retires) are not checked by `record new`.

**Why:** a stray `tasks` entry could only be removed by a hand edit, and the refusal stops new ones.

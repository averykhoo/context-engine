---
type: Decision
id: DEC-493
title: task new refuses a near-duplicate by shared wording
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-326]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:155df59c5add253aaad86d1532b52e47a67dea3ed9d9ac33a71b44298e115eaa
---

**Decision:** `task new` refuses an item that reads like one of its kind until `--not-dup` names every match.

- Threshold 0.40; all closed items count; `task new` only.
- The comparison goes in the item's Log; a 5-word floor applies.
- An item that does not parse is passed over and named, never blocks filing.

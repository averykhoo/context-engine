---
type: Decision
id: DEC-486
title: criterion set --claimed-by chooses the claiming file a row names
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-314]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:2c39031e93b42a48cc936c7ec07f8ea8a83d440b27dcd4a1be7813865b68cc5b
---

**Decision:** `criterion set --claimed-by <file>` names which claiming file the `claimed by` cell holds, with or without a status change.

- It refuses, writing nothing, a file that does not claim the criterion, a row that is not `tested` or `manual`, and a table without the column.
- Without it, a cell that already names a claiming file is kept and the reply names the other claiming files; the cell is not recomputed.
- `criterion new` takes no flag: a new row is nearly always `planned`.

**Why:** with two claiming files the engine could only pick the first by name.

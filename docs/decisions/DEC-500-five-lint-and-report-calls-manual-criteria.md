---
type: Decision
id: DEC-500
title: 'Five lint and report calls: manual criteria, unlogged records, changed decisions, citations'
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-206, CE-234, CE-236, CE-245, CE-248, CE-307]
refs: [DEC-309]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:b21c204457f1e4b74d28e92ddcbc0f02f17f888955c4d24e4c0a5d1451bee5eb
---

**Decision:** the calls of CE-206, CE-234, CE-236, CE-245, CE-248 and CE-307.

- A `manual` criterion no open board item names is red (G-T8) and the status is refused at the write (DEC-309).
- A record or criterion row added with no op line is listed by `hk run start`, not by lint: history cannot be rewritten. The task's "closed" Log line half is dropped: a loose match on open items hit only real progress notes, and a hand-made close is reported through its hand-made record or foreign commit.
- An amended or superseded decision names its open citers in the reply, and `task show` names a superseded one; no refusal and nothing in lint.
- Every `<id> § <section>` on a line is checked when written and in an editable record; a stamped record at rest keeps the first only, so it stays green.
- Lint no longer reads a board item's Log for G-D3; `task new` and `task section` refuse a `file::symbol` lint would fail.
- `plan check` counts a path differing only in case as existing, and a new path does not exempt a bare name the repo has.

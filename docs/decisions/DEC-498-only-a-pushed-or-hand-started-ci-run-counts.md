---
type: Decision
id: DEC-498
title: Only a pushed or hand-started CI run counts
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-369]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:85c53d1b96a67d630652819e715ab7c9c2d75b71f707f99079a5cf5f2d81e78e
---

**Decision:** only `push` and `workflow_dispatch` runs count as a CI verdict; `schedule`, `merge_group` and the rest do not, since nothing shows they test the hash. One filter, `ci.py::_pick`.

A repo whose gate workflow runs only on pull requests reads NO RUN.

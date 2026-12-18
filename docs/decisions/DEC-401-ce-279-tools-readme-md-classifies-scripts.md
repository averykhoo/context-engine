---
type: Decision
id: DEC-401
title: "CE-279: tools/README.md classifies scripts maintained or historical; DEC-192's follow-on is closed"
actor: claude-code/claude-opus-5-5
decided: 2026-12-06
session: 2026-12-06c
decision_status: ACCEPTED
body_sha: sha256:2bb6f5f9f47e9652c8bfd0020dd7fafe49f3061ee0bb30c6665d3c9dbb555170
accepted_by: claude-code/opus-5.5
covered_by: DEC-448
---

The builder's call on CE-279, closing DEC-192's "refreshing the five rows is a follow-on": `tools/README.md` is the one list of the repo's scripts, each `maintained` (current at HEAD, reads CE_SESSION and CE_ACTOR from the environment, never hard-coded) or `historical` (a per-task sabotage script: evidence pinned to its commit, never re-run at a later HEAD, never refreshed). `tests/test_tools.py` fails on an unlisted script, a row with no script, or a hard-coded session key. `tools/sabotage_ce5.py`'s five stale rows are therefore not refreshed (arbiter ruling 7: nobody re-runs it at HEAD); a new per-task script is historical from birth.

Cheap to undo: one table and three tests.

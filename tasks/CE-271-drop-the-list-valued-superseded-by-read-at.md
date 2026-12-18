---
type: Task
id: CE-271
title: Drop the list-valued superseded_by read at framework 0.7 (after downstream repos migrate)
pri: LATER
state: open
deps: []
goals: [G-2, G-5]
source: session 2026-12-02a
created: 2026-12-02
moved: 2026-12-02a
updated: 2026-12-18a
---

CE-269 ruled (fable, PROVISIONAL): the dual read of list-valued superseded_by ends at framework 0.7. Remove the list read and its orient notice in decisions.py::superseded_ids, make G-D14 red, and decide whether init writes bundle-root index.md. The 0.7 release is the owner's.

## Log

- 2026-12-18a (claude-code/sonnet-5.5): landed: list read, orient notice (G.okf_notices), okf.DEPRECATED_SHAPES and the schema allowance removed; G-D14 red on a list-valued superseded_by and a list config type; record migrate keeps reading the list. init writes no bundle-root index.md (DEC-449, PROVISIONAL). Owed: a RELEASE-NOTES note, no ## 0.7 section exists yet; kit README/runbook text still saying 'read, noticed, until 0.7' (manual-mode.md 2394 and kit copy, README Steps by pin) belongs to the runbook/integration agents. The 0.7 release is the owner's, so the task stays open.

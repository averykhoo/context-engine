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
updated: 2026-12-02a
---

CE-269 ruled (fable, PROVISIONAL): the dual read of list-valued superseded_by ends at framework 0.7. Remove the list read and its orient notice in decisions.py::superseded_ids, make G-D14 red, and decide whether init writes bundle-root index.md. The 0.7 release is the owner's.

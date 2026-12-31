---
type: Task
id: CE-409
title: Lint fails a made-up record id in docs, code and tests, in the paths a repo lists
brief: G-D3 reads ids only in records; zanzibar has its own check to compare with
pri: LATER
state: open
deps: []
goals: [G-6]
source: session 2026-12-31b
created: 2026-12-31
moved: 2026-12-31b
updated: 2026-12-31b
---

A made-up or mistyped record id is caught only inside current records (`src/context_engine/guards.py::record_refs`, G-D3). In a contract, a doc, code or a test nothing catches it.

Reported 2026-12-31 by the zanzibar session, at the owner's request, from engine 8e253bb. Reproduced here on 90b925bc (0.7-beta), on a scratch clone: `CE-9999` and `DEC-9999` added to CLAUDE.md, docs/runbooks/gate.md, docs/engine.md, a source file and a test file; `lint` named none of them.

Proposed: a `[guards]` list of paths, code and tests included, in which every id of a configured series must name a record or an alias. Off while the list is empty, like the other doc guards. An explicit allow marker for a test or example that names a made-up id on purpose. Red when it reads too few files, so it cannot go blind.

Zanzibar's own check, to compare with: its check_task_citations in scripts/handoff_lint.py walks .py, .md, .lean and .txt outside `tasks/`, for the task series only, and caught all five planted ids (their report; not run here). It can drop that copy once this ships.

Done when: a planted id in each kind of file is red, an alias and an allowed example pass, and an adopter can switch it on from the kit's template.

---
type: Task
id: CE-348
title: Plan the split of owner words from user stories, and the migration (ASK-75)
brief: Design only; words to stories is many-to-many; existing stories are append-only and hashed
pri: NEXT
state: closed
deps: []
goals: [G-2, G-5, G-6]
source: session 2026-12-22b
created: 2026-12-22
moved: 2026-12-22b
updated: 2026-12-22b
status: deprecated
closed: 2026-12-22b
---

Plan how owner words become their own record kind, apart from user stories, and how existing records migrate (ASK-75, option A). Design only: build nothing in this task.

## What the owner asked for

> User stories may be aggregated over many actual comments or statements and may be entirely made up like a fable (the story not the model) with a sort of idea behind it, and a story may need to link to multiple records of what I said at different points in time?
>
> A seems good, can you figure out a migration plan

So the link is many-to-many: one story cites several words records from different dates, one words record can feed several stories, decisions and tasks, and a story may be an invented illustration of an idea rather than a paraphrase of one remark.

## Done when

A plan is tracked in the repo covering the words kind and its links, what a story becomes, every guard, operation, spec section and runbook that changes, how each existing story migrates, the adopting repos, the order of build slices, and the calls left to the owner.

## Traps

## Read first

- ASK-75 and its decision
- docs/framework/FRAMEWORK.md §3.2, §6.2, §6.5, §8.2, §11.4
- CE-330 (the 0.7 contract bump)

## Log

- 2026-12-22b (claude-code/opus-5.6): escalated: planner->fable, the plan's six open calls; four ruled in DEC-463, one is ASK-76, retiring US-26 and merging US-33 put off until after the cutover
- 2026-12-22b (claude-code/opus-5.6): closed: plan tracked in docs/evidence/words-stories-split-plan-2026-12-22.md, with rulings in DEC-463; the build is CE-349
  residual risk: none

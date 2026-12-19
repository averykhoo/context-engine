---
type: Task
id: CE-333
title: 'Trim story prose in code to a pointer: move incidents, dates and rejected options into task comments (DEC-453)'
brief: census .scratch/2026-12-19a/prose-census.md; check the record holds the text before cutting
pri: NOW
state: open
deps: []
goals: [G-1]
source: session 2026-12-19a
created: 2026-12-19
moved: 2026-12-19c
updated: 2026-12-19c
---

Trim story prose in code to a pointer: move incidents, dates and rejected options into task comments (DEC-453).

## Traps

- none yet

## Read first

- none yet

## Log

- 2026-12-19a (claude-code/opus-5.5): Census frozen at docs/evidence/prose-census-2026-12-19.md: ~600-700 true story lines, 86% of flagged passages already cite an id; working.py is about half; dedupe tools/sabotage_* provenance boilerplate; run the whole gate after (tests may pin docstrings).
- 2026-12-19b (claude-code/opus-5.5): DEC-454: the cleanup carries out the principle CE-334 drafts: a story cut from code lands in a task comment or decision first, and the code keeps the id.
- 2026-12-19c (claude-code/opus-5.5): DEC-455 (owner): run as a code review that removes the stories (review each file, move the story into its task or decision, leave the id), and do it first, before CE-330's integration. No lint check for now.

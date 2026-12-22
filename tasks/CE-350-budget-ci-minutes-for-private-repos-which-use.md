---
type: Task
id: CE-350
title: Budget CI minutes for private repos, which use CI for part of the gate only (DEC-464)
brief: 'Private free-plan repos: whole gate stays local; CI runs a small set within a minutes budget'
pri: LATER
state: open
deps: [CE-339]
goals: [G-6]
source: session 2026-12-22d
created: 2026-12-22
moved: 2026-12-22d
updated: 2026-12-22d
---

Private repos on free plans have limited CI minutes. They can use CI, but not for the whole gate, and the minutes need a budget (DEC-464, as amended by the owner on 2026-12-22).

## To settle

- Which checks are worth the minutes in such a repo: lint and the fast tests, on one OS, or only what a local run cannot cover?
- What the budget is per repo, and how a session sees what is left before it pushes. Check each host's current allowance and how it counts minutes per OS; do not assume them.
- What happens when the budget is spent: skip CI and say so, never a silent pass.
- Which adopting repos this applies to, and what their CI costs per push today.

Depends on CE-339, which makes CI as the whole gate an opt-in.

## Traps

## Read first

- DEC-458, DEC-464

## Log

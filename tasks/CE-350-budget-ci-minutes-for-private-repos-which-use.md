---
type: Task
id: CE-350
title: Budget CI minutes for private repos, which use CI for part of the gate only (DEC-464)
brief: 'default settled (DEC-530): written guidance first, no new code until a private repo needs it'
pri: LATER
state: open
deps: [CE-339]
goals: [G-6]
source: session 2026-12-22d
created: 2026-12-22
moved: 2026-12-22d
updated: 2026-12-31a
---

Private repos on free plans have limited CI minutes. They can use CI, but not for the whole gate, and the minutes need a budget (DEC-464, as amended by the owner on 2026-12-22).

## To settle

Settled by DEC-530 (owner, 2026-12-30), as the default for a private repo on a free plan:

- The whole gate runs locally. CI runs lint and the fast tests only, on Linux only, before a push of main.
- Budget: at most half the account's monthly minutes, shared across its private repos.
- When it is spent: skip CI and say so; never count it as a pass.
- Written guidance first (the kit's runbooks and the contract's gate text), no new code until a private repo needs it.

Still to look up at build time: the host's current allowance and how it counts minutes per OS; which adopting repos are private.

Done when: the guidance is in the kit with the checked numbers and their date, and a repo can follow it by hand.

## Traps

## Read first

- DEC-458, DEC-464

## Log

- 2026-12-30e (claude-code/opus-5.6): The owner agreed the default in DEC-530. Ready to write; not started, on their word.
- 2026-12-31a (claude-code/opus-5.6): 1d1d569: CE-303, CE-350, CE-90, CE-404: the owner's three decisions written into the tasks (DEC-528..530)

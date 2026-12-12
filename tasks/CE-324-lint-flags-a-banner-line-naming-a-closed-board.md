---
type: Task
id: CE-324
title: Lint flags a banner line naming a closed board item; the banner holds no task state (US-35)
brief: Lint G-W14 fails a banner line naming a closed task, ask, baton or pause (DEC-444); banner set/close refuse it
pri: NOW
state: closed
deps: []
goals: [G-6]
source: session 2026-12-12c
created: 2026-12-12
moved: 2026-12-12c
updated: 2026-12-12c
status: deprecated
closed: 2026-12-12c
---

US-35 (owner 2026-12-12c): banners in adopting repos go stale where they name tasks. The rule exists (DEC-163; procedures § Clean close step 3: the banner holds durable lines only, never what orient generates) but nothing enforces it.

Census 2026-12-12c (ids cited in each HANDOFF.md `## Banner`): adhoc 12 of its tasks, 17 decisions and a pause record; audio-workspace 5 tasks; intervals 4 task ids (one of them `CE-263`, theirs) and an ask; zanzibar none; python-peass none; this repo CE-182 (closed 2026-12-12a, so its banner line is now stale) plus 9 CE ids cited as provenance.

Proposal: lint (a G-W rule) and `session close --banner` warn when a banner line names a board item (task, ask, pause, baton) that is closed, and refuse a banner line whose content is that item's state; citing a decision or a task as provenance for a rule stays allowed. Decide warn vs red with the owner (existing adopters would go red). Also the kit README / contract banner line says so in plain words.

## Log

- 2026-12-12c (claude-code/sonnet-5.5): escalated: planner->fable, 2 calls. Rulings PROVISIONAL (ruled_by fable arbiter): (1) closed task cited anywhere in a banner line is red (G-W14); (2) session close refuses too. Plan: .scratch/2026-12-12c/ce324/plan.md; rulings: fable-rulings.md. Lint id G-W14.
- 2026-12-12c (claude-code/sonnet-5.5): builds lint G-W14 (banner line naming a closed board item; red per DEC-444)
- 2026-12-12c (claude-code/sonnet-5.5): closed: built 1090a1b per DEC-444/DEC-445; verifier PASS after fix round 1

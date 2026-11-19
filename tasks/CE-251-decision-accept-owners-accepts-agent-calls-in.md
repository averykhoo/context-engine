---
type: Task
id: CE-251
title: decision accept --owners accepts agent calls in an owner decision's amendments
brief: 14 in audio-workspace now read ACCEPTED unreviewed; check adhoc's 27 too
pri: NEXT
state: open
deps: []
goals: [G-6]
source: session 2026-11-19b
created: 2026-11-19
moved: 2026-11-19b
updated: 2026-11-19b
---

`decision accept --owners` accepts agent calls held in an owner decision's amendments

The audio-workspace 0.6 upgrade (CE-241, 2026-11-19) ran `decision accept --owners` as RELEASE-NOTES says: it accepted 112 owner decisions keyed on frontmatter `actor: owner`. 14 of them hold agent calls in their amendments (D-312, 328, 368, 374, 376, 381, 386, 388, 389, 410, 411, 418, 419, 426); D-426's says "Agent decision under D-413, PROVISIONAL and cheap to reverse". They now read ACCEPTED though the owner never reviewed those calls. Evidence: `.scratch/ce241-audio/verify.md` § 5. adhoc's 27 were not checked for this.

Decide: should `--owners` skip (or list) records whose amendments carry a non-owner actor, and how an amendment's own status is shown? Then check adhoc's 27.

## Traps

## Read first
- DEC-347; the `decision accept` op; FRAMEWORK §6.5

## Log

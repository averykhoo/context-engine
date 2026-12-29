---
type: Task
id: CE-399
title: Fix what the 0.7 framework text gets wrong or leaves out, before the owner reads it
brief: 43 checked mismatches between FRAMEWORK.md and the engine; the ones in owner-approved parts wait for a yes
pri: NEXT
state: closed
deps: []
goals: [G-1]
source: session 2026-12-28a
created: 2026-12-28
moved: 2026-12-28a
updated: 2026-12-28a
labels: [bug]
status: deprecated
closed: 2026-12-28a
---

The owner reads the whole framework before the milestone is called done (DEC-437's amendment) and asked whether the 0.7 text is up to date. Five readers checked it against the engine and a verifier judged their 44 findings: 43 real, 11 of them worth fixing before the owner reads (parts described as built that are not, where the owner's words are kept, the push rule, what "counts" means), 32 small.

Done when: each real finding is fixed in place, in the kit copies and in the kit README where they repeat it, but for those the owner must approve first (§1, §6.5, the contract), which are put to the owner as exact text; an independent verifier has read the diff.

## Log

- 2026-12-28a (claude-code/opus-5.6): Applied but for three texts that need the owner's yes: P10 (a pause record's notes may cite scratch files), §6.5's Accept bullet (a call an owner record covers is neither counted nor listed in the digest), and §6.5's example actor. The contract's coordinator rule needs no change: §6.6's roster now names both ways to own a task. Found and left out: the kit's charter skeleton has no Next milestone or Last rerank line (§6.14 needs both); record new words takes a quote, though a words record is a whole message.
- 2026-12-28a (claude-code/opus-5.6): closed: All 43 checked mismatches are fixed, the last three on the owner's yes (DEC-519)
  residual risk: none

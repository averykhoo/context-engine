---
type: Task
id: CE-305
title: "contract: a repo's CLAUDE.md may narrow the committed actor (DEC-324)"
brief: contract wording only, with the 0.7 bump (ASK-67); the engine half is CE-216
pri: LATER
state: closed
deps: [ASK-67]
goals: [G-6]
source: session 2026-12-10b
created: 2026-12-10
moved: 2026-12-22d
updated: 2026-12-22d
status: deprecated
closed: 2026-12-22d
---

contract: a repo's CLAUDE.md may narrow the committed actor (DEC-324)

The last part of DEC-324, left when CE-216 closed: the contract gains a line saying a repo's CLAUDE.md may narrow the committed actor's form further (to a role, as ASK-37's option B). The engine half (the normalized `<harness>/<model>` form, DEC-427) landed in c58490a under CE-216. Contract wording waits for the next framework version bump (ASK-67, 0.7). Until this lands, DEC-324 is not BUILT.

## Traps

- `kit/contract.md` and `docs/framework/contract.md` must stay byte-equal (lint G-D0); change the kit copy and carry the repo copy with the 0.7 bump, not alone.

## Read first

- DEC-324, DEC-427, ASK-67
- tasks/ASK-37-actor-strings-put-model-ids-into-committed.md (option B)

## Log

- 2026-12-10b (claude-code/sonnet-5.5): The contract Gate paragraph for CE-306's route (framework 0.7) stays with this task / ASK-67; CE-306's owner questions are ASK-72 and ASK-73.
- 2026-12-10b (claude-code/sonnet-5.5): CE-306 (DEC-428): at 0.7 the contract's Gate paragraph says a task's commit of code needs a green gate run --tests run (those tests and the readers, recorded) or a whole run on the scope's id, and the whole gate runs at a batch's end, before every push and when change outgrows its tests; full wording: docs/evidence/ce306-contract-gate-0.7-2026-12-10.md
- 2026-12-22d (claude-code/opus-5.6): closed: Carried by framework 0.7 (46e8f6b5, CE-330); verified independently; CI green on bfb34f80 (run 51237426368)

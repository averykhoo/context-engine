---
type: Task
id: CE-302
title: Reword principles-why P8 and ask decide's PROVISIONAL line at the next contract version bump (DEC-394)
brief: Not before a contract version bump; a reviewer's acceptance never reads as the owner's
pri: LATER
state: closed
deps: []
goals: [G-3, G-7]
source: session 2026-12-09a
created: 2026-12-09
moved: 2026-12-22d
updated: 2026-12-22d
status: deprecated
closed: 2026-12-22d
---

Reword the two texts that still say an agent's call stays PROVISIONAL until the owner confirms it, at the next contract version bump (DEC-394, DEC-389, DEC-390).

DEC-389 reworded FRAMEWORK P8 and the kit README for DEC-342: a reviewer (fable) may accept an agent's call, recorded with `accepted_by`. Two texts still say only the owner confirms:

- `docs/framework/principles-why.md`, P8's entry.
- The body `ask decide` writes into a decision (`src/context_engine/working.py`, the `ask.decide` op): "PROVISIONAL until the owner confirms it (`decision accept` on this decision) or overturns it (`ask answer ...`)". A bare `decision accept` from an agent is now refused without `--covered-by`/`--gap`/`--built`.

The owner ruled (DEC-394, "Okay to all recommendations" on the CE-237 r2 question) that both wait for the contract's next version bump, with the other kit-contract lines (CE-207, CE-228, CE-229, CE-262).

## Traps

- Not before a contract version bump: the kit text ships to adopting repos.
- A fable acceptance must never read as owner agreement (CE-237): the new wording names the reviewer's acceptance apart from the owner's.

## Read first

- DEC-342, DEC-389, DEC-390, DEC-394; .scratch/ce-237-r2/fable-rulings.md (O7)
- docs/framework/principles-why.md (P8); src/context_engine/working.py (ask.decide)

## Log

- 2026-12-18a (claude-code/sonnet-5.5): code and docs halves landed (ask.decide body and log line text, principles-why P8, pinned by tests); the contract line (Decision status rule) remains for the 0.7 integration
- 2026-12-22d (claude-code/opus-5.6): closed: Carried by framework 0.7 (46e8f6b5, CE-330); verified independently; CI green on bfb34f80 (run 51237426368)

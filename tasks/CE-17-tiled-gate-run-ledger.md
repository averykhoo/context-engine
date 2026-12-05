---
type: Task
id: CE-17
title: "Gate split into parts with a run ledger keyed on each part's input hash; orient() shows tested and untested"
brief: 'G-V1 built (CE-78 scopes, CE-181 parts, gate run --stale): verify, close; §8.5 drops the orient clause; G-V3 is CE-135'
pri: NOW
state: closed
deps: [CE-1]
source: session 2026-10-08b
created: 2026-10-08
moved: 2026-12-05c
updated: 2026-12-05c
closed: 2026-12-05c
goals: [G-7, G-1]
status: deprecated
---

US-10; serves FRAMEWORK P15 (an agent that starts with no context knows what is tested). Two steps:

1. **Spec change** (a §13 row): add parts to G-V1: a long suite is split into named parts that
   run separately and may run in parallel; each part's ledger row is keyed on a hash of its
   declared inputs (the source paths it covers, its own tests, config, interpreter and lockfile),
   with the whole content tree as the fallback when no inputs are declared. Make verification
   state an engine concern, not zanzibar-only (§8.0.1). Add "tested or untested on this tree,
   per part" to `orient()` (§6.1, AC-17). Decide whether G-V1 joins the §11.1 minimum set.
2. **Build:** `gate run [tile...]` / `gate status [--require commit|push]`, a ledger file per
   part run, under the G-V3 lock; criteria first.

## Traps

- **An input hash that misses an input says "tested" when it is not**, the worst failure this
  can have. Declared inputs need a check that catches an undeclared one (e.g. a part importing a
  module outside its inputs), and the sabotage rule (DEC-11) applies: change an input, watch the
  row go stale.
- Parallel parts share CPU and the 8 GB WSL cap with other sessions (global `CLAUDE.md`).
- G-V4: no exit codes through pipes; one part per command; logs from `mktemp`.
- This repo's suite is one test today; the real trial needs intervals or zanzibar.

## Read first

- `docs/framework/FRAMEWORK.md` §8.5, §6.1, §8.0.1, §11.1
- intervals `tools/gate.py`, `tests/test_gate_ledger.py`; zanzibar `scripts/gate_status.py`,
  `scripts/gate_lock.py`, `.gate-runs/`

## Log

- 2026-10-11c (claude-code/claude-opus-5-5): §13 is retired (DEC-26): make the G-V1 spec change in FRAMEWORK.md in place; the why goes in a decision or story, not a change row.
- 2026-11-20d (claude-code/claude-opus-5-5): rerank: G-V1 is built (CE-78, CE-181) and FRAMEWORK §8.5 drops the orient clause; verifying and closing it turns 3 coverage rows done (milestone exit criterion 1, G-7)
- 2026-12-05c (claude-code/claude-sonnet-5-5): escalated: planner->fable: four open calls ruled A (reword AC-60 + LATER item deps CE-135; G-V1 stays in 11.2; keep JSONL ledger; new criterion for scope-guard trap)
- 2026-12-05c (claude-code/claude-sonnet-5-5): closed: G-V1 parts and run ledger verified and claimed (AC-60, AC-61, AC-235); commit 244b869
  residual risk: INV-271, INV-272

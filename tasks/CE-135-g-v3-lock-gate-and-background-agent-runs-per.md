---
type: Task
id: CE-135
title: 'G-V3: lock gate and background-agent runs per tree, and key the engine write lock on the tree hash or rule it per repo'
brief: part 1 built (commit); part 2 waits on ASK-46
pri: NOW
state: closed
deps: [ASK-46]
goals: [G-7]
source: session 2026-10-23f
created: 2026-10-24
moved: 2026-12-05c
updated: 2026-12-05c
status: deprecated
closed: 2026-12-05c
---

FRAMEWORK §5.5 rule 5 and §8.5 G-V3: background agents, gates and engine writes use locks keyed on the tree hash. What exists (2026-10-24): one engine write lock per repo (`lock.py::FileLock`, `[engine] lockfile`); gate runs and background-agent runs take no lock. Filed by CE-93's fix round, which dropped the spec's *Built so far* marker on rule 5 (CE-17 was cited for the gate lock; nothing tracked the write lock's key).

Two parts:
1. A lock on gate runs and background-agent runs for the same tree (CE-17's run ledger runs under it).
2. The engine write lock: key it on the tree hash, or have the owner rule that one per repo is the standard (a rule change: a decision record and a RELEASE-NOTES line, and `docs/engine.md` § The engine lock updated).

## Traps

- A write lock keyed on the tree hash changes key with every write; check what "the same tree" means for writes before building part 2.

## Read first

- `docs/framework/FRAMEWORK.md` §5.5 rule 5, §8.5 G-V3; `docs/engine.md` § The engine lock

## Log

- 2026-11-20d (claude-code/claude-opus-5-5): rerank: G-V3 is the one §8 guard neither built nor deferred in fact (milestone exit criterion 1, G-7)
- 2026-12-05c (claude-code/claude-sonnet-5-5): escalated: planner->fable: background-agent half (a)+(c), refuse not wait, no new criterion, lock per run (plan.md Rulings)
- 2026-12-05c (claude-code/claude-opus-5-5): escalated: builder fix after 2 FAILs ran on opus
- 2026-12-05c (claude-code/claude-opus-5-5): closed: Part 1: one gate run per working tree, RunLock (f8f5e4e); part 2: locks keyed on the working tree per DEC-382 (7e079fe); both verified PASS
  residual risk: none

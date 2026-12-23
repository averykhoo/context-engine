---
type: Task
id: CE-222
title: 'Gate runbook: report what a clean checkout skips; run local-data tests in the main tree before push'
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-11-10b
created: 2026-11-10
moved: 2026-12-22d
updated: 2026-12-22d
status: deprecated
closed: 2026-12-22d
---

Make the gate runbook name the tests a clean checkout skips (adhoc's layer-2 note, 2026-11-10; audit item 11). In adhoc, a fresh-clone gate skips about 180 tests that need local data, so a green clean-checkout or CI gate never runs them.

- Every green from a clean checkout or CI reports its skip count and why.
- Before a push, the tests that need local data run in the main tree as a separate step.

Changes: kit/docs/runbooks/gate.md § Running it (the docs/runbooks copy stays byte-equal, LF). Check whether tools/linux_gate.py and CI here skip anything for that reason, and say so in the item's close.

## Log

- 2026-11-17b (claude-code/claude-opus-5-5): 2026-11-17 feedback F22 (adhoc AD-112 item 22, adhoc ledger 2026-11-17a 'no CI on this repo'): push assumes CI; recording no CI once so push skips the watcher is new, unfiled; evidence docs/evidence/engine-feedback-2026-11-17.md
- 2026-12-06k (claude-code/claude-opus-5-5): DEC-412 (zanzibar ZK1a): add a cadence row to gate.md: a scoped quick check per commit, the full gate per batch and per push; the contract may bless it at the next version bump.
- 2026-12-18a (claude-code/sonnet-5.5): a5b551a: runbook part landed (gate.md: cadence row, skip report, local-data tests before push). Remains: the contract part, in the 0.7 integration. Checked: neither CI nor tools/linux_gate.py skips tests for local data here.
- 2026-12-22d (claude-code/opus-5.6): closed: Carried by framework 0.7 (46e8f6b5, CE-330); verified independently; CI green on bfb34f80 (run 51237426368)

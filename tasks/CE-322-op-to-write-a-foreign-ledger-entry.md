---
type: Task
id: CE-322
title: Op to write a foreign ledger entry
brief: CE-65 is the baseline; write kind foreign
pri: LATER
state: closed
deps: []
goals: [G-2]
source: session 2026-12-11b
created: 2026-12-11
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

Op to write a foreign ledger entry

No operation writes a `kind: foreign` ledger entry, so reconciling foreign commits is by hand.
Source: python-peass feedback, bullet 10.
Verified: `ledger.py::KINDS` has "foreign"; grep finds no op that writes one. CE-65 is the baseline.
Fix: an op (reconcile) that writes the entry.

## Traps

## Read first

- python-peass docs/context-engine-feedback.md, 2026-12-07 adoption review, bullet 10

## Log

- 2026-12-24b (claude-code/sonnet-5.6): closed: hk reconcile writes the foreign ledger entry (5226fb15, 724da530)
  residual risk: INV-299

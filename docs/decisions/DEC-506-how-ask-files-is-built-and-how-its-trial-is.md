---
type: Decision
id: DEC-506
title: How ask-files is built and how its trial is judged
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-361]
refs: [DEC-476, DEC-503]
decided: 2026-12-25
session: 2026-12-25a
body_sha: sha256:2417da8b580a2ffdec65360285bb5397bd807429c391ce5c7ee2d6b9937a390e
---

**Decision:** the calls made for CE-361 before and during the trial.

- The tool is a module run with `-m`, not an engine operation, so dropping it leaves no operation or manual-mode page behind.
- A place whose quoted line is not at its line is dropped and its location named; kept sentences are printed as unchecked. It sends only git-tracked files, never the handoff, the contract or a record.
- The pass rule, fixed before the trial: over 20 answers no misleading one, at most 2 wrong and at most 5 missed.
- The direct-read arm is Sonnet given the whole file; the reader subagent's cost is an estimate and its correctness not measured.
- On a fail the tool is left out of the merge, not deleted from its lane, and no hook is built.

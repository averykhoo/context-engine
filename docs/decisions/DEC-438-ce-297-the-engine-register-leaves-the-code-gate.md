---
type: Decision
id: DEC-438
title: 'CE-297: the engine register leaves the code gate scope; orient drops its entry count'
actor: claude-code/sonnet-5.5
decision_status: ACCEPTED
tasks: [CE-297]
decided: 2026-12-12
session: 2026-12-12a
body_sha: sha256:b73dbc2ab9488ba41490577a965c022d7d59b17df655dbedcf9b3aba2ec0deb3
accepted_by: claude-code/opus-5.5
covered_by: DEC-442
---

Agent call under CE-297 (cheap to undo; an agent's call, not owner words). Two open calls from the
CE-297 plan (`.scratch/2026-12-12a/ce297/plan.md`) were read by a fable reader, which ruled them.

1. Take `src/context_engine/REGISTER.md` out of the `code` gate scope (option a) and drop the entry
   count from orient's "Engine register" line, so orient only stats the file. Seven tests stay readers
   (measured 2026-12-12a by the scope guard); the alternative, 70 readers, would add about 271 s to
   every `gate run --readers` and `--tests` run, against about 21 s. The count stays one command away:
   `context-engine register show --engine`. Rejected: a synthetic register fixture in the tests (orient
   tests would run on a fake register), leaving it in scope (every residual-filing close stales `code`),
   moving it out of `src/` (package data must live in the package).
2. Adopters are not fixed in CE-297. A follow-up task proposes adding `docs/invariants.md` to the kit
   template's example `[gate.scopes.code] exclude`, in preference to a lint guard that would turn
   existing adopters red.

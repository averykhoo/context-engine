---
type: Decision
id: DEC-398
title: 'CE-279: a check of the commit is a push check keyed on the commit, not a gate part'
actor: claude-code/claude-opus-5-5
decided: 2026-12-06
session: 2026-12-06c
decision_status: PROVISIONAL
body_sha: sha256:00474cf2ff91247cef1993496d10126269e781f09b867df23366f823a807de35
---

The builder's call on CE-279 (planner's plan, arbiter's rulings of 2026-12-06): a check of the commit, such as this repo's Linux check (tools/linux_gate.py), is declared as `[gate.push.<name>]` with `{rev}` in its command, and its row is keyed on the commit it tested, never on scope ids (`scopes: {}`, `kind: push`).

Rejected: a `[gate.parts]` entry. Parts exclude scope `readers` (DEC-296), which this repo uses, and a part records every working-tree scope id, which the Linux check never tested (it clones HEAD): that would read green on files it did not run. Keyed on the commit sha, not its tree id: it fails closed, and a message-only amend before a push costs only a re-run (arbiter ruling 2).

Cheap to undo: one config table and one row kind.

---
type: Decision
id: DEC-399
title: 'CE-279: gate run --push composes the local gate and the push checks under one lock'
actor: claude-code/claude-opus-5-5
decided: 2026-12-06
session: 2026-12-06c
decision_status: ACCEPTED
body_sha: sha256:4b5373bd6cf2b612bd2633a80859db527a021b96b8efa60e2226d5db75eab29c
accepted_by: claude-code/opus-5.5
covered_by: DEC-448
---

The builder's call on CE-279: `context-engine gate run --push` is the one push check. Under one lock hold it resolves HEAD once, refuses while the `require` scope has an uncommitted change, runs the local gate only where no green run covers it (`--fresh`: always, the literal reading of "every push runs the whole gate"), then every `[gate.push]` check on that sha, in sequence (DEC-298: no built-in parallelism; arbiter ruling 5). `gate status --require <scope>+push` is green only when the readers or parts are covered, every push check passed on HEAD with its command now, and nothing in the scope is uncommitted.

OWNER, not decided here: whether a push means a fresh local run every time (CLAUDE.md § Gate names `--push --fresh`, the literal reading) or a recorded green on the current content ids is enough. One flag in the docs answers it; no code changes.

Cheap to undo: a flag in three runbook sentences.

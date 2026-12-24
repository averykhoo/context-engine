---
type: Decision
id: DEC-489
title: A yes to a DEFERRED decision is a new owner decision that supersedes it
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-353]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:4561a749e1b087ac446a28ec9c453fc28a8819fafa39a232d8e455f79b1ac324
---

**Decision:** a yes to a DEFERRED decision is a new owner decision (or `ask answer`) that supersedes it, with no amendment first; a no is the owner's words by `record amend --speaker owner`, then REJECTED. BUILT is only for something already built.

- Both refusals, orient and the by-hand pages name that route.
- `decision set` refuses PROVISIONAL on the owner's own decision where the enum has ACCEPTED, which closes the DEFERRED, PROVISIONAL, `decision accept` path.
- `decision supersede` refuses a DEFERRED replacement unless the old decision is itself DEFERRED or REJECTED: a deferral settles nothing.

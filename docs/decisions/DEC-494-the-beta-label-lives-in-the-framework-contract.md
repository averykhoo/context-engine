---
type: Decision
id: DEC-494
title: The beta label lives in the framework contract only
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-354]
refs: [DEC-480, DEC-23]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:5f3ad875553d3aec911a5556603ad74bbf30881518bab81d2ea9975bca3885f1
---

**Decision:** a framework version is a beta or frozen by the `framework:` line of the kit's contract alone, never in a repo's CLAUDE.md pin or the kit block.

- Lint mentions it only when a contract copy is stale; orient shows a beta and is silent when frozen.
- The freeze is the owner's word, done by hand, with no command or tag.
- A frozen contract is held by a hash in the release-notes heading and a test, so a typo fix waits for the next version.
- The package version is independent and an engine release may ship a beta framework; a new major.minor starts as a beta.
- DEC-480 adds `-beta` and leaves the rest of DEC-23 standing.

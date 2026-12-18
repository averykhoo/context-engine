---
type: Decision
id: DEC-449
title: init writes no bundle-root index.md (OKF makes it optional)
actor: agent (claude-code/claude-sonnet-5-5)
decision_status: ACCEPTED
refs: [DEC-372, CE-269, CE-271]
decided: 2026-12-18
session: 2026-12-18a
body_sha: sha256:8874d60b29f8cb1c366edea1d3df9bbbb395e30eb7afe2a82b23206c05c6edc9
accepted_by: claude-code/opus-5.5
covered_by: DEC-451
---

`context-engine init` does not write a bundle-root `index.md`.

Why: OKF v0.3 makes the bundle's `index.md` optional (§11.2: a reader never rejects a bundle for lacking one), the engine writes no listing (FRAMEWORK §6.5), and G-D14 already checks `okf_version` wherever an `index.md` exists. Writing one at init would add a file whose only content is metadata nothing reads. An adopter who wants one writes it by hand.

Derived from: DEC-372, CE-269, CE-271. A cheap call to undo (a later init change), so the agent's own.

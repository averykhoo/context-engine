---
type: Decision
id: DEC-375
title: 'CE-17: AC-60 reworded to what is built; parallel gate parts deferred to CE-135'
actor: claude-code/claude-sonnet-5-5
decision_status: ACCEPTED
decided: 2026-12-05
session: 2026-12-05c
body_sha: sha256:34cc2cce7ec2dc9bbf14e2ce4f2a315223c0b10ed4943b5d6e58de5f306337b6
refs: [CE-17, ASK-58]
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-397
---

Agent call (ruled fable, planner open call 1, option A), PROVISIONAL. US-10 says parts run separately, 'maybe in parallel'. AC-60 said 'in parallel where they allow it'. Parts are built as separate commands, so separate processes can run them, but the run ledger's append is unlocked until G-V3 (CE-135), so an engine-run parallel gate run cannot be built safely yet. AC-60 now says what is built and names the unlocked append; LATER item CE-276 (deps CE-135) carries the parallel run. The owner can overturn this. Links: US-10, CE-17, CE-135, CE-276.

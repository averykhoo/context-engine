---
type: Story
id: US-32
title: Checks over docs do not cover the engine's record commits; deconflict engine records and a repo's own gate (zanzibar feedback 2026-12-07 and 2026-12-11, owner)
actor: owner
story_status: live
goals: [G-6]
date: 2026-12-11
body_sha: sha256:2d402c23d116f974357a9bd3fe0ea1c906905e2d2f23f77cd98fabb61e30d96a
---

Hold on so of the record commit breaks lean but I need to update lean in a record isn't that something that will never reconcile

Also record in context engine feedback that tests on docs probably shouldn't cover the record commits otherwise that breaks the sequencing, and include this specific case as a study

And we should figure out how to deconflict engine records and lean, and also add this to the engine feedback if it's not in there

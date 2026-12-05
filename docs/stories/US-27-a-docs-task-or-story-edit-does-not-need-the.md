---
type: Story
id: US-27
title: A docs, task or story edit does not need the full code or fuzz gate; new tests do
actor: owner
story_status: live
goals: [G-6, G-7]
date: 2026-12-03
body_sha: sha256:2213f870673eae0f39d108de63259bdb25a0171fb2d188070feab806bc1b57a4
---

New thing to note - changes to docs or tasks should not require a full code test or fuzz gate, since logic didn't change. Updates to stories can check tests exist (or if stories are marked pending) and of course new tests mean the full gate. There are probably more implementation details but I don't want a markdown edit to cause the full gate to be red and need an hour of tests. This might be a principle maybe, it's happened a few times now in different repos, currently in zanzibar

## Amendments

- **2026-12-05b (claude-code/claude-opus-5-5):** Not sure about story edit, since if the story changed presumably the test should too? but it's possible to narrow a story or add pending ones and that shouldn't trigger a full gate yes

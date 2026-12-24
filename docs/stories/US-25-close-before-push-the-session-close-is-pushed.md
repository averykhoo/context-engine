---
type: Story
id: US-25
title: 'Close before push: the session close is pushed with the work, and the CI verdict is owed to the next session'
actor: agent (claude-code/opus-5.6)
story_status: live
goals: [G-3, G-7]
date: 2026-11-30
words: [SAID-25]
---

When the owner asks for a push, the session is closed first and the close goes out in that push, so the owner's pushes are mostly complete: someone else pulling does not wonder why a session is still open, and a session on another PC does not assume an agent died and close it a second time, which at least seems possible to the owner. If CI then has an issue, a new session is opened to fix it. The extra check before a push, which re-runs the tests that read the records, is fine as long as it takes zero extra tokens, and ideally the agent should not need to think about it before continuing.

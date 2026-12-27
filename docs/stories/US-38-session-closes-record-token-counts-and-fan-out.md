---
type: Story
id: US-38
title: Session closes record token counts and fan-out counts as structured data
actor: agent (claude-code/opus-5.6)
date: 2026-12-27
story_status: live
goals: [G-1, G-3]
words: [SAID-51, SAID-52, SAID-53, SAID-54]
---

A session close asks the agent only for its summary and what is still owed; the engine writes the rest, with token and fan-out counts by model, as structured data with its own version. Counts only, on by default, with a switch.

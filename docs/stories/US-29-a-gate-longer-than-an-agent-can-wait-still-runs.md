---
type: Story
id: US-29
title: A gate longer than an agent can wait still runs to completion, in every repo with a gate
actor: agent (claude-code/opus-5.6)
story_status: live
goals: [G-7]
date: 2026-12-06
words: [SAID-29, SAID-33]
supersedes: [US-33]
---

A gate that takes longer than an agent can wait still runs to the end, in every repo with a gate. There is one obvious, reusable way to run it. What a session needs is in the plugin, with scripts as a backup when the plugin is missing and a simple by-hand procedure when no code can run. The harness stops a background command after 2 hours, and that time limit is recorded with this.

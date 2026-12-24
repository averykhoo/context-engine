---
type: Story
id: US-9
title: Build the whole framework, dogfood it here, then deploy it across every repo; no server to manage
actor: agent (claude-code/opus-5.6)
date: 2026-10-08
story_status: live
goals: [G4, G6, G7]
words: [SAID-9]
---

The end goal is to build the entire system described in FRAMEWORK.md as something the owner can deploy across all their repos. There is one versioned implementation, which starts in this repo and is dogfooded here; how new repos adopt it is figured out after that. It should just be text in a repo that Claude Code manages: a server the owner has to start and manage is an anti-goal, though it can start its own server as a ritual if needed.

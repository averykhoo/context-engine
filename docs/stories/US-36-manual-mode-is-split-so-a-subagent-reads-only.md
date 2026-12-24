---
type: Story
id: US-36
title: manual-mode is split so a subagent reads only the fraction it needs
actor: agent (claude-code/opus-5.6)
story_status: live
goals: [G-6]
date: 2026-12-12
words: [SAID-36]
---

Manual mode is broken up so that a coordinator tells subagents to do things and a subagent needs only a fraction of it, and so a lot less context. Some possible splits are compared by total token cost, and the owner wants the cheapest, counting the rest of the overhead (Claude Code itself, the remote control feature, memory files, CLAUDE.md), which is expected to shift the sweet spot, and cache hits and timeouts; a subagent probably should read the shared part as well as its own. If the maths does not work out, it can be found by experiment, for example by starting a subagent without the plugin in a CLI and checking its context size.

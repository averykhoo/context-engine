---
type: Story
id: US-36
title: manual-mode is split so a subagent reads only the fraction it needs
actor: owner
story_status: live
goals: [G-6]
date: 2026-12-12
body_sha: sha256:58ae869fe7467b0b3d12d43fb0dd0e030da1efa00fa35988e635d5e10d08b02d
---

Actually yes make this a task, let's break up manual mode so a coordinator tells subagents to do stuff and a subagent only needs a fraction of it, so each needs a lot less context. Can you come up with some possible splits then do some math to figure it the total token cost for each option and minimize cost

## Amendments

- **2026-12-13a (claude-code/opus-5.5):** No wait you need to include the rest of the overhead, Claude code itself has a bunch of stuff, and the remote control feature also adds stuff, there are memory files, claude.md, etc that add overhead and that are expected to shift the sweet spot. And I'm guessing that for the subagent to have enough context about what it's doing, it probably should read the shared part as well as its own? 

  After adding up the stuff for manual mode plus all the overhead and then accounting for cache hits and timeout, we want the cheapest option. If mathndoesnt work out we can experiment and you can start a subagent without the plugin in a cli and check it's context size or something

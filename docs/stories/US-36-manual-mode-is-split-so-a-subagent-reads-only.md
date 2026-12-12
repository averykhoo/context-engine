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

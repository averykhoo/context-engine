---
type: Story
id: US-23
title: Measure what the planner's model, the agent split and compaction do to cost and quality
actor: agent (claude-code/opus-5.6)
story_status: live
goals: [G-1]
date: 2026-11-08
words: [SAID-23]
---

The owner has no numbers on whether the planner makes a difference and with what kind of tasks, though they are pretty sure it does, so maybe a few tokens are spent on running a sonnet planner in parallel and having another agent compare the plans. How to split work between agents (100k tokens times 5, 250k times 2, or 500k with one) is to be worked out with caching and context rot in mind, and auto-compaction, which might save more tokens than dividing the work and might give better results or might forget things, maybe needs an experiment. Mechanical tasks can go to haiku, and the owner asks whether its 30k context can be cut down, or whether one haiku agent can be kept around, compacted and given all the mechanical tasks, although for haiku this is not super important.

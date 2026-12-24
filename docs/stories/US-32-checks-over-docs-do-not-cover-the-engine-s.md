---
type: Story
id: US-32
title: Tests on docs probably should not cover the engine's record commits; how to deconflict engine records and Lean should be figured out
actor: agent (claude-code/opus-5.6)
story_status: live
goals: [G-6]
date: 2026-12-11
words: [SAID-32]
---

If a record commit breaks a repo's Lean check, and updating Lean needs a record, the two may never reconcile. Tests on docs probably should not cover the engine's record commits, since otherwise that breaks the sequencing. How to deconflict engine records and Lean should be figured out, and this goes into the context engine feedback with this specific case as a study.

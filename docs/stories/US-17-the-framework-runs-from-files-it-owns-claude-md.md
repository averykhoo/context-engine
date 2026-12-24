---
type: Story
id: US-17
title: The framework runs from files it owns; CLAUDE.md should carry something like a short bootloader pointer, and the framework's own agent roles are defined in it
actor: agent (claude-code/opus-5.6)
story_status: live
goals: [G4, G6, G7]
date: 2026-10-13
words: [SAID-17]
---

The rule that the top level coordinates belongs in the framework, not in CLAUDE.md, since an adopted framework should not depend on the user making no changes to CLAUDE.md. The owner's thinking, open to better ideas, is that what hooks into CLAUDE.md should be like a short pointer out, like a bootloader, so the framework runs without too much changing in CLAUDE.md. The coordinator agent, and any scout or explorer agents the framework uses, should be defined or listed in the framework, copied in from a global config if that is where they are now, unless only Claude's default or built-in agents are used, in which case this is not needed.

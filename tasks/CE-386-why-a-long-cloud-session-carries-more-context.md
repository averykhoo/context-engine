---
type: Task
id: CE-386
title: Why a long cloud session carries more context per reply, and what to change
brief: 'Compare like with like: main conversation and subagents apart, same repo, same week'
pri: NOW
state: closed
deps: []
goals: [G-1]
source: session 2026-12-25b
created: 2026-12-25
moved: 2026-12-25b
updated: 2026-12-25b
status: deprecated
closed: 2026-12-25b
---

One repo's cloud session carried about 50% more context per reply this week than the same repo on a PC. The owner said yes to finding out why (SAID-46).

Done when: the cause is measured (session length and compaction, starting context, model or share of main-conversation replies), and any change to the framework's rules it points to is filed or made.

## Traps

- Numbers stay in the owner's private sheet (tab 'Context study'), never here.
- More context per reply is not waste by itself: compare the work done as well.

## Read first

- CE-380; docs/evidence/agent-startup-context-2026-11-26.md

## Log

- 2026-12-25b (claude-code/opus-5.6): First result: the main conversations are the same size in both cloud sessions, so length is not the cause. The other session's subagents start about four times larger, which is the inline tool block CE-258 measured and the plugin's agent types leave out. Likely cause, not confirmed: that cloud session runs without the plugin (its repo is on framework 0.6 and its CLAUDE.md does not name it); asked the session. If confirmed, the fix is the kit README's Cloud sessions set-up for each repo that runs in the cloud.
- 2026-12-25b (claude-code/opus-5.6): Confirmed by that session: it has no context-engine agent types, so the plugin is not loaded there; its subagents start as the default workflow type or general-purpose, with every tool. What fills their start was not itemised there; CE-258's measurement of the same size is the evidence. This repo's cloud environment is not a fix for another repo as it stands: its setup script installs the engine only from a clone of this repo.
- 2026-12-25b (claude-code/opus-5.6): closed: the cause was subagents started without the plugin's agent types; with the plugin loaded they start small again
  residual risk: none

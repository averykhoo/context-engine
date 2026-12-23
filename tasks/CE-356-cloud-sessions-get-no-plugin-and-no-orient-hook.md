---
type: Task
id: CE-356
title: Cloud sessions get no plugin and no orient hook; the kit README says every clone does
brief: 'Settle before 0.7 is frozen: a setup that works on a fresh cloud clone'
pri: LATER
state: open
deps: []
goals: [G-6]
source: session 2026-12-22d
created: 2026-12-23
moved: 2026-12-22d
updated: 2026-12-22d
---

The owner relayed notes from two agents working without the plugin, at least one in a cloud session, 2026-12-23. They had no session-start hook (one missed `orient` after a compaction and ran it late), no procedure skills, no engine tools and no engine agent types. They worked by hand through the command line, and lint was clean.

Likely cause, from Claude Code's docs read the same day (settings.md § Settings in cloud sessions, cloud-environments.md § What carries over): a cloud session starts from a fresh clone. It never reads `.claude/settings.local.json`, where `init` writes the hook, nor user settings, and an Anthropic-hosted one does not add marketplaces a repo declares in `extraKnownMarketplaces`. So the kit README's "committed so every clone gets it" is untrue there. A committed `.claude/settings.json` hook does run when the session has exactly one repository, and not in a project's threads. A setup script can install tools before the session starts.

To design (nothing tried yet): a committed SessionStart hook that runs `orient`; a setup-script recipe that builds the pinned engine env and, if that works, adds the plugin; the skills and agent types copied into `.claude/` as the fallback; and a line in the contract telling a session without the hook to run `orient` itself after every compaction.

Done when a fresh cloud session in an adopting repo orients by itself, or the README says plainly which parts it lacks and the by-hand steps, tried once in a real cloud session.

## Traps

- Two orient hooks must not both print where the plugin is loaded too.

## Read first

- `src/context_engine/kit/README.md` § Claude Code plugin

## Log

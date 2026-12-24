---
type: Task
id: CE-356
title: Cloud sessions get no plugin and no orient hook; the kit README says every clone does
brief: 'Settle before 0.7 is frozen: a setup that works on a fresh cloud clone'
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-22d
created: 2026-12-23
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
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

- 2026-12-22d (claude-code/opus-5.6): Same gap on a local machine, reported by an adopting repo's session, 2026-12-23. Its committed `.claude/settings.json` has had `extraKnownMarketplaces` and `enabledPlugins` for context-engine since 2026-12-20. The marketplace was cloned there, but the plugin was never installed (`claude plugin list` does not show it), so its agent types, skills and hooks were absent. Why the settings alone did not install it is not established; that session runs non-interactively over Remote Control, which may matter (its guess). Nothing said so: `orient` reports "MCP server not seen", not "plugin enabled in settings but not loaded". Suggested: `orient` or lint warns when the settings enable the plugin and it is not installed or loaded, and names the fix.
- 2026-12-22d (claude-code/opus-5.6): tools/cloud_setup.sh added: in a cloud clone it builds a venv with uv (or python3 -m venv), installs the engine from the clone and writes the pointer scripts/ce-engine reads. Tried 2026-12-24 in a fresh Linux container (python 3.12 with uv), not in a real cloud session: lint clean, the plugin launcher's orient ran, 76 tests passed. Docs read the same day: a cloud session gets a plugin by adding it at claude.ai/customize/plugins and starting a new session (plugins/install.md, Cloud session tab); a repo's extraKnownMarketplaces is not added there; the GitHub proxy lets any branch be pushed but refuses tags and branch deletions, so ci/<sha> branches cannot be deleted from there.
- 2026-12-24a (claude-code/opus-5.6): Claude Code's docs (web-quickstart.md, read 2026-12-24): a cloud session clones the repo first, then runs the environment's setup script, before Claude starts. So the environment's script can find the clone and run tools/cloud_setup.sh, and orient and the MCP server can start in the first session. Open: whether the cached snapshot of a later session keeps the clone's .context-engine/ pointer. Not tried in a real cloud session.
- 2026-12-24b (claude-code/opus-5.6): Tried in a real cloud session, 2026-12-24 (session 2026-12-24b), on this repo: its environment's setup script runs tools/cloud_setup.sh, and the plugin is synced from claude.ai. The orient hook fired at startup, the MCP server process was running, and the skills and agent types were listed; no engine MCP tool was called. The kit README has a new part, Cloud sessions, with the recipe for an adopting repo and the by-hand steps. That recipe's script was run by hand in this container on a scratch repo: the engine installed in 9 seconds and the plugin launcher ran orient. Not tried: that recipe as an environment's setup script in an adopting repo, and whether a session from a cached snapshot keeps .context-engine/. The contract already says to run orient when its output is not in context.
- 2026-12-24b (claude-code/opus-5.6): closed: A cloud session on this repo orients by itself; the kit README gives the setup, the by-hand steps and what is untried

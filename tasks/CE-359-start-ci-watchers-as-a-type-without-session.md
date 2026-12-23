---
type: Task
id: CE-359
title: Start CI watchers as a type without session tools, never general-purpose
brief: 3 of 32 haiku watchers called the archive tool at the end; a prompt rule did not stop it
pri: LATER
state: open
deps: []
goals: [G-6]
source: session 2026-12-22d
created: 2026-12-23
moved: 2026-12-22d
updated: 2026-12-22d
---

Reported 2026-12-23 by a session in an adopting repo (engine 0.6.0.dev0), at the owner's request, from its subagent transcripts. The owner asked here too: "any idea why the babysitter would try to archive a session?"

3 of 32 haiku CI watchers there called the session-archive tool (`mcp__claude-code-remote__archive_session`) once their watching was done, just before handing back. Inputs were empty twice and a made-up id once. Nothing was archived: the tool rejected two and the permission classifier one. All three were `general-purpose` agents. One brief had said in words not to call session tools; one report did not mention the call. The watching itself was right. 0 of about 88 other subagents did it, only one of them a watcher, so that says nothing about another model.

Likely cause, inferred: a mistaken "I am finished" step. The tool's description offers it for work that is finished, and a general-purpose agent in a Remote Control session is given all of that server's tools.

What exists: the plugin's `watcher` type (haiku; Bash, Write, ToolSearch, Monitor, TaskStop) has none of them. The gap is a watcher started as another type, and a repo or session without the plugin (CE-356).

Done when:
- the watcher runbook text and the CI watcher brief say to start the watcher as `context-engine:watcher`, or without the plugin as a type copied into `.claude/agents/`, never as `general-purpose`;
- the watcher's text says finishing means handing back the report and nothing else, and that a blocked or mistaken call is reported;
- it has been tried once: a watcher of that type, told to call the archive tool with a dummy id, cannot, ToolSearch included, and still hands back its report.

To judge, not promised: a hook that refuses session tools to subagents only, for a session without the types. A plain deny rule would bind the coordinator too.

## Traps

- Bash stays broad, so the tool list does not by itself make a watcher watch-only.

## Read first

- `plugin/agents/watcher.md`; `docs/runbooks/fan-out.md` § Watchers

## Log

---
type: Task
id: CE-359
title: Start CI watchers as a type without session tools, never general-purpose
brief: init writes the agent types; watchers start as the watcher type; orient names a plugin enabled but not installed
pri: NEXT
state: closed
deps: []
goals: [G-6]
source: session 2026-12-22d
created: 2026-12-23
moved: 2026-12-22d
updated: 2026-12-22d
status: deprecated
closed: 2026-12-22d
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

- 2026-12-22d (claude-code/opus-5.6): Reported by the adopting repo's session, 2026-12-23 (its own test, not repeated here; Claude Code 2.1.353, Windows). A `watcher` subagent, from `plugin/agents/watcher.md` copied unchanged to `.claude/agents/`, could not reach the session-archive tool in a Remote Control session whose parent had it: ToolSearch by exact name and by keyword both found nothing, while Monitor loaded. An earlier run with a local MCP server gave the same result and its hand-back worked. So the tools list does keep MCP tools out, and the "tried once" item is met in substance. Not yet shown: that copy watching a real CI run. Bash is still unrestricted. A copied agent file was not found right after copying and was picked up some minutes later without a restart: the by-hand text should say "it may take a few minutes, or a restart".
- 2026-12-22d (claude-code/opus-5.6): Scope widened by DEC-474 (owner: the watcher type should be auto setup on init), read in DEC-475. Added to done-when: (a) init writes the six agent types into .claude/agents/, never over a file that exists, from copies in the installed package held byte-equal to plugin/agents/; (b) an upgrade path for those copies, and lint or the runbook says when they are stale; (c) orient names a plugin that settings enable but this machine has not installed, with the install command; (d) the kit README's settings.json route says an install is still needed. Cause as reported by the adopting repo, to be checked against the changelog: Claude Code 2.1.349 stopped loading a project-enabled plugin nobody installed; that repo has no sign of an install and runs 2.1.353 (INV-266 had listed this route as untried).
- 2026-12-22d (claude-code/opus-5.6): Built on branch ce-359 at eadc8512: verifier PASS in round 2, CI green (run 51375389742), watched by a context-engine:watcher agent, which waited on its background script, handed back its report and reported no other action. Waits for the owner's OK to move to main; then AC-277 to AC-279 go to tested. Left: init still ends in a traceback when .claude itself is a file (unlikely); the 2.1.349 change was read in the changelog, not reproduced; INV-266 needs updating.
- 2026-12-22d (claude-code/opus-5.6): closed: init writes the six agent types, watchers start as the watcher type, orient names a plugin enabled but not installed; verifier PASS, CI green on acfe7206 (run 51495868739)
  residual risk: INV-290

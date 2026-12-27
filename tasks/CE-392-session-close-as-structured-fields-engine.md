---
type: Task
id: CE-392
title: 'Session close as structured fields: engine-filled, with token counts and fan-out stats, and a shorter entry'
brief: Counts only, never prompts or names; on by default; not measured is never 0
pri: NOW
state: closed
deps: []
goals: [G-1, G-3]
source: session 2026-12-27b
created: 2026-12-27
moved: 2026-12-27d
updated: 2026-12-27d
status: deprecated
closed: 2026-12-27d
---

The owner's words: SAID-51, answering a proposal in chat on 2026-12-27 ("yes that generally looks right"). What the engine can know, it fills in; the agent writes only the summary and what is owed.

**Agreed in chat**
- The close's op line in `ops.jsonl` holds the data as structured fields; the readable entry in the session log is generated from it.
- Structured, engine-filled: tasks touched, gate result, CI result, start and end commit, tokens. Dropped from the entry: what was read, and the banner line.
- Tokens per full model id (`claude-opus-5-6`, never `opus`), with input, cache write, cache read and output kept apart.
- On by default in every repo, public ones included, with one setting in `context.toml` to turn it off. Init and upgrade say so, and say the counts are public where the repo is.
- The structured data carries `v: 2`, its own number, apart from the framework's (SAID-53, SAID-54): the entries written until now are version 1. Adding a field keeps it; changing what a field means, how it is counted, or removing it raises it. A line with no `v` is version 1. A reader that meets a higher `v` than it knows reads the fields it knows and says so, never fails.
- Beside it: the engine version and the Claude Code version, since either can move the numbers with no change in the format.

**Also measured, each for the question it answers** (the owner asked for peak main context and left the rest to us, SAID-52)
- Is the main thread staying light? Its context at the first call, its peak, and compactions. The first-call number is G-1's own measure and shows when the rules or a hook grow.
- Where did the tokens go? Main session and subagents apart, for tokens and for model calls; the costliest single subagent.
- Is fan-out worth it? Subagents by type, model and depth; the most running at once; how many did not finish.
- Is anything fighting the agent? Tool errors, and engine refusals counted apart.
- How long, and how much of the owner? Minutes open, minutes active, and owner messages.
- Left out: tool calls by name (long, and no decision hangs on it), dollar cost (prices change: work it out when reading), lines changed (git has it).
- Counts only: never a prompt, a title, a file name or an agent's description.

**Where it comes from** (checked on Claude Code 2.1.358, 2026-12-27): the session's transcript, and `<session id>/subagents/**/agent-*.jsonl` with a `.meta.json` beside each (agentType, model, spawnDepth, finished). One reply's usage is repeated over several lines, so each message id counts once. Compactions are `compact_boundary` lines with preTokens and postTokens. `tools/token_days.py` has most of the counting.

Done when: a close writes the fields with no agent input; totals for one real session match a separate count; a machine or tool without transcripts gets "not measured", never 0; the entry is shorter than before; the setting turns it off; each guard was seen red.

## Traps

- The transcript format is Claude Code's own and undocumented: a missing or changed field means "not measured", and never makes a close fail.
- One Claude session can hold several engine sessions, and two can share a folder: count by Claude session id and by time from open to close.
- The close itself and the chat after it fall outside the count: say so, or give them to the next session.
- Fields other code reads from the entry today (orient's digest, the owed CI verdict, the gate tier) must keep working, and old entries must still parse.
- MCP: the plugin's server may not know the Claude session id; find out before designing on it.

## Read first

- SAID-51, SAID-39, SAID-45; CE-363 and CE-380; tools/token_days.py
- docs/runbooks/manual-mode/session-close.md; FRAMEWORK §6.3 and §7.1

## Log

- 2026-12-27d (claude-code/opus-5.6): Plan: docs/evidence/session-close-fields-plan-2026-12-27.md, by an opus planner; four open calls at its end.
- 2026-12-27d (claude-code/opus-5.6): escalated: planner->fable, four open calls ruled: chat between sessions is left out and said so; a pause carries the same object; the engine commit comes only from commit_id, never the url; CI is asked once at close with a short timeout. Also: the two cache-write prices apart, strict model allowlist, transcripts and partial.
- 2026-12-27d (claude-code/opus-5.6): fan_out.by rows are objects (type, model, depth, n): coordinator's call, PROVISIONAL, taken before the first real close so a later column needs no v: 3. Round 3 FAILED on a stale stitched manual-mode.md; the coordinator re-stitched it, made that test a reader, and closed the _unread corner.
- 2026-12-27d (claude-code/opus-5.6): closed: built in four slices, verified in three rounds against separate counts; the first real close is session 2026-12-27d's
  residual risk: none

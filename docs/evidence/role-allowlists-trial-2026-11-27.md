# Subagent role types with a tools allowlist: design and trial (CE-264, 2026-11-27)

FROZEN 2026-11-27: the trial as run in session 2026-11-27c; what shipped from it is DEC-362 and the CE-264 ship commit.

Owner, DEC-361: "let's try out the tool allowlist for subagents". The residual is INV-265 (CE-259). Session 2026-11-27c ran
in a Remote Control (bridge) session with the context-engine plugin installed at local scope (CE-261). Numbers are
dated 2026-11-27, Claude Code in the bridge, models as listed. The working files are in `.scratch/ce-264/`:
`design.md`, `census.py`, `costs.py`, `trial.py` and their outputs.

## Answer in brief

Five role types with a `tools` allowlist start at 22.8-27.2k first-call tokens. `context-engine:worker` starts at
42.9-44.1k. Every probe did a real task with no missing tool. At depth 2, the children kept the types they were asked
for. A workflow `agent()` with a schema kept StructuredOutput.

## Census of real use (94 agents doing real work, 2026-11-13..27; 536 agents all-time)

- **MCP:** none of the 94 agents called an MCP tool. All 1,086 engine calls went through the CLI in Bash. All-time, 3
  of 536 called an MCP tool: one `hk_run`, now done by the `housekeeper` type, and two bridge tools.
- **ToolSearch** was used only to load Monitor and TaskStop: 47 queries. **Skill:** 0 calls of 536 all-time. Agent
  (delegation): 1 real agent all-time. WebFetch and WebSearch: 2 agents all-time, both fable advisers.
- **A workflow agent gets no Agent tool, whatever its type allows.** CE-261's L2 workflow agent typed
  `context-engine:worker` (wf_0bd1e6f8-a8b, 2026-11-27) had a prompt snapshot of Bash, Edit, Glob, Grep, ListAgents,
  PowerShell, Read, ReportFindings, Skill, ToolSearch and Write, with no Agent. An Agent-tool spawn of the same type
  did have Agent: it started its own child, depth 2. So only an Agent-tool spawn can delegate, and the `lead` is
  started that way.
- **PowerShell:** 12 agents in two weeks. All but one were Windows process queries, which also work through
  `powershell.exe` from Bash. **Monitor:** 47 of 94, mostly to wait on a gate run in the background.

## Cost per piece (estimates)

The figures come from `prompt_snapshot` character counts at 3.44 characters a token, calibrated on R13 and R15 of
`agent-startup-context-2026-11-26.md`:

| piece | tokens |
|---|---|
| skill listing | ~6-7k (goes with Skill) |
| PowerShell | ~5.4k |
| Monitor | ~2.3k |
| deferred-name list | ~2.2k |
| Agent, plus the agent-type listing | ~1.8k + ~1.3k |
| Bash, Grep, Read | 1.4k, 1.1k, 0.8k |
| any type's floor (instruction files, system prompt) | ~17.5k |

## The types tried

| type | tools | model |
|---|---|---|
| reader | Bash, Read, Grep, Glob, Write, Edit, TaskStop | sonnet |
| builder | Bash, Read, Grep, Write, Edit, Monitor, TaskStop | inherits |
| verifier | as builder; commits nothing | inherits |
| watcher | Bash, Write, Monitor, TaskStop | haiku |
| lead | as builder, plus Agent | inherits |

## Trial (first call is the first assistant message's input + cache_read + cache_creation; type from meta.json)

| probe | real task | type (meta) | depth | model | first call | estimate |
|---|---|---|---|---|---|---|
| P1 | check every `file::symbol` cited in this week's evidence docs (3, none missing) | reader | 1 | sonnet | 22,756 | 22-24k |
| P2 | the same for the runbooks, as a workflow `agent()` with a schema (0 real citations, right) | reader | 1 | sonnet | 22,817 | 22-24k |
| P3 | own a check: one child runs the gate's readers in the background and waits with Monitor, another verifies the claim | lead | 1 | opus | 27,185 | 28-29k |
| P3 child | the gate run, waited on with Monitor, stopped with TaskStop | builder | 2 | opus | 26,093 | 25-26k |
| P3 child | verify the builder's claim; a process count through `powershell.exe` from Bash | verifier | 2 | opus | 26,498 | 25-26k |
| P4 | watch CI for f0469ad | watcher | 1 | haiku | 23,201 | ~22k |
| control | the same CI watch | context-engine:worker | 1 | haiku | 42,865 | - |

Each agent's prompt snapshot held exactly its listed tools, plus SubagentHandback for an Agent-tool spawn or
StructuredOutput for a workflow call with a schema. The harness adds these two itself, and a `tools:` list keeps them.
Monitor and TaskStop went inline; no type had ToolSearch. No type had an MCP tool, though the MCP server instructions
stayed in context, about 1k.

## Findings and traps

- **A new project agent file loads at the next turn boundary, not at once.** A call made in the same turn as the copy,
  or minutes later in that turn, got "Agent type 'reader' not found", through the Agent tool and through a workflow's
  `agentType` alike. The types were listed once the next notification turn began. No restart is needed.
- **The `lead`'s typed children kept their types.** The plugin's hook rewrites only `general-purpose`, `claude` or a
  blank type.
- **`powershell.exe` from Bash quoting:** inside Bash single quotes, `''` closes and reopens the quote; it does not
  escape one. A `-Filter "Name=''python.exe''"` reached PowerShell as `Name=python.exe`, and `Get-CimInstance` failed
  with "Invalid query" while the pipeline still printed `0`. This form works:
  `powershell.exe -NoProfile -Command "(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Measure-Object).Count"`
  (exit 0, 8).
- P3's gate run was INCONSISTENT because the coordinator wrote a task comment during it, which changed a file in its
  scope. Two tests failed because git children failed to start (0xC0000142) while five agents and four MCP servers ran.
  On a quiet tree the same readers run passed: 700 passed, 29.2 s, 09:15.
- **Unexplained:** the P3 builder reported a "Monitor event" claiming exit 0 and "1046 passed, 3 skipped". The files on
  disk contradicted it, and no gate log here has that count. The builder believed the disk, which is the rule. The
  builder also said its handback was "forced" before the run's exit file existed; it stopped its own monitor and
  wrapper, and the gate processes finished by themselves.

Verdict: PASS for the five types as tried. The next step is to ship them in the plugin as `context-engine:<name>`, held
by tests as `worker` is (CE-261's AC-213).

## P5: tools on demand (DEC-364, 2026-11-27, session 2026-11-27c, haiku, first calls)

First-call tokens (input + cache_read + cache_creation of the first assistant message), one haiku agent each:

| probe | tools | first call | note |
|---|---|---|---|
| `watcher` | Bash, Write, Monitor, TaskStop | 23,201 | Monitor and TaskStop inline |
| p5a | the watcher's plus ToolSearch | 20,120 | Monitor and TaskStop deferred: only their names are sent; the snapshot held Bash, Write, ToolSearch and SubagentHandback |
| p5b | p5a plus WebFetch, WebSearch, `mcp__plugin_context-engine_engine__*` | 21,654 | 72 deferred names, 68 of them the engine's |

Adding ToolSearch saves 3,081 tokens a start, because two inline tool definitions become two names. `tools:` accepts
the server wildcard. In p5b WebFetch loaded through ToolSearch, and the engine's `routes` tool loaded and ran. The
70 names added in p5b (WebFetch, WebSearch and 68 of the engine's) cost 1,534 tokens a start (p5b less p5a; 72 names are deferred in all, Monitor and TaskStop already in p5a), and the census showed an
engine MCP tool in 1 of 536 agents, so DEC-364 lists none and keeps `context-engine:worker` for an MCP-only job.

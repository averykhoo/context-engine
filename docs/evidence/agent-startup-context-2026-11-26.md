# What fills an agent's ~83k starting context, by configuration (CE-258, 2026-11-26)

FROZEN 2026-11-26 (session 2026-11-26b). On the owner's "test it however you can ... spin up a Claude cli in a subprocess? And how would we cut the cost of the mcp? I thought mcps were cheap" (CE-258), one opus agent ran Claude Code CLI 2.1.304 in a subprocess (`claude -p`, model `opus` = claude-opus-5-5) under one configuration change at a time, used `/context` (a local command, no API call) for per-category estimates, and read this repo's real subagent transcripts for the size of the tool block they carry. Agent findings, not owner words. The raw runs were in `.scratch/ce-258/runs.md`, and that file is not kept.

## Answer in brief

- The ~83k is mostly **not** the system prompt, the built-in tools or the owner's MCP servers. About **43-54k of it (54.7k measured with a proxy) is the tool block that the Remote Control / desktop bridge adds to every agent**: 34 `mcp__claude-code-remote__*` tools (~41k) and the `Artifact` tool (~13.4k). Both are sent inline, not deferred. Every session observed here (the one measured and its subagents) runs through that bridge (`CLAUDE_CODE_ENVIRONMENT_KIND=bridge`).
- **Deferred MCP tools are cheap.** The owner's MCP servers cost a few thousand tokens in all: the context-engine server's 68 tools ~1.4k, and the seven claude.ai connectors' 77 tools ~3.6k. If those same tools were sent inline they would cost ~87k (R9 minus R12). Deferral holds only while the agent has `ToolSearch`: a tool list without it inlines every MCP schema (R9, +67k).
- **Where the growth came from** (from transcripts): 57-62k from 2026-10-26 to 2026-11-09. On 2026-11-10 it rose to ~68-72k, when the claude-code-remote tool text grew from 80k to 128.6k characters. Between 2026-11-20 (68k) and 2026-11-25 it rose to ~82k, when `Artifact` (59.6k characters) appeared. The repo's own files did not drive it.

## Subprocess runs (one change each from the baseline)

Baseline R3: repo root, default settings, `claude -p "Reply with the single word ok." --model opus --output-format stream-json --verbose --no-session-persistence --permission-prompts none`, run with every `CLAUDE*` env var unset. The token count is input + cache_creation + cache_read of the first (and only) API call. Each run's reply was `ok`.

| run | configuration | first-call tokens | delta vs R3 |
|---|---|---|---|
| R3 | baseline in the repo (173 tools: 28 built-in, 145 MCP, all MCP deferred) | 46,688 | 0 |
| R4 | hooks off (`--settings '{"disableAllHooks":true}'`) | 46,688 | 0 (the hook failed in R3, see caveats) |
| R5 | empty temp dir: no repo CLAUDE.md or contract.md, no context-engine MCP | 37,792 | -8,896 |
| R6 | no MCP at all (`--strict-mcp-config --mcp-config '{"mcpServers":{}}'`, which also drops the connectors) | 41,700 | -4,988 |
| R7 | claude.ai connectors off (`ENABLE_CLAUDEAI_MCP_SERVERS=false`) | 43,098 | -3,590 |
| R8 | skills and slash commands off (`--disable-slash-commands`) | 45,147 | -1,541 |
| R9 | `--tools Read,Grep,Glob,Bash` (on Windows that leaves 3 built-ins and **no ToolSearch**) | 113,635 | **+66,947** (all 145 MCP schemas go inline) |
| R12 | `--tools Read,Grep,Glob,ToolSearch` | 26,728 | -19,960 |
| R14 | custom agent (`--agents '{"lean":{...}}' --agent lean`, no `tools` field) | 44,153 | -2,535 |
| R11 | `--safe-mode` (no CLAUDE.md, skills, plugins, hooks or MCP) | 20,576 | -26,112 |
| R10 | `--bare` | not runnable | it reads only ANTHROPIC_API_KEY; with OAuth it answers "Not logged in" |
| R13 | everything off, empty dir: no MCP, no skills, `--tools Read,Grep,Glob`, hooks off | 13,501 | -33,187 |
| R15 | R13 plus the 35 bridge tool schemas, served inline by a no-op MCP server | 68,186 | +54,685 vs R13 |
| R16 | R15 with ToolSearch added, so those tools are deferred | 14,583 | +1,082 vs R13 |

R15 and R16 replay this session's bridge tools: the 34 claude-code-remote schemas and the `Artifact` schema were copied from this agent's own `prompt_snapshot` transcript record and served by a 20-line stdio MCP server that does nothing. Measured that way, the block costs **54.7k inline and 1.1k deferred**. `/context` splits it as remote 41.1k and Artifact 13.4k. It is a proxy: the native bridge may tokenize its own tools a little differently. The 2026-11-10 step (+48k characters of remote text for about +9k tokens) suggests the native cost of the remote tools may be lower, roughly 30-41k.

## `/context` breakdown (baseline R3 configuration, an estimate, no API call)

| category | tokens |
|---|---|
| System prompt | 2.5k |
| System tools (loaded) | 7.2k |
| MCP tools (loaded: the 3 Claude Docs tools that are not deferred) | 0.7k |
| MCP server instructions | 1.2k |
| MCP tools (deferred; only their names are sent) | 90.1k |
| System tools (deferred) | 10.7k |
| Custom agents (housekeeper) | 0.1k |
| Memory files: global CLAUDE.md 7.9k, repo CLAUDE.md 3.9k, contract.md 3.5k | 15.3k |
| Skills | 7k (R8 measures only 1.5k for skills plus the Skill tool, so this row overestimates) |
| Estimated total | 34k (the measured first call was 46.7k) |

`/context` came close to the API wherever both were measured: R13 was 12.8k estimated against 13.5k real, and the bridge block 54.5k against 54.7k. Skills are the exception. The rest of the gap to 46.7k is the deferred-tool name list, the agent listing, the environment block and other items `/context` does not show.

## What the real ~82k subagent carries (this repo, bridge session, 2026-11-26)

Source: this agent's own transcript. Its first call was 81,688 tokens (opus); its sonnet and fable siblings were 81,557 and 82,060, and today's workflow subagents 82,982-84,207. Its `prompt_snapshot` lists 46 inline tools.

| piece | size | cost per agent (tokens) |
|---|---|---|
| claude-code-remote MCP, 34 tools, inline | 128,829 chars | ~30-41k (R15 proxy) |
| `Artifact` tool, inline | 59,462 chars | ~13.4k (R15 proxy; the 11-25 step was +14k) |
| built-in tool schemas (Agent, Bash, PowerShell, Read, Edit, Write, Glob, Grep, Skill, ToolSearch, SubagentHandback) | 47,096 chars | ~7-12k |
| instruction files (global CLAUDE.md, repo CLAUDE.md, contract.md) | 40,059 chars | ~15.3k (/context); R5 confirms ~7.5k for the two repo files |
| skill listing | 24,197 chars | ~1.5-6k |
| deferred-tool name list (~145 MCP plus built-in names) | 14,325 chars | ~2-3.5k |
| agent-type listing, MCP server instructions, system prompt, environment and session context | ~11k chars | ~2.5k |
| the task prompt itself | 3.5-5k chars | ~1k |

The estimates add up to a little more than the measured 81.7k, so each row is good to about 15%. The order of the rows is not in doubt: the bridge tool block is about 55-65% of the start.

The tools allowlist works in a real bridge session too. The repo's `housekeeper` agent (tools `hk_run` and `hk_comment`, plus `SubagentHandback`) started at **21,152** tokens on 2026-11-10 (haiku, so a different tokenizer), against ~70k for unrestricted agents that day.

**Custom agents still load the CLAUDE.md files.** With `--agent lean`, `/context` still shows all three memory files (15.3k); only the system prompt shrinks, from 2.5k to 0.2k (R14: -2.5k). With a `tools` allowlist (`ctx_agent_tools`), the MCP tools and the skill listing disappear entirely, and the memory files stay.

## The MCP answer

The owner's belief that MCP is cheap is right for the MCP the owner configured: a deferred tool costs its name, about 10-20 tokens. The context-engine server (68 tools) costs ~1.4k per agent and the seven connectors (77 tools) ~3.6k, so removing both saves ~5k (R6). The expensive "MCP" is the bridge's own `claude-code-remote` server, which the Remote Control / desktop harness injects. Its 34 tools are sent in full to every agent, and the bridge's `Artifact` tool comes with them. Together they are ~43-54k, about 55-65% of the start. The repo cannot defer them. It can keep them out of an agent by giving that agent a tools allowlist.

## Levers, ranked by estimated saving per agent start (opus, this bridge setup)

1. **Give workflow and subagent roles a `tools` allowlist** (custom agent types in `.claude/agents/`, as `housekeeper` already has). This drops the bridge block, unused built-ins, the deferred-name list and, if Skill is left out, the skill listing. Estimated saving **~50-60k per agent** (from ~82k to ~20-30k; the housekeeper's real start was 21k). Include `ToolSearch` whenever the agent needs any MCP tool, or every MCP schema goes inline (R9: +67k). Not tested here: whether a Workflow `agent()` call can name a custom agent type.
2. **Run sessions outside the bridge when the owner is at the PC.** A plain CLI session's agent starts without the claude-code-remote and Artifact tools: the subprocess main agent was 46.7k, against the bridge subagent's 82k. Saving **~35k per agent**. Only the harness can defer these tools inside the bridge; that could be raised with Anthropic as feedback.
3. **Trim the instruction files**: 15.3k in all (global 7.9k, repo CLAUDE.md 3.9k, contract 3.5k). Every agent loads them, custom agents included. Halving them saves **~5-8k per agent**.
4. Connectors off (`ENABLE_CLAUDEAI_MCP_SERVERS=false`, or disconnect the unused ones): **-3.6k** (R7). The context-engine MCP: ~1.4k, cheap, keep it.
5. Skills off, or fewer plugins (the `data` plugin's 10 skills): **-1.5k** measured (R8); up to ~6k on the bridge listing by character count.

Each saving applies again on every turn as a cache read. Implied list rates from these runs' `total_cost_usd`: the cache write was about $8/M (R15: 68,186 tokens, $0.546) and the cache read about $0.20/M (R4: 46,686 tokens, $0.0094). So 54k saved is ~$0.44 per cold agent start plus ~$0.011 per turn.

## Caveats

- Dated 2026-11-26, Claude Code CLI 2.1.304, model claude-opus-5-5. Token counts depend on the tokenizer: haiku and fable counts are not comparable one-to-one, and `/context` gives estimates.
- **The SessionStart hook failed in every subprocess run** (exit 1). The CLI ran it in PowerShell, which cannot parse `"<python>" -m context_engine ... orient` without the `&` call operator. So the orient text (5,889 chars, ~1.5k tokens) was never measured, and R3 equals R4. The hook succeeded in the parent session (its transcript has `hook_success`). Why it fails in a plain CLI launch was not investigated.
- The bridge tools cannot be reproduced in a subprocess. Their cost comes from the R15 proxy and from transcript trends, not from a native measurement.
- In the subprocess the agent is a main agent: its system prompt (2.5k) is longer than a subagent's (~0.7k), and it has no SubagentHandback tool.
- R1, an accidental run where Git Bash converted `/context` into a path, executed one read-only tool under the user's auto permission mode. No run wrote anything.

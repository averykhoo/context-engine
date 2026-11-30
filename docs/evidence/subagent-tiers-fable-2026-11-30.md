# Fable on subagent model tiers (DEC-369, CE-268), 2026-11-30

FROZEN: Fable's review of CE-268's mapping as of 2026-11-30, session 2026-11-30d. Correction by the coordinator: the untyped workflow-subagent opus runs (adhoc, audio-workspace, context-engine) all fall on 2026-11-24..27, before the PreToolUse hook's untyped refusal (380cf23, 2026-11-27 00:34) and before those repos enabled the plugin (their .claude/settings.local.json, 2026-11-27 midday); the plugin is installed there now, so worker.md's missing model: is what still sends them to opus.


**Verdict: adopt with changes.** The mapping is right where it is cheap to be wrong and the owner has already hedged the two roles that are not. The mechanism is sounder than the task assumes (no refusal needed), and the money is mostly not model choice.

Fresh measurement, this PC, 7 days to 2026-11-30, 454 subagent transcripts (`~/.claude/projects/**/agent-*.jsonl`; script in this session's scratchpad, exit 0):

| model | API calls | cache write | cache read | output | median ctx |
|---|---|---|---|---|---|
| opus | 14,060 | 107M | 1,901M | 1.5M | 121k |
| sonnet | 1,041 | 6M | 85M | 0.09M | 80k |
| fable | 156 | 1.7M | 10.6M | 0.07M | 79k |
| haiku | 255 | 2.3M | 8.5M | 0.01M | 35k |

Opus cost share at list ratios: cache read 57%, cache write 40%, output 2%. ~31 calls per agent.

## 1. Mapping per role

- **Builder, fixer, lead/task owner, scout/auditor, sweep auditor, install trial, workflow steps with no model: sonnet.** Right. The lead is a dispatcher; its judgement is bounded by the planner's design. Keep DEC-326's condition: a build with no pinned design, or one touching the spec/contract/kit, stays opus.
- **Verifier: opus (owner).** Agree for now; a sonnet verifier is the one false economy with a silent failure mode (a PASS nobody re-checks). Revisit with a measured disagreement rate, not a feeling.
- **Adversarial reviewer: opus, not sonnet.** The task lists it under sonnet; it is a verifier with a lens, and finds what a lens is built to find only if it can reason past the surface. Cheap variant: sonnet per lens, one opus skeptic pass over the findings (fan-out.md round 6 already has that shape).
- **Planner: opus; ranking agent, arbiter: fable.** Fine. The arbiter and ranking agent are the roles DEC-18's amendment names as the owner's standing fable ask.
- **Watcher, housekeeper: haiku.** Right; already so.
- **Fixer after a second FAIL: opus.** Keep.

## 2. "Planner escalates to fable when unsure": make it a field, not a mood

- The planner's plan gets a required section `## Open calls`: each design call it could not settle, with the two options and what each costs. Empty section = sure.
- Trigger: the coordinator (or the lead), not the planner, starts one fable `context-engine:reader` only when that section is non-empty, with the plan and those calls as the whole brief, capped output. The planner never starts fable itself (no Agent tool).
- Fable returns one ruling per open call, recorded PROVISIONAL with `ruled_by`, appended to the plan; the plan then goes through `plan check` as usual.
- Bound: at most one fable call per task, never on a task under the size floor, never on a plan whose open calls are all owner calls (those become ASKs). Log it as `escalated: planner->fable, N calls` on the task, the way `escalated:` already logs the opus fixer.
- Checkable: lint/test can assert that a plan with a non-empty `## Open calls` and no ruling block has no builder commit after it.

## 3. Mechanism

- `model:` frontmatter works for the Agent tool: 14 `context-engine:reader` calls with no model ran sonnet (`reader.md` says `model: sonnet`).
- A Workflow `agent()` with an `agentType` **does** take the definition's model: `('workflow','reader',None) -> sonnet` and `('workflow','housekeeper',None) -> haiku`, while `context-engine:worker` (no `model:`) ran opus. Small sample (n=3), so sabotage it (below), but the hook need not refuse `agent()` without `model`; it needs no model logic at all. Put `model: sonnet` on `worker.md`, `builder.md`, `lead.md`; `verifier.md` opus explicitly, not inherited.
- The 126 `workflow-subagent` opus runs are untyped `agent()` calls: `untyped_agent_calls` already denies these for this repo. The spend is in repos that do not run the hook (adhoc $819, audio-workspace $537). **Tiering here saves nothing there until the plugin is installed there.**
- Silent false green: `agent_rewrite` returning `subagent_type: context-engine:worker` says nothing about the model; a definition with a typo'd `model: sonet` or a definition shadowed by a repo-local `.claude/agents/worker.md` without `model:` runs opus. Guard: a test that every `plugin/agents/*.md` frontmatter has `model:` in `{haiku, sonnet, opus}` (`tests/test_plugin.py::_frontmatter` exists), and a runtime check: the agent reports its model in its first line (`$CLAUDE_MODEL`, or asks "which model are you"), and the transcript `message.model` is what the meta.json `model` says. Sabotage: set `model: haiku` on `reader.md`, start one reader through the Agent tool and one through a Workflow `agent({agentType:'context-engine:reader'})`, read both transcripts' `message.model`; then remove `model:` and watch both go opus; then restore.

## 4. Where the money is

Output is 2%. The bill is 14,060 opus calls each re-reading a ~121k context: reads 57%, writes 40%. Tiering opus->sonnet cuts the per-token price (about 40% at list) but leaves the multiplier alone. Bigger levers, in order:
1. **Calls per agent (31).** Each tool turn re-reads everything. Briefs that name files and symbols instead of "read the code", and `Monitor` instead of poll loops, cut turns.
2. **Context at start.** Every subagent inherits ~30k of CLAUDE.md+contract+MCP schemas before its brief; the plugin's worker already drops the bridge tools. Measure start-ctx per type (`wfcost.py` prints it) and cut what a reader never uses.
3. **Cache writes at 40%** is high for 5-min caching; agents that wait out a gate or CI (>5 min) rewrite the whole context. A 1h cache doubles write price but would turn most of those rewrites into reads; worth one measured trial on the builder/verifier types, not a blanket switch.
Tiering is still worth doing because it is mechanical and free; do not expect it alone to halve the bill.

## 5. What the proposal hides from the owner

- The global `CLAUDE.md` tier line ("opus by default") contradicts DEC-369; the task says "propose only". The owner must edit it or the other repos keep inheriting opus.
- The spend that motivated this is in repos without the plugin; the real decision is "install the plugin in adhoc and audio-workspace".
- "Verifier opus for now" has no exit criterion; name one (e.g. 20 sonnet shadow verifications, disagreement rate).
- Fable for the ranking agent on every re-rank is a recurring cost the owner has not priced; cap it (one call per re-rank, briefed with the board summary, not the files).

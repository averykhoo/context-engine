---
type: Task
id: CE-268
title: 'Subagent tiers per DEC-369: sonnet default, fable decides, haiku babysits, opus escalates; set mechanically'
brief: the model is set by the hook and agent definitions, not by the coordinator remembering it
pri: LATER
state: open
deps: []
goals: [G-7]
source: session 2026-11-30c
created: 2026-11-30
moved: 2026-11-30c
updated: 2026-11-30d
---

## Why (measured 2026-11-30c, this PC, the 7 days to 2026-11-30, list prices)

Subagents were ~$1,590 of ~$1,700; the top-level sessions ~$115. Opus subagents alone $1,515, of which
~$1,060 came from workflow `agent()` steps and untyped agents that inherit the main loop's model (Opus)
because no `model` was set (agentType `workflow-subagent` $474, none recorded $589, general-purpose $247;
typed builder $113, verifier $45). By repo: adhoc $819, audio-workspace $537, context-engine $132.
Scripts: the session scratchpad `split.py`, `bytype.py`.

## Proposed mapping of DEC-369 onto the roster (PROVISIONAL until the owner confirms)

- **haiku (babysitting):** watchers, the housekeeping agent, any poll or wait loop; sonnet only when it
  must read a failure log.
- **sonnet (the default):** task owner / lead, builder, fixer, verifier, adversarial reviewer, scout,
  auditor, install trial, `.scratch/` sweep auditor, and every agent or workflow step that names no model.
- **fable (decision making):** the planner (its design calls), the ranking agent, the arbiter. DEC-369
  is the owner's standing ask for fable in these roles (narrows DEC-18 there).
- **opus:** escalation only: the fix after a second FAIL (the ladder's existing rule, now sonnet ->
  opus), and a verifier re-run when a sonnet verifier's PASS is disputed.

## Mechanical, not prose (charter principle 3)

- `plugin/agents/*.md`: `model:` per role (builder, verifier, lead, worker sonnet; reader sonnet and
  watcher haiku already).
- `src/context_engine/hook.py::agent_rewrite`: an Agent call with no `model` gets the type's tier
  (sonnet by default); check whether a workflow `agent()` with `agentType` takes the definition's
  `model`, and if not, refuse an `agent()` call that names no `model`, the way `untyped_agent_calls`
  refuses one with no `agentType`.
- Text: FRAMEWORK §6.6 ladder and roster, the kit contract if it names tiers, CLAUDE.md § Rules tiers
  line, the banner's lesson line, the global CLAUDE.md subagent-model line (owner's file: propose only).
- Sabotage each new guard (DEC-11).

## Log

- 2026-11-30d (claude-code/claude-opus-5-5): owner 2026-11-30d (DEC-369 amendment): verifier stays opus for now; planner stays opus and escalates to fable when unsure; fable to review the whole mapping
- 2026-11-30d (claude-code/claude-opus-5-5): Fable review (docs/evidence/subagent-tiers-fable-2026-11-30.md): adopt with changes. Adversarial reviewer opus (or sonnet per lens + one opus skeptic); planner emits ## Open calls, non-empty -> one capped fable reader started by the lead, rulings PROVISIONAL with ruled_by, logged escalated: planner->fable; mechanism is model: frontmatter (workflow agent() with agentType takes it), no hook model logic: model: sonnet on worker/builder/lead, explicit opus on verifier, plus a test that every plugin agent names a model; sabotage via transcript message.model. Cost is mostly context re-reads (cache read 57%, write 40%), so tiering alone will not halve the bill.

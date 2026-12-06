---
type: Task
id: CE-279
title: A gate longer than an agent can wait still runs to completion (US-29)
brief: Workflow agents are forced to return while waiting on a background gate; find a way that works in every repo
pri: NEXT
state: closed
deps: []
goals: [G-7]
source: session 2026-12-06a
created: 2026-12-06
moved: 2026-12-06d
updated: 2026-12-06d
status: deprecated
closed: 2026-12-06d
---

A gate longer than an agent can wait still runs to completion (US-29)

US-29, the owner's words of 2026-12-06a. Seen in session 2026-12-05c: workflow subagents that started `context-engine gate run` in the background and waited on it (Monitor) were made to return at once, so every 15-17 minute gate they started was abandoned unfinished, four times across CE-273 and CE-135. The coordinator then ran the gate itself with `run_in_background`, which re-invokes the top-level session on exit, and that worked. Every adopting repo has a gate (zanzibar's tiles take about an hour), so this is the framework's problem, not this repo's.

Directions to weigh (none chosen): the gate runs detached and records its result in the run ledger, and the agent's job ends at "started, run id X", with the verifier or coordinator reading `gate status` later; the coordinator owns every full gate run and agents run only targeted tests and `gate status`; parts small enough to finish within an agent's turn; a fan-out runbook rule saying which of these applies.

## Traps

- An abandoned run must never read as green: the run ledger records only finished runs; check that a killed run leaves no row.
- One gate run per working tree (CE-135's RunLock): a detached run holds the lock until it exits.

## Read first

- docs/runbooks/fan-out.md, docs/runbooks/gate.md
- .scratch/ce-273-135/build.md (the forced-return reports)

## Log

- 2026-12-06b (claude-code/claude-opus-5-5): rerank: G-6: US-29, owner 2026-12-06a; every adopting repo has a gate and abandoned gate runs hit every build round
- 2026-12-06b (claude-code/claude-opus-5-5): folded in CE-205 (DEC-393): builders waiting on the gate lose their prompt cache, about 20% of a session's cost (docs/evidence/us23-planner-and-cost-2026-11-08.md); a design that ends the agent's turn at 'started, run id X' must also say how no agent idles past the cache TTL
- 2026-12-06c (claude-code/claude-opus-5-5): 2026-12-06b: the coordinator's gate wrapper was a scratchpad script that hard-coded CE_SESSION, and a stale copy from 2026-12-05c ran. A built-in detached gate run (e.g. gate run --detach, with the result in the run ledger and gate status) removes the need for per-session wrapper scripts; until then, wrappers inherit CE_SESSION from the caller's environment and never hard-code it
- 2026-12-06c (claude-code/claude-opus-5-5): scope widened by the owner (US-29 amendment, 2026-12-06c): one obvious reusable way to run a repo's gate: (1) this repo's Linux check becomes a declared gate part so gate run covers the push check; (2) a detached gate run whose result gate status reads; (3) gate.md and fan-out.md say so (kit copies byte-equal); (4) one maintained place for current scripts (DEC-192), wrappers never hard-code CE_SESSION; plus CE-205's idle-cache point. Sessions' needs sit in the plugin, the CLI as backup, manual-mode by hand
- 2026-12-06c (claude-code/claude-opus-5-5): built and committed d1d39a4 (verify r2 PASS; gate 2530 passed via gate run --detach, the first real use; push linux green on d1d39a4 via gate run --push --detach). Open: ASK-62 (--push vs --fresh, one doc flag), ASK-61 (MCP detach, follow-on), CE-283 (prune). Owed: release-notes upgrade step for fan-out.md's raised cap (adopters keep 9500 in their context.toml)
- 2026-12-06d (claude-code/claude-opus-5-5): closed: gate run --detach/wait and gate run --push with the Linux check as [gate.push.linux] built (d1d39a4, verify r2 PASS), docs to --push per DEC-405 (9062e76); both run here for real: gate 2539 passed, push linux green on 9062e76
  residual risk: none

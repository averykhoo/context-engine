---
type: Task
id: CE-262
title: Name the default subagent type in the kit contract at the next contract version bump (CE-261)
brief: 'Wait for a version bump: changing it now turns G-D0 red in every adopting repo'
pri: LATER
state: closed
deps: []
goals: [G-1, G-7]
source: session 2026-11-26c
created: 2026-11-26
moved: 2026-12-22d
updated: 2026-12-22d
status: deprecated
closed: 2026-12-22d
---

Name the default subagent type in the kit contract at the next contract version bump (CE-261).

CE-261 shipped the plugin's `context-engine:worker` type and its PreToolUse hooks (FRAMEWORK §6.6, the default subagent type). A harness or session without the plugin has only the spec's sentence. At the next contract version bump, add to the kit contract's § Rules, after the coordinator's bullets, in both `src/context_engine/kit/contract.md` and `docs/framework/contract.md`, byte-equal:

"- **Every subagent, at every depth, starts as a type that leaves out the tools only the top level uses** (FRAMEWORK §6.6): the plugin's `context-engine:worker`, which its hooks pick (in a workflow, `agent(prompt, { agentType: 'context-engine:worker' })`); without the plugin, name such a type yourself."

Do it with CE-207, CE-228 and CE-229.

## Traps

- Not before a contract version bump: G-D0 compares an adopting repo's contract with the installed kit's (DEC-310).
- The coordinator paragraph of FRAMEWORK §6.6 and the contract change together if the line goes inside it (AC-33).
- `docs/runbooks/fan-out.md` is at its G-D1 cap (7990/8000 bytes, measured 2026-11-26): its delegation section would carry a how-to line too, with the cap raise CE-228's log already plans for this bump.

## Read first

- docs/framework/FRAMEWORK.md (§6.6, The default subagent type)
- src/context_engine/kit/contract.md (§ Rules)
- src/context_engine/kit/README.md (§ Claude Code plugin)

## Log

- 2026-11-27a (claude-code/claude-opus-5-5): 324ce70: CE-262: filed; name the default subagent type in the kit contract at its next version (DEC-310)
- 2026-12-18a (claude-code/sonnet-5.5): runbook line landed in fan-out.md; the contract bullet remains for the 0.7 integration (fan-out.md at 12260/12500 bytes, 162/175 lines)
- 2026-12-22d (claude-code/opus-5.6): closed: Carried by framework 0.7 (46e8f6b5, CE-330); verified independently; CI green on bfb34f80 (run 51237426368)

---
type: Task
id: CE-353
title: 'A yes to a DEFERRED decision: name the new-decision-plus-supersede route'
brief: Both refusals point at each other today; no page names the route
pri: LATER
state: closed
deps: []
goals: [G-2]
source: session 2026-12-22d
created: 2026-12-23
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

When the owner answers a DEFERRED decision with "yes, do it", the route is a new owner decision (or `ask answer`) that supersedes the deferred one. No page or message says so: `decision set` to ACCEPTED points at `decision accept`, which refuses too. The clearing text offers REJECTED, BUILT or supersede, so an agent could mark an unbuilt yes as BUILT. Found by CE-344's second verifier, 2026-12-23.

Done when both refusals and the by-hand pages name that route, and these are settled too: "cleared only by" is not strictly true (`decision set` to PROVISIONAL also clears it); the clearing text leaves out `--speaker owner` and reads as if supersede needs an amend first; `decision supersede` takes a DEFERRED decision as the replacement for a standing one.

## Traps

- none yet

## Read first

- `src/context_engine/working.py` (`DEFERRED_HOW`, `_deferred_remedy`)

## Log

- 2026-12-22d (claude-code/opus-5.6): Also from the merge verifier, 2026-12-23: CE-352's rule (only tasks not at HOLD need a NOW item) is still told the old way in AC-55, AC-186, procedures § Clean close step 8 and § Bootstrap step 4, and docstrings in ops.py.
- 2026-12-24b (claude-code/sonnet-5.6): The leftover wording from CE-352 (only tasks not at HOLD need a NOW item) is done, AC-55 and AC-186 included.
- 2026-12-24b (claude-code/sonnet-5.6): closed: both refusals name the new-decision-then-supersede route for a DEFERRED owner decision (13dac425, 91a32b32, DEC-489)
  residual risk: none

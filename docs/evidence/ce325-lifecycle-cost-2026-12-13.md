# CE-325: the token cost of one whole task, engine mode and by hand (2026-12-13b)

FROZEN 2026-12-13 (session 2026-12-13b). Measurement and model for CE-325; the numbers are dated.

All figures are input-token equivalents: cache write 1.25x, cache read 0.1x. Output tokens are given
separately and priced at 5x.

## Measured: engine mode, one medium task (CE-324, a lint rule)

Usage was summed from this session's subagent transcripts. There were 119 agents, 52.5M equivalents
in all.

| Step | Agent | Turns | Equivalents |
|---|---|---|---|
| plan | opus | 46 | 541k |
| build (lead plus phases A and B) | sonnet | 97 | 1,657k |
| verify | opus | 23 | 229k |
| fix round 1 | sonnet | 42 | 325k |
| re-verify | opus | 23 | 173k |
| coordinator's share | main | about 20 | about 470k |
| CI watcher | haiku | about 8 | about 87k |
| **total** | | | **about 3.5M**, plus 132k output (about 0.7M equivalents) |

**Coordinator.** The main transcript holds 340 turns, 52.3M cache read and 17 re-writes over 50k,
spread over about 17 tasks. Per task that is about 20 turns at a 154k context, with about 1 cache
expiry.

**Other tasks:**
- CE-309 (large): about 5.7M.
- CE-297 (records-heavy): about 2.4M.
- CE-286 (4 verify rounds): about 4.4M, plus part of a 1.7M lead.

**Where the cost goes.** Cache reads of each agent's own growing context, once per turn, make up most
of every agent's cost. Reading the runbook is a small part even in manual mode.

## Modelled: the same task with every record op done by hand

There are 29 ops:
- the coordinator, 8: session start, orient, show, promote, close, commit, gate --push, banner;
- the planner, 4;
- the builder, 10;
- the verifier, 3;
- the fixer, 2;
- the re-verifier, 2.

**Assumptions:**
- Each agent reads its text once, mid-run, and carries it for its remaining turns, re-writing it at
  each cache expiry.
- The builder has 2 expiries, while it waits on the whole gate. The verifier and the fixer have 1
  each.
- Each op done by hand costs 3 extra tool turns at that agent's context.
- "Clerk" means one sonnet subagent per coordinator phase (open, close) does the coordinator's ops.

| Option | Reading | Doing | Total added | With a clerk |
|---|---|---|---|---|
| A one file (today) | 1,564k | 866k | 2,430k | 2,117k |
| B per runbook chapter | 655k | 866k | 1,521k | 1,237k |
| C per lifecycle role | 533k | 866k | 1,399k | 1,120k |
| D per op + core + index | 387k | 866k | 1,253k | 986k |
| E per op + full core | 328k | 866k | 1,194k | 930k |
| E' per op + slim core | 227k | 866k | 1,094k | 833k |

**What the table shows:**
- **"Doing" is the same for every option.** Of its 866k, 406k is the coordinator's own extra turns
  at a 154k context. A clerk cuts that to about 90k.
- **The whole task by hand** costs about 3.5M + 0.93M (option E with a clerk) = 4.4M. Today's single
  file costs 3.5M + 2.4M = 5.9M.
- **Per lifecycle role (C) loses to per op.** A role bundle carries ops the agent does not use this
  run, and that carried text is paid for on every turn.

Scripts and raw output: `.scratch/2026-12-13b/wf/` (usage.py, main.py, lifecycle.py).

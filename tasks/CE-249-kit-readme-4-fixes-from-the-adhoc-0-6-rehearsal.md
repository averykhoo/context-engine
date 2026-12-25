---
type: Task
id: CE-249
title: Kit README § 4 fixes from the adhoc 0.6 rehearsal
brief: 'Items 1, 4 done (6c7a373); 2, 3, 5, 6 and Log gaps (a)-(d) left; none blocks a live upgrade: do before the next round'
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-11-19a
created: 2026-11-19
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

Kit README § 4 fixes from the adhoc 0.6 rehearsal (CE-241)

The adhoc rehearsal of CE-241 (2026-11-19a; builder log in `docs/evidence/scratch-ce241-adhoc-log-2026-11-19.md`; the independent verification file is only on the owner's PC) found these gaps in `src/context_engine/kit/README.md` § 4 and RELEASE-NOTES. The verifier confirmed each one against the README text.

1. **Renaming the env with a live server.** Step 1 says a running interpreter on Windows holds its files open, so the rename fails. It did not: `mv env env-9f0e8ca` succeeded while a 0.5 MCP server (PID 9688) was running from it. Windows still reports that process's ExecutablePath as `env\python.exe`, so a search by path after the rename points at the new env, and modules the process has not yet imported load 0.6 code into a 0.5 process. Add a step before the rename: find the processes running from the env, then have the owner restart their Claude Code.
2. **`[gate]` "whatever the pin" is not mechanical** for a gate with several parts whose tests cannot import the engine. Name gate parts and the route through PYTHONPATH (template, gate.md), and note that a repo with `core.autocrlf=true` and no `.gitattributes` stales the gate ids (§ 2a).
3. **Orient's new parts squeeze the banner.** The 2165e3d note covers only the push line. Orient's newer parts ("Last close", "Templates still unfilled", "MCP server not seen") push a banner that used to fit over `orient_max_bytes`, and orient then cuts "Last close".
4. **Copying routes, required or optional.** Step 2 says to copy every new template route because lint cannot tell, while Steps by pin and the cb362ca note call `Unverified hazards` optional. Make them agree.
5. **The rebuild lines.** § 4 updates only the ledger, but § 1 invites a repo to copy the rebuild lines with its ref. Add a step to update the repo's own copy.
6. **"Templates still unfilled"** (62a3987, CE-121) is in no release note or checklist. Mention it as a notice that needs no step.

Also correct CE-241's "one exact text per record": a record can need several waivers. DEC-93 in adhoc has two formulas.

Before audio-workspace's upgrade, at least 1 and 4.

## Log

- 2026-11-19b (claude-code/claude-opus-5-5): Items 1 and 4 done in 6c7a373 (kit README § 4: step 1 finds live engine processes before the rename and drops the false 'rename fails' claim; step 2 states one route rule, optional for a route that only points readers at a path another route holds, and Steps by pin points back at it; 319971a item says one waiver per text). Gate green (2205 passed). Items 2, 3, 5, 6 remain.
- 2026-11-19b (claude-code/claude-opus-5-5): audio-workspace's upgrade (2026-11-19, .scratch/ce241-audio/log.md, verify.md) confirmed items 3 (orient cuts the 19b close's owed lines at a 33-line banner), 4, 5 (a 2nd copy of the ref sat in the banner) and 6; items 1 and 2 did not arise. New gaps: (a) manual-mode record waive step 1 says waive only text no amendment could correct, while RELEASE-NOTES 319971a says waive a citation of a section the target lacks; make them agree. (b) the G-W6 hazard note names only 15b, but the newest close 19a also failed the kit default. (c) section 4 has no step to sweep repo prose made stale by the upgrade (bin/README.md and bin/decisionIds.mjs said the engine generates the decision index; HANDOFF.md's kit intro). (d) F31 in docs/evidence/engine-feedback-2026-11-17.md wrongly calls D-284 section 2/3 mis-citations (CE-250).
- 2026-11-20d (claude-code/claude-opus-5-5): rerank: items 1, 4 done in 6c7a373 and both upgrades are past; the rest blocks no upgrade and moves no milestone exit criterion (G-6)
- 2026-12-06k (claude-code/claude-opus-5-5): Feedback ZK1b and ZK3 (engine-feedback-2026-12-06): add kit README § 4 adoption lines: point repo gate scripts at the engine's gate status (records excluded), and grep the repo's own scripts for the frozen ledger path and the old asked: convention.
- 2026-12-11b (claude-code/sonnet-5.5): feedback 2026-12-11b (python-peass, 2026-12-07 adoption review, bullet 3): adopt does not say to commit via context-engine commit; kit README fix.
- 2026-12-24b (claude-code/opus-5.6): The scratch notes this item cites are now tracked: docs/evidence/scratch-ce241-adhoc-log-2026-11-19.md and docs/evidence/scratch-ce241-audio-log-2026-11-19.md (private details cut); the two verify.md files it also names were not fetched
- 2026-12-24b (claude-code/sonnet-5.6): CE-319's kit README § 3 'Files the adoption retires', item 1, partly covers the Log item here on scripts that read a frozen ledger; this item stays open.
- 2026-12-24b (claude-code/sonnet-5.6): closed: the remaining kit README items and the adopt skill's commit line are in (8e504f96; items 1 and 4 in 6c7a373)
  residual risk: none

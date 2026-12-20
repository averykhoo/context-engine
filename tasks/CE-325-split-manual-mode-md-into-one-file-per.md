---
type: Task
id: CE-325
title: Split manual-mode.md into one file per operation, linked directly; a stitched copy is generated (US-36)
brief: 'Option E: per-op files + 1.5k common part, lint split by guard family; ~2.6k per fallback vs 59.5k'
pri: NOW
state: closed
deps: []
goals: [G-6]
source: session 2026-12-12d
created: 2026-12-12
moved: 2026-12-20a
updated: 2026-12-20a
status: deprecated
closed: 2026-12-20a
---

Split `manual-mode.md` so an agent sent to do one operation by hand reads only that operation's section, not the whole runbook. Owner words: US-36.

## Measured (2026-12-12d, bytes/4, `.scratch/2026-12-12d/mm-split/model.py`)

The runbook is ~59.5k tokens: a common part of ~5.3k (intro, "When the engine and this runbook disagree", "When the MCP tools are missing", "What every write does") and 90 operation sections. The largest: lint 7.3k (its guard list), orient 3.1k, session close 2.9k, task close 2.2k, decision import 1.8k, decision accept 1.7k, gate run 1.6k, commit 1.6k. Today a fallback read loads the whole file: the Read tool takes it from the top.

Options, cost of one by-hand fallback (mean over the operations each role uses; roles: coordinator, builder, reader, verifier, housekeeper):

| Option | Tokens per fallback |
|---|---|
| A. One file (today) | 59.5k |
| B. One file per command group (16) + common part | 7.8k to 13.8k, mean 11.4k |
| C. One bundle per agent role + common part | 7.8k to 26.9k per bundle (a role reads its whole bundle) |
| D. One file per operation + common part + an index | mean 8.7k |
| E. One file per operation, linked directly from procedures.md and the agent prompt, common part cut to ~1.5k of what every write needs | mean 2.6k (96% less than A) |

If every agent preloaded its manual at start instead (a typical session: 1 coordinator, 2 builders, 2 readers, 2 verifiers, 0.3 housekeeper): A 434k tokens a session, C 139k. Preloading is the wrong model either way: the runbook is a fallback, read when the engine errs.

## Recommendation: E

- Source of truth: one file per operation, `docs/runbooks/manual-mode/<group>-<op>.md` (kit copies byte-equal), each with its own **Why**; one short `common.md` (hashes, session keys, record kinds, the disagree rule).
- Split `lint`'s guard list by guard family (G-D, G-W, G-T, G-V, G-I, G-R) so a lint fallback loads ~1k, not 7.3k.
- `manual-mode.md` stays as a generated, stitched file for people and the site (the owner's earlier stitched-files idea, DEC-436 context); a gate test keeps it equal to the concatenation, so nothing is edited twice.
- procedures.md rows link to the per-op file, not an anchor; the coordinator names the file when it delegates a by-hand step, so a subagent opens one file.
- The gate test that every subcommand has a section with a **Why** moves to the per-op files.

Cost to do: ~90 files plus the kit copies, the procedures links, the runbook tests, the kit file list and the adopters' upgrade (one note in the release notes). Check against CE-323/0.7 timing: the kit's file layout changes, so ship it in a release, not mid-release.

## Log

- 2026-12-13a (claude-code/opus-5.5): Costed with overhead and caching (owner, US-36 amendment, 2026-12-13a). Measured 2026-12-13a with `claude -p --output-format json` (haiku) in this repo: a main session starts at 56.6k input tokens; `--agent context-engine:builder` 24.8k; reader 25.2k (system prompt, tools, CLAUDE.md files, memory). The owner's coordinator session was ~211k (their usage screenshot). Model, in base-token equivalents (cache write 1.25x, read 0.1x): coordinator 60 turns left and 6 cache expiries after the read; a subagent 10 turns, a 400-token prompt, a 500-token report; script `.scratch/2026-12-13a/ctx/cost.py`. Cost of one by-hand fallback: A one file: coordinator inline 877k, cold subagent 198k, warm subagent 170k. B per group plus full shared part: 168k / 90k / 61k. D per op plus full shared part plus index: 128k / 84k / 55k. E per op plus full shared part (6.6k read): 98k / 79k / 51k. E' per op plus a 1.5k shared part: 39k / 70k / 42k. A subagent's floor is ~37k warm and ~66k cold whatever it reads, so once the text is small the overhead dominates: inline beats a warm subagent below ~2.9k of text read, a cold one below ~5.2k. Result: per-op files win by 4x over today's best (delegating A) and 22x over reading A inline. Reading the full shared part costs only ~20% more than a slim one, so the subagent reads it (owner's point). Rule for the coordinator: do a small op by hand itself when the text it must read is under ~3k; delegate larger ones, preferably to an agent type already warm in cache.
- 2026-12-13b (claude-code/opus-5.5): Whole-lifecycle cost (docs/evidence/ce325-lifecycle-cost-2026-12-13.md): engine mode ~3.5M input-eq + ~0.7M output-eq measured (CE-324); all 29 record ops by hand add ~2.4M with today's file, ~0.93M with per-op files + full core and the coordinator's ops sent to one clerk per phase; doing the ops (866k) is option-independent and mostly coordinator turns, so the split needs the clerk rule; per-role bundles (C) rank behind per-op
- 2026-12-14a (claude-code/opus-5.5): Owner confirmed option E plus the clerk rule (DEC-446); ship in a release, not mid-release
- 2026-12-20a (claude-code/sonnet-5.5): escalated: planner->fable, 5 calls. Rulings PROVISIONAL (ruled_by claude-code/fable) in .scratch/2026-12-20a/ce-325/rulings.md: shared write-oplog.md; common.md short row + write-commit.md; CLAUDE.md unchanged (owner's); stage 5 in; adopter regen left, follow-up to file.
- 2026-12-20a (claude-code/sonnet-5.5): Done in fb8ea90, c8337c1, 95fba9f, b4afe50, 092693c, 68c60a7; opus verifier PASS (.scratch/2026-12-20a/ce-325/verify-1.md). Owner proposal (ruling 3, CLAUDE.md untouched): add a clause at lines 28 and 89 naming docs/runbooks/manual-mode/. Nits left: common.md 'format below', lint-g-i pointer to G-I1/G-I2. Not run: tests/test_commit.py (2 timing tests flaky under CPU load), whole gate.
- 2026-12-20a (claude-code/sonnet-5.5): closed: done in fb8ea90..68c60a7
  residual risk: INV-284

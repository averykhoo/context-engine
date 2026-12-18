# Prose census, 2026-12-19a (read-only; script .scratch/2026-12-19a/census.py, data census.json)

FROZEN 2026-12-19 (session 2026-12-19a). Transcribed from .scratch/2026-12-19a/prose-census.md, a sonnet reader's census for DEC-453; agent measurement, not owner words. Tasks: CE-332, CE-333.

Scope: 117 .py files (src/context_engine 26 excl. kit, tests 50, tools 41; plugin/ has no .py, only scripts/ce-engine 208 lines sh and agents/*.md).
Method: tokenize (full-line comment blocks) + ast (docstrings); a block classed S by heuristic: date/session key, hedge words (seen, found, once, because, was, rejected...), 3+ lines. P = names an id, <=2 lines. W = rest.

## Totals (heuristic, 2026-12-19)
- code lines (non-blank, non-comment, non-docstring): 34,019
- comment+docstring lines counted: 5,808 (14.6% of code+prose... ~17% of code lines)
- W 3,340 (57%), P 754 (13%), S-flagged 1,714 (30%) in 185 passages
- per tree  (code / W / P / S): src 13,274 / 2,144 / 221 / 1,262 ; tests 18,179 / 1,016 / 482 / 156 ; tools 2,566 / 180 / 51 / 296
- prose density: src 27% of code, tests 8%, tools 21%.

## Precision (hand sample of 16 random S passages)
About 6 of 16 are real story (incident/dated provenance/why-not); the rest are WHAT contracts that carry (CE-n) pointers and run 4-9 lines (module and function docstrings). Precision ~35-40%.
=> estimated true STORY ~600-700 lines (about 11% of comment lines, ~2% of code lines). A stricter filter (dates, once/seen/found/rejected/incident) gives 93 passages / 932 lines, but with the same false positives (module docstrings saying "found"): treat 932 as the upper bound, 600-700 as the estimate.
Greps (lines, src/tests/tools): "once" 95/57/8; dated 2026-xx-xx 34/544/68 (tests: mostly fixture timestamps, not story); `adhoc AAR|docs/evidence/` 19/31/5; "rejected|instead of|chose" 54/64/5; incident words 1/0/0; "seen on" 0/0/10 (tools sabotage tables: "patterns are exact source text from 2026-10-23f").

## Cites an id already
Of 185 S passages, 159 (86%) cite a CE/DEC/AC/US id; of the 93 strict ones, 79 (85%). So most story could shrink to a pointer: the task or decision exists. Most of the prose is a restatement of the task body, not lost history.

## Top 15 files by flagged S lines (strict count in brackets)
src/context_engine/working.py 525 [180]; guards.py 160 [19]; commit.py 126 [75]; gate.py 91 [91]; decisions.py 62 [42]; bootstrap.py 47 [17]; store.py 41 [15]; scope_guard.py 36 [36]; ledger.py 31; hook.py 28 [28]; mcp.py 25 [25]; actors.py 22; gate_detach.py 20 [20]; tools/sabotage_ce26.py 19 [19]; tools/linux_gate.py 18 [18].
(Module docstrings of gate.py 74 lines, commit.py 75, scope_guard.py 36 are design essays: part contract, part rationale.)

## Representative excerpts (true story)
- working.py::orient (comment ~L4697): "a long banner once starved the batons out of orient altogether (docs/evidence/adhoc-dryrun-2026-10-14.md F29)" - incident + evidence pointer, 5 lines; shrinks to "(CE-75)".
- working.py::orient (~L4792): "what Claude Code does with a missing import is not documented (docs/evidence/claude-code-hooks-2026-10-13.md), so nothing else may say it" - rationale held by evidence file.
- working.py (~L5544): "DEC-29 (owner, 2026-10-13a), amended by DEC-69: a stub is stale after this many closes" - pure pointer, already short.
- working.py::session_close docstring (51 lines, CE-195, DEC-163): clean-close sequencing walk-through; mix of WHAT and history.
- tools/sabotage_ce113.py, sabotage_ce126.py, sabotage_ce185.py docstrings: "patterns are exact source text from 2026-10-23f ... session 2026-11-07e" - dated provenance, 6-7 lines each, 40 tools/ files repeat the same boilerplate.
- tools/linux_gate.py module docstring: "The owner works on Windows and CI runs on Linux: a test that leans on Windows behaviour... is green here and red there" - the CE-67 incident narrative (18 lines).
- tests/test_commit.py::(L1108) "CE-134: the milestone's refusal (CE-133) holds on `commit --sweep` too. A dead session's record left mid-edit by hand would ride in..." - what/why of a test, 5 lines; moderate.
- tests/test_working.py (~L2490): "CE-104 (adhoc AAR entry 1): a dead session must not look as live as a working one" - 3 lines, fine (pointer + one-line contract).
- config.py (~L225): "FRAMEWORK 5.5 rule 4 (DEC-36) ... A bool is CE-45's spelling, which init wrote into every repo as `commit = true`" - history of a spelling.
- guards.py (~L2345): "Floors: provenance: JUDGEMENT, CE-30; FRAMEWORK.md held 23 components, 14..." - measured numbers with a date-ish snapshot.

## Docs/runbooks sample
Kit runbooks and docs/runbooks carry little story: 3,759 lines in docs/runbooks; dates in them are examples (`2026-10-08e` session key in manual-mode.md, 14 hits, all format samples) or `created:` frontmatter. No incident narratives found by grep ("seen on", "incident"); fan-out/gate/sabotage have 1 date each (frontmatter). Runbooks are not a problem. plugin/agents/builder.md is 21 lines, no story.

## Answer to the owner's question
Yes in src (27% prose per code line, concentrated in working.py, gate.py, commit.py, guards.py) and in tools/ (sabotage tables), no in tests (8%) and runbooks. But most of it is contract-with-pointers rather than narrative; real incident story is roughly 600-700 lines, 86% of flagged passages already cite a task/decision.

## Recommendation
1. Rule (one sentence), in docs/framework/contract.md Rules (kit/contract.md, framework-owned, so it applies to target repos too) and echoed in plugin/agents/builder.md (the writer): "A code comment or docstring says what the code does and its invariant, in at most 2-3 lines, and names the task or decision (CE-n, DEC-n) that holds the why; incidents, dates, who found what, rejected options and rationale go in the task's comments/body, not the code." A repo-level CLAUDE.md line is a fallback only if the owner wants it narrower than the framework.
2. Lint guard: a hard guard on content is not feasible (no way to tell story from contract; heuristic precision ~35-40% here). A soft guard is feasible: a G-class warning (not red) on (a) comment/docstring blocks over N lines (say 8) outside module docstrings, (b) a session key or 2026-xx-xx date inside a comment/docstring of src/ (tests fixtures excluded), (c) `once|seen on|rejected` with no id. Baseline today would flag roughly 93 passages; ratchet it (G-T-style count may only fall) rather than fail. Needs a task and a sabotage run.
3. Cleanup size: rewriting ~600-700 lines of true story across ~25 files; about 93 strict passages, 79 already cite an id so are pure trims to a pointer. One sonnet agent per file group: working.py alone is ~180 strict lines (half the job); then gate.py/commit.py/decisions.py/scope_guard.py/hook.py/mcp.py; tools/sabotage_*: delete the repeated "exact source text from <session>" boilerplate. Before cutting, check each id's task body holds the text; where not, move it into a task comment (the owner's point) first. Roughly 2-3 agent-hours; risk is the sabotage tables whose patterns/strings are pinned by tests (test_ci, test_roster read docstrings?) - run the whole gate after.
4. Do not touch: tests with dated fixtures (544 date hits are data), frozen provenance.

## Open caveats
- Heuristic S includes WHAT docstrings of 4+ lines; counts are upper-bound. Hand sample was 16 passages only.
- "task comment" is assumed to exist as a record feature; I did not check whether `task comment` is an engine operation (if absent, the rule has nowhere to send story: check `context-engine task` ops before adopting).

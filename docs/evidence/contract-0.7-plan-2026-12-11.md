# Framework 0.7 contract bump: plan (transcribed from .scratch)

FROZEN: a dated transcription; the live record is CE-330 and its Log.

Transcribed verbatim from `.scratch/2026-12-11a/contract-07/plan.md` (planner claude-code/opus-5.5, session
2026-12-11a) on 2026-12-18 by session 2026-12-18a for CE-330, because evidence leaves `.scratch/`. Rulings:
DEC-433 (one epic), DEC-436 (why file, no source split, escaped text with `<details>`), DEC-435 and DEC-443
(clean close states its gate tier, whole gate nagged and kept for the push), DEC-447 (bump now).

## Status on 2026-12-18 (census, HEAD 5e39fd6)

Almost none of the epic had landed when CE-330 started. Already done: CE-306 (`gate run --tests`, e836a5f;
CLAUDE.md § Gate carries it since edeecdd, so row 17's trim was not needed for it), CE-309 (close tiers,
1f63fb4), gate.md's cap raised (8887d49), CE-296 docs half (FRAMEWORK §6.5/6.6, fan-out.md, 2026-12-09b),
CE-301 runbook half (38f0967, held by DEC-431), CE-216 code (c58490a). ASK-73 is answered (DEC-435, DEC-443).
Not started: every contract text row 1-13, CE-214 runbook parts, CE-262, CE-223, CE-280 engine half, CE-302,
CE-271, CE-242, contract-why scaffolding, version mechanics. Later commits under CE-330 are listed in its Log.

---

# Framework 0.7 contract bump: plan (ASK-67)

Planner: claude-code/opus-5.5, session 2026-12-11a, 2026-12-11. Read-only: nothing tracked was edited
and no record was written. Measurements are from 2026-12-11.

## 0. Facts this plan rests on

- `src/context_engine/kit/contract.md` and `docs/framework/contract.md` are byte-equal (`cmp` exit 0):
  141 lines, 10237 bytes. It is loaded into every session through CLAUDE.md's `@docs/framework/contract.md`.
  No G-D1 cap route covers it (context.toml route "Framework contract" has no `max_*`).
- `CLAUDE.md`: 138 lines, 9995 bytes. Its guard is G-D1 on context.toml route `component = "Contract"`,
  `path = "CLAUDE.md"`: `max_lines = 140`, `max_bytes = 10000`, `max_width = 125` (guards.py::G-D1 code in
  `guards.py`, "G-D1 caps"). 5 bytes are left: DEC-430's new `--tests` sentence does not fit without a trim.
- Each session loads about 20 KB of rules (CLAUDE.md + contract) before any work.
- The pin: `working.py::Engine.lint_contract` (G-D0, DEC-23) checks every `framework:` line in CLAUDE.md
  equals the engine's major.minor (`__version__` = `0.6.0.dev0` in `src/context_engine/__init__.py` and
  `pyproject.toml`), the kit block markers (`bootstrap.py::BEGIN, END` = `kit 0.6`) and that the imported
  contract equals the installed `kit/contract.md`, CRLF aside. A contract text change inside one
  major.minor reds every adopter that reinstalls (REGISTER INV-32, INV-68; DEC-310 is the precedent).
  No git tags exist; adopters pin by engine ref.
- Byte-equal guards: `tests/test_kit.py::test_the_kit_runbooks_are_this_repos_runbooks` (AC-37, the six
  runbooks); G-D0 for the contract; `tests/test_kit.py::test_the_kit_contract_carries_framework_6_6_verbatim`
  (AC-33): the `**Ultracode**`, `**The coordinator:**` paragraphs and the first two lines of the
  `- **Do not use \`fable\` subagents` bullet must appear verbatim in FRAMEWORK §6.6. Also
  `test_the_contract_pins_the_framework_and_starts_a_session_alone` asserts several contract phrases.
- Leak check `tests/test_kit.py::LEAK`: no `CE-n`, `DEC-n`, `US-n`, `AC-n`, `INV-n` in any kit file or in
  FRAMEWORK.md. So the shipped contract can never cite `(why: DEC-n)`.
- Rationale precedent: `docs/framework/principles-why.md` (LIVING, 23 KB, one section per principle, route
  cap 500 lines), linked from each FRAMEWORK §1 principle by a one-sentence `Because:` plus
  `([why](principles-why.md#...))`; `tests/test_principles.py` keeps the two in step (CE-254). It is in the
  engine repo, not the kit, and may cite this repo's ids.
- Site: `site.py::build`, run by `.github/workflows/pages.yml` (`context-engine site build "$RUNNER_TEMP/site"`,
  never stored). It lists records only (decisions, stories, board, coverage, register) and does not render
  markdown: bodies are escaped text (DEC-159, no markdown library). It has no page for FRAMEWORK, the
  contract or principles-why.
- FRAMEWORK.md: 3202 lines, no cap; §6 alone is about 1070 lines (1213-2283; the `## Amendments` at 1543
  is inside a code block). Not loaded per session; read by section.
- Task states (`task show`, exit 0 each): CE-216 closed, its contract line moved to CE-305 (deps ASK-67),
  whose Log also carries CE-306/DEC-428's Gate wording (`docs/evidence/ce306-contract-gate-0.7-2026-12-10.md`).
  CE-241 closed, so CE-242 is unblocked. CE-301 runbook half landed in 38f0967; contract half held (DEC-431).
  CE-296 docs half built 2026-12-09b. ASK-73 open, owner leaning "the full gate is for push, not commit or
  close ... okay with some sessions closing when the gate isn't green", fable opinion pending.

## 1. Planned changes

Sizes: S = a sentence or two plus a test assert; M = code or several files; L = a new op.
"Contract" = both copies, byte-equal. Lines = net change to the loaded contract.

| # | Task | Where | Old -> new (gist) | Lines | Size | Deps / order |
|---|---|---|---|---|---|---|
| 1 | CE-280 | Contract § Environment | "The MCP server is optional ... To register it, once per machine: `claude mcp add ...`" (2 bullets, 12 lines) -> "The plugin is recommended (`claude plugin install ...`): it brings the orient hook, the worker hook and the MCP server (`mcp__plugin_context-engine_engine__<group>_<verb>`, `session_start` first); without it the CLI carries every operation." Session start's "`init` writes it to `.claude/settings.local.json`" gains "or the plugin brings it". Engine half (orient's reminder, init's next step, DEC-258..263) is code. | -6 | M (code) / S (text) | first text item: later bullets (CE-262) name the plugin |
| 2 | CE-305 (DEC-324) | Contract § Environment | `CE_ACTOR=<harness>/<model>` -> adds "(committed as a normalized name, FRAMEWORK §6.5; CLAUDE.md may narrow it further, e.g. to a role)". | +1 | S | none |
| 3 | CE-223 | Contract § Environment (and manual-mode § context-engine commit, now) | new: "Multi-line text (a commit message, owner words, a body) goes through a file (`-F`, `--file`, the harness's write tool), never a shell here-string: pick the shell first." | +2 | S | runbook half now, not waiting |
| 4 | CE-305 log / CE-306 (DEC-428, DEC-430) + CE-222 contract part (DEC-412) | Contract § Gate | "Run it before every commit that touches code or tests, and before every push" and "Every push runs the whole gate" -> a code commit needs its own tests green (`gate run --tests <tests>`: those tests and the readers, recorded) or a whole run; the whole gate runs at the batch end [ASK-73 decides whether that is the clean close], before every push, and when change outgrows its tests; a `--tests` run never makes a push green. Wording drafted in the evidence doc above. | +2 | S | after ASK-73 is answered |
| 5 | CE-207 (P19) | Contract § Gate | new: "A green gate is the whole release decision (FRAMEWORK P19): a check only a human runs is a board item to automate, never an accepted residual." | +2 | S | with #4 (same paragraph) |
| 6 | ASK-73 (pending) | Contract § Gate or § Procedures (Close eagerly) | possibly: "a session may close on a green targeted run, or not green, recording partial work; the whole gate is the push's" | +0..2 | S | the ruling |
| 7 | CE-228 | Contract § Rules coordinator bullet + FRAMEWORK §6.6 (same commit, AC-33) | "each task, even a lone one, goes to its own subagent through ultracode;" -> "..., unless its edits are under the size floor (§6.6);". Drop §6.6's "a repo takes the floor up in its own contract" sentence; `tests/test_roster.py` asserts the bullet. CLAUDE.md drops "narrows the contract until CE-228". | +1 | S | same commit as FRAMEWORK §6.6 |
| 8 | CE-262 | Contract § Rules, after the coordinator bullets; fan-out.md how-to line (fits: 11147/12500 bytes) | new bullet: every subagent starts as a type without the top-level-only tools: the plugin's `context-engine:worker` (in a workflow, `agentType: 'context-engine:worker'`); without the plugin, name one. | +3 | S | after #1, #7 |
| 9 | CE-296 (DEC-411) | Contract § Rules, the fable bullet + FRAMEWORK §6.6 (AC-33 pins its first 2 lines) | "Do not use fable unless the owner asks or really necessary" -> keeps that, adds: "When in doubt (a close call, an underspecified requirement, a verifier split), escalate one tier: sonnet to opus, opus to one capped fable reader, fable to the owner." | +2 | S | same commit as FRAMEWORK §6.6 |
| 10 | CE-229 (§5.3 triage) | Contract § Rules, Who decides | new: before raising a question, decide it as a PROVISIONAL agent decision if it follows from the owner's recorded intent (a story or an owner decision: not the principles alone, DEC-336's clarifying clause), with the arbiter's opinion (`ask decide` for an open one), or if cheap to undo; the rest goes to the owner with context and a recommendation. | +3 | S | before #11 (same bullet group) |
| 11 | CE-302 (DEC-389/390/394) | Contract § Rules Decision status; principles-why P8; `working.py` ask.decide body text | Found here: the contract's own "An agent's call stays PROVISIONAL until the owner has reviewed it" is stale too, beside the two texts the task names -> "until it is reviewed: by the arbiter under FRAMEWORK §6.5's list (recorded `accepted_by`, never as the owner's agreement) or by the owner". ask.decide's line likewise; principles-why P8 likewise. | 0 | S-M (code + test) | with #10 |
| 12 | CE-301 (DEC-417, DEC-431) | Contract § Rules Push bullet | "a push the owner asks for comes after the clean close and carries its commit" -> adds "; a release tag is the exception: a later session tags a commit already on main and CI-green (`docs/runbooks/release.md`)". RELEASE-NOTES line owed. | +1 | S | none |
| 13 | CE-214 R30 | Contract § Rules Commit bullet | new clause: "commit whenever the gate is green and the session changed something" (green = #4's targeted run for a code commit). Runbook parts (R19/R20 sweep classes + KEEP + trash-not-rm, R34, R10) do not wait. | +1 | S | after #4 |
| 14 | CE-271 | `decisions.py::superseded_ids`, G-D14, init | no contract text: drop the list-valued `superseded_by` read and its orient notice, G-D14 red on a list, decide init's bundle-root `index.md`. A RELEASE-NOTES Upgrade step for adopters. | 0 | S-M | rides the version; any time before release |
| 15 | CE-242 | new `upgrade --dry-run` op | no contract text; specified from CE-241's two upgrades (now closed). Lets adopters see 0.7's reds before upgrading. | 0 | L | before adopters upgrade; parallel with all text work |
| 16 | version mechanics | `pyproject.toml`, `__init__.py` -> `0.7.0.dev0`; `bootstrap.py::BEGIN/END` -> kit 0.7; `kit/bootloader.md`, both contracts, CLAUDE.md `framework:` line and kit block; `tests/test_kit.py` and `tests/test_working.py` 0.6 literals (e.g. test_working's G-D0 parametrize); RELEASE-NOTES `## 0.7`; kit README § 4 Steps by pin | `0.6` -> `0.7` | 0 | M | first commit of the integration |
| 17 | CLAUDE.md trim | CLAUDE.md | now (no bump needed): drop what the 0.6 contract already says verbatim (Never hand-edit ..., 2 lines; "Close eagerly, without asking"; "never git add -A, never git stash"; Never reuse an id) to make room for DEC-430's `--tests` sentence. After 0.7: drop "narrows the contract until CE-228" and § Gate text the contract now carries. | -4..-8 | S | part 1 now; part 2 after #16 |

Net loaded-contract change: about +12 lines (141 -> ~153), with #1's cut paying for most of the rest.

**Order and why.** All contract text lives in one file, so one builder writes it in sequence (contract
§ Rules: tasks on the same file go to one agent). Commit the version bump (#16) first, then one commit per
task (DEC-22), so every commit is G-D0-green here. Adopters upgrade only to the epic's closing ref, named
in RELEASE-NOTES (INV-32: an intermediate ref inside 0.7 differs from the final contract). #7 and #9 carry
FRAMEWORK §6.6 in the same commit or AC-33 is red.

## 2. Structure: restructure or split?

**The contract (141 lines): no split.** It is small, it is one file Claude Code imports, and it is loaded
whole each session. Splitting into `kit/contract/NN-section.md` stitched by a build step would buy little
for editing and cost: two committed homes for one text (fragments + the stitched `kit/contract.md`, which
G-D0 must keep comparing, since adopters get the stitched file), a golden test that the stitched output
equals `build(fragments)`, a by-hand fallback runbook step (DEC-20), and every editor learning that the
output is not edited. G-D0, AC-37 and adopters are unaffected either way, because only the stitched file
ships. Cost if chosen anyway: M (a build tool, a golden test, a runbook step); value: low at 141 lines.

**FRAMEWORK.md (3202 lines): no source split now; split when publishing.** Splitting the source breaks or
must re-key: G-D3's `§N` citations and anchors across records, `principles-why.md#...` links, AC-33's
§6.6 slice, G-D12 `coverage_spec`, `tests/test_principles.py`, the leak check, routes and the frozen
`FRAMEWORK-v*.md` convention. Cost L, unrelated to 0.7. What the owner wants from it, smaller pages to read
online, comes from splitting at publish time: `site build` cuts FRAMEWORK.md at its `## N.`/`### N.M`
headings into one page per section. Sources stay one file each; the pages are generated, never stored.

**Recommended layout.**

```
src/context_engine/kit/contract.md        # unchanged form: the loaded rules, terse (shipped)
docs/framework/contract.md                # byte-equal copy (G-D0)
docs/framework/contract-why.md            # NEW, LIVING, engine repo only: one section per rule
docs/framework/principles-why.md          # unchanged
site build -> contract.html (rule + expandable why), framework/<section>.html, principles.html
tests/test_contract_why.py                # NEW: every rule key <-> one why section, ids and paths exist
```

Guards that change: none of G-D0's logic; a new route for `contract-why.md` (G-R1, a G-D1 cap); a new
test like `tests/test_principles.py`; `tests/test_ci.py`'s pin of pages.yml unchanged (same op).
Adopters: no impact beyond the usual 0.7 upgrade (contract copy, kit block, runbooks); the why-file is not
shipped, and they read it in the engine repo or on its site, as they read FRAMEWORK.md now.
Cost: S-M (test ~60 lines, site pages ~80 lines, writing ~25 why sections M).

## 3. Rationale per rule

| Option | Loaded cost per session | Notes |
|---|---|---|
| A. Inline cite `(why: DEC-n)` | ~1 KB | Impossible in the kit: the leak check forbids repo ids. A portable cite, `(P8)` or `(§6.5)`, is allowed and half the rules have one already. A cite is not a why. |
| B. One `Because:` sentence per rule, FRAMEWORK §1's style | +25-35 lines, ~+25% of 10 KB | Readable in place; paid by every session forever. |
| C. Footnotes `[^n]` with a notes section | same as B | GitHub renders them; the agent loads both halves anyway. |
| D. `<details><summary>` blocks | B plus the tags | The agent loads raw markdown, so folding saves nothing in context; worst ratio. |
| E. Separate why-file keyed per rule (principles-why's pattern) | ~0 | The contract stays terse; each rule ends with a principle/§ cite; `contract-why.md` holds the why with ids, incidents, records. |

**Recommendation: E plus a portable cite on every rule.** Each contract rule gets a bold lead (10 have one
today; the rest gain one in the 0.7 text) and ends with a principle or section cite. `contract-why.md` has
one `## <bold lead>` section per rule, in contract order: the why, how it is known (READ/REASONED/IMPORTED,
as principles-why), and its record (DEC/US ids allowed there). `tests/test_contract_why.py` fails if a
rule has no section or a section has no rule. One line at the contract's top says where the reasons are.

- In markdown (GitHub): the contract reads as today; `contract-why.md` is a normal document whose sections
  link back to the rule. Since nothing loads it, long incident stories inside it may use `<details>`.
- On pages: `site build` pairs each rule with its why section into
  `<details><summary>rule text</summary>why</details>`. The engine knows the structure (bold leads), so it
  needs no markdown library: rule and why are shown as escaped, wrapped text, as record bodies are now.

## 4. Epic breakdown (ordered)

1. **CLAUDE.md trim, now** (no bump): remove the lines the 0.6 contract already says, add DEC-430's `--tests`
   route to § Gate, stay under 140 lines / 10000 bytes. S.
2. **Owner inputs:** ASK-73 (fable, then owner) settles the Gate/close wording (#4, #6); the open calls below.
3. **The halves that do not wait** (parallel, disjoint files): CE-214 runbook parts + CE-262's fan-out line
   (fan-out.md, procedures.md: one agent); CE-222 gate.md (7964/8000 bytes: raise its cap or move text);
   CE-223 manual-mode; CE-280's engine half; CE-302's working.py and principles-why P8; CE-271 code.
4. **CE-242 `upgrade --dry-run`** (L), parallel; done before any adopter upgrades.
5. **Contract-why scaffolding:** `contract-why.md` for the 0.6 rules, its test and route, and the site's
   contract/framework/principles pages. Can start now; it does not touch the contract.
6. **0.7 wording draft:** one document with every old -> new sentence (rows 1-13) and each new rule's why
   section; an opus verifier reviews it; the owner reads it before integration (what ships to every adopter).
7. **Integration** (one builder, in sequence): version bump commit (#16), then one commit per task, FRAMEWORK
   §6.6 with CE-228 and CE-296, the why sections alongside; then CLAUDE.md's post-bump trim.
8. **RELEASE-NOTES `## 0.7`** with Upgrade stamps (CE-271's migration, the contract copy, the kit block, the
   plugin step), CE-216's and CE-301's owed lines; kit README § 4.
9. **Verify** (a different opus agent), whole gate + `gate run --push`, owner-permitted push, CI watcher.
10. **Adopters upgrade** to the closing ref, each in its own session, with `upgrade --dry-run` first.

## Open calls

1. **Rationale form.** E (separate `contract-why.md`, site expand; ~0 loaded cost; one more LIVING file to
   keep in step) or B (`Because:` inline; readable in place; about +25% loaded text every session).
   Recommend E.
2. **Source split.** Keep one source file each and split only when publishing (recommended; S-M), or split
   the contract into stitched fragments (M, two committed homes) or FRAMEWORK.md (L, re-keys §-citations
   and anchors). Recommend no split.
3. **Rendering on pages.** DEC-159 keeps markdown out of the engine, so the contract/FRAMEWORK pages show
   escaped, wrapped text with `<details>` built from structure. Adding a markdown renderer gives proper
   formatting, but it is a new dependency and goes back on DEC-159. Recommend escaped text for 0.7.
4. **ASK-73's outcome** sets #4/#6: whether the contract names the clean close as a whole-gate point or
   leaves the whole gate to the push and lets a session close not green, recording partial work (the
   owner's lean). Already pending fable; the bump waits on it.

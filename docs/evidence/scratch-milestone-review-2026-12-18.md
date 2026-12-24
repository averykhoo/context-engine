FROZEN: copied from .scratch/2026-12-18a/milestone-review.md on 2026-12-24, cut for a public repo.

# Milestone review and PROVISIONAL decisions (session 2026-12-18a, read-only, dated 2026-12-18)

## Part 1: "Framework fully built" (CE-308, charter § Next milestone)

Verdict: NEARLY. Both exit criteria hold as the charter words them; the gaps are the 0.7 contract bump (DEC-433), FRAMEWORK.md's own DRAFT label, and four open rollback/MCP follow-ups.

### Criterion 1
`context-engine coverage` (run 2026-12-18; generated from FRAMEWORK.md, the 2026-12-10b map, board, lint, engine ops):
components 23 = built 18 + deferred 2 + prose-only 3; procedures 15 = built 13 + deferred 2; guards 48 = built 43 + deferred 4 + prose-only 1; operations 42 = built 41 + deferred 1. "Not yet built, deferred or prose-only (0): none" = zero MISSING / unowned.
- Deferred, each with a reason and un-defer trigger in docs/evidence/framework-coverage-2026-12-10b.md: NFRs, deviation register (+G-T7), G-T4, G-T5 (CE-34), G-V2 and hk.ratchet (CE-168), 6.12 AAR (CE-90, owner "don't need it built now", US-12), 6.13 session rollback op (CE-215, DEC-322).
- Prose-only: Contract (CLAUDE.md), Scratch (global CLAUDE.md), Memory (FRAMEWORK 6.7), G-V4 (CLAUDE.md § Gate / global Assurance traps).
- Built evidence spot-checked first-hand: src/context_engine/{working,guards,gate,gate_detach,lock,archive,bootstrap,ledger}.py exist; guards.py::banner_cites (G-W14); gate.py::_check_args (--push/--fresh); plugin/skills/ has adopt, bootstrap, clean-close, housekeeping, intake, pause, push-and-ci, reconcile-foreign-commits, rerank, resume, rollback-and-close; plugin/agents has builder, lead, reader, verifier, watcher, worker.
- Caveat: "built" for 6.1, 6.11, G-V3 includes a deferred sub-part named in the map Reason (CE-252 fable ruling); the 0 count depends on DEC-424 reading "(built)" map rows as built despite open refinement items. Owner accepted that reading by making CE-252 the criterion-1 vehicle. Coverage is a generated census of spec vs build, not a re-test; I did not run the suite.

### Criterion 2
Met by owner ruling: DEC-432 (ASK-70 "70 okay": EC2 met, CE-93 closed). CE-93 closed c5b812f: FRAMEWORK.md rewritten for users, v0.5 text archived as FRAMEWORK-v0.5-2026-10-23.md, RELEASE-NOTES.md and docs/engine.md added; header says what is not here and where. Remaining nit: header still reads "Framework 0.6. Status: DRAFT" (FRAMEWORK.md line 3); file is 3221 lines. Not a milestone blocker, but "DRAFT" must go for 1.0.

### Board: blocking vs polish
Milestone-blocking (criteria as written): none. Nothing open is named by an unbuilt element.
Needed before CALLING it 1.0 (not the milestone): 
- 0.7 contract bump epic (DEC-433, planned from ASK-67): CE-207, CE-228, CE-229, CE-262, CE-302, CE-271, CE-242, contract parts of CE-214/216/222/223/280/296/301; CE-305 (waits ASK-67/DEC-324). I found no single epic task on the board list; HANDOFF/DEC-433 hold it.
- Rollback: CE-291 (6.13 amendments a-d) and CE-290 (drill) are small doc/drill items that make the by-hand 6.13 trustworthy; CE-215 (engine op) stays deferred.
- CE-280 (plugin-first orient/MCP wording) reworks DEC-258/259/260/263; user-visible, and python-peass feedback says orient wrongly tells plugin users to `claude mcp add`.
Polish / later: CE-47, 94, 193, 199, 204, 206, 209, 211, 220-223, 230, 234-236, 243-249, 255, 270, 274, 276, 281, 285, 294-299, 303-327, CE-325, CE-257, CE-275, CE-298, CE-323 (NOW, kit template fix); all SOMEDAY (34, 90, 168, 169, 202, 215, 226, 227, 256, 277, 287-289, 292).

### 1.0 sketch
After 0.7 ships (contract bump, plugin-first wording, version pins and upgrade --dry-run CE-242), 1.0 is a stabilisation release, not new features: freeze the section numbers and contract, drop "DRAFT" and the list-valued superseded_by read (CE-271), regenerate the coverage map once against the 0.7 text, resolve or explicitly defer CE-291/290 rollback and CE-280, accept or supersede the PROVISIONAL decisions below, run the release runbook (docs/runbooks/release.md: whole gate + Linux gate, CI watcher, fresh-user install trial from PyPI, re-run BROKEN repros), and state in RELEASE-NOTES.md what 1.0 promises (compat of record kinds, ops, kit, plugin) and what stays deferred (NFRs, deviation register, G-T4/T5/V2, AAR, engine rollback op). Owner decides whether 1.0 waits on adopter feedback (CE-193) from the four adopting repos.

## Part 2: 13 PROVISIONAL decisions (decision find, 2026-12-18)

| DEC | Decided (plain) | Still holds? | Recommend |
|---|---|---|---|
| 258 | Orient detects "no MCP server" via a mark file the server writes on first tool call, not by reading Claude Code config | Code matches (working.py::MCP_MARK, mcp.py). But DEC-395/397 made the plugin recommended and CE-280 reworks it; python-peass found it misfires for CLI-only/plugin sessions | Reconsider: fold into CE-280, supersede there |
| 259 | Mark is sticky, written once, never refreshed | Holds in code; same CE-280 issue | Reconsider with 258 (supersede by CE-280 outcome) |
| 260 | Notice has no opt-out, shown until the mark is written | Holds in code; owner (DEC-395) wants plugin "strongly recommended", CLI fallback, MCP line dropped; a no-opt-out nag now contradicts that | Supersede by CE-280 |
| 262 | Contract and 11.1 unchanged; no framework bump for CE-177 | Holds (contract still silent on MCP); bump now planned as 0.7 (DEC-433), CE-280 contract text waits for it | Accept (becomes moot at 0.7) |
| 263 | Mark is gitignored machine state, not op-logged, write failure swallowed | Holds in code; is mechanism only, survives if a mark stays at all | Reconsider with 258; accept if CE-280 keeps any mark |
| 306 | Housekeeper agent lives only in this repo's .claude/agents/, not kit or plugin | Reason overtaken: plugin now ships six agent types (DEC-359 D7, DEC-362); CE-281 open to ship it; .claude/agents/housekeeper.md still exists, plugin/agents lacks it | Supersede by CE-281 when built (until then it holds) |
| 322 | Rollback-and-close designed (6.13), done by hand; engine op deferred to CE-215 | Holds: plugin/skills/rollback-and-close and procedures exist; coverage lists 6.13 deferred; CE-215 SOMEDAY | Accept |
| 323 | Rollback undoes records by their ops and files by path, never revert/reset/stash; owner's word only; ends in a close entry | Holds (guards G-W7/G-D2 unchanged); fable amendments a-d pending in CE-291, so text may be amended not overturned | Accept (CE-291 amends) |
| 398 | Linux/commit checks are push checks keyed on commit, not gate parts | Holds: context.toml [gate.push.linux], gate.py push path, CLAUDE.md § Gate | Accept |
| 399 | gate run --push composes local gate + push checks under one lock; open owner point: fresh local run each push? | Owner point answered by DEC-405 (ASK-62 option A: skip a covered local gate, --fresh stays). Code and CLAUDE.md follow | Accept |
| 400 | Detached gate run is a re-exec child with state file; green only from rows | Holds (gate_detach.py, --detach, gate wait); MCP exposure left to CE-285 | Accept |
| 401 | tools/README.md classes scripts maintained or historical; DEC-192 follow-on closed | Holds (tools/README.md exists, tests/test_tools.py per decision); not re-run here | Accept |
| 445 | G-W14 reds a closed task cited anywhere in a banner, provenance included; session close refuses too (fable ruling on DEC-444) | Holds: guards.py::banner_cites, Engine banner check before writes; owner DEC-444 said fail the lint now | Accept |

Suggested one-pass: accept 262, 322, 323, 398, 399, 400, 401, 445; leave 258/259/260/263 PROVISIONAL and let CE-280 supersede them (do not accept 260); leave 306 until CE-281, then supersede.

Commands run: context-engine task show CE-308/CE-252/CE-93, task list, coverage, decision find --status PROVISIONAL, decision show x13 (all exit 0). Suite not run.

FROZEN: the review of 2026-12-28, for CE-308.

# Is "Framework fully built" done? (CE-308, 2026-12-28, at commit dafa2cb5)

**Answer: nearly. Call it done after one short records task (below).** Every unbuilt part has a stated reason, but for six of them the reason is out of date, incomplete or circular, so criterion 1 is not cleanly met. "Done" would mean built and tested here, not proven elsewhere: 0.7 is still a beta, and I found no record of another repo having trialled it. Do not call it 1.0 yet.

## The two exit criteria

**1. Everything the framework names is built, deliberately prose-only, or deferred with a reason: NEARLY.**

- `context-engine coverage`: components 23 (18 built, 2 deferred, 3 prose-only); procedures 15 (13, 2, 0); guards 50 (45, 4, 1); operations 43 (42, 1, 0). Nothing is unowned, and that zero can fail: a made-up guard added in a clone was named by coverage and lint.
- CI is green on exactly this commit (run 52067917646, Linux and Windows; 4,220 tests); lint is clean.
- In an empty test repo, set-up, a session, a task, a refused duplicate and both closes worked.

| Unbuilt part | What is wrong with its reason | Fix |
|---|---|---|
| Background check pass at session start (§6.1) | Circular: "until it is built or the owner drops it". The text reads as if it runs. CE-277 covers only its lock | Defer it in the text with a real trigger, or drop it (owner) |
| Ledger rotation (§7.1, CE-169) | Circular: it waits for a size cap, but setting the cap is CE-169's own first step. The ledger went from 88,886 bytes (2026-11-01) to 269,685 | Set the cap, with its reason; rotate when the ledger passes it |
| G-T7, the guard on deviating and retired criteria | "Comes with the deviation register", but half applies already: a retired criterion must name a decision. AC-226 names none, and nothing checks (INV-87) | Name DEC-468, which retired its story; build that half, or give it its own reason |
| Mutation testing (G-T5, CE-34); test-count floors (G-V2, with `hk.ratchet`, CE-168) | "The suite is large" is said not to have happened. It is 4,220 tests, and "large" has no number | Set a number or another reason, or build them |
| Rollback operation (§6.13, CE-215) | The map says "first by-hand rollback"; the framework now says "first real rollback, or the owner asks" | Correct the map |

**The background pass is partly covered already.** Overdue questions are built: orient shows them, and a close is refused while one is unraised. Lint (G-T1) catches a live story with no criterion. The housekeeper agent reports unrecorded owner words, but only in what it is shown. Not built: the pass itself, the checks that need judgement (criteria that no longer fit the code, or need a recheck after a design change), routing its flags to a bigger agent, and reports tied to the state of the tree.

The coverage map dates from 2026-12-10, before the 0.7 text. Coverage cannot see an unbuilt part inside a built section, such as the first two rows. The map also errs the other way: it calls the cross-repo question index (§5.6) and the stale-session guard (G-W11) unbuilt, and both are built.

**2. FRAMEWORK.md is rewritten for its users: MET.** The owner ruled so on 2026-12-11 (DEC-432). It still opens with a summary and a guide, its file links resolve, it cites no task or decision of this repo, and every principle has its reason in the why-file. It says DRAFT, as its own rule wants below 1.0.

## What 0.7 added that is not built, or not proven

- **Not built:** `upgrade` only reports what is needed and the move is by hand; the text says so, but AC-258 asks for more.
- **Not built, older than 0.7:** holding a `sign-off: required` story's criteria at `planned` until the owner signs (§3.3; no check, INV-87, and the form of a sign-off is unsettled, §9.3). The text itself defers the answer-in-place question file (§5.6), agents that hand-edit files (§6.11) and the after-action review (§6.12, CE-90).
- **Built, not yet seen working for real:** the release workflow (CE-365; never run, no tags yet, waits for the owner's GitHub settings); feedback as GitHub issues (CE-274; none posted); owner words kept apart from stories (CE-362; used only here, by the records); rollback (drilled in a clone; the runbook's new checks lack tests, CE-393).
- **Rules with no check:** parts of the reworded contract, such as escalating doubt one tier.
- **Criteria:** of 297, 285 are tested, 1 retired, 11 planned. Five planned ones look like leftovers: AC-254 and AC-267 to 269 repeat tested ones, and AC-250 has a test. Six are real: AC-62, 63, 64, 200, 201, 258. AC-221 is tested, but the test for half of it (the close comes before the push) lacks its marker.

- **Text with something else, or nothing, behind it** (the verifier's finds): §6.1 and §10 put per-tier models in `context.toml`, which nothing reads; §3.3 says planned criteria are counted in a generated block, and there is none; §6.11 gives the tier-1 agent two jobs the session does. Of the overdue rule for questions, the "last N sessions" half has no test.

## The open board

- **Bear on this milestone:** CE-34, CE-168, CE-169, CE-215, CE-277, CE-90 (deferred parts); CE-393 and CE-391 (wanted, not required; CE-391 was built the same day).
- **Bear on what comes next:** HOLD items CE-373 (freeze 0.7), CE-362 (release and roll-out), CE-274 (first real issue), CE-235 (README lists); also CE-193, CE-328, CE-350, CE-365, CE-381.
- **Do not bear on it:** CE-47, CE-380, CE-303, CE-204, CE-276, CE-230, CE-294, CE-327, CE-255, CE-287 to 289, CE-292, CE-202, CE-285.

## Recommendation

1. File one small records task: a new coverage map checked part by part against the 0.7 text; the reasons in the table fixed, with the ledger cap and AC-226's decision; the five leftover criteria tidied (each one retired names a decision, or it repeats AC-226's gap); AC-221's second test marked. Building half of G-T7 would be a separate code task.
2. First ask the owner: defer or drop the background check pass? Only the parts listed above as not built are at stake.
3. Then ask the owner to call the milestone met and pick the next one. They agreed to "a new milestone after 0.7" (DEC-468); I found no record of which.

| Next milestone | What it would take | Goal |
|---|---|---|
| **A. 0.7 proven in the owner's other repos (recommended)** | The owner names a free repo; upgrade it and fix what it finds; freeze 0.7; set up and make the first tagged release; then the other repos, one at a time; one real issue handled end to end | G-6 |
| **B. Sessions cost less** | Trim CLAUDE.md (CE-47), weekly token numbers (CE-380), planner and work-split trials (CE-204) | G-1 |
| **C. The framework checks and improves itself** | Mutation testing, test-count floors, the after-action review, the background pass. The most building, and the owner has said the review is not needed yet | G-2, G-7 |

A tests what matters most and fits "let it run a while" (DEC-453). The owner has held the roll-out (DEC-480) and said the other repos are busy (DEC-468), so A starts only on their word; B can fill the wait.

**A 1.0 plan would need:** 0.7 frozen and a quiet period in several repos; the new story form the default (0.8, DEC-463) and the old one removed after it, so 1.0 follows or absorbs 0.8; a written promise of what will not break and what stays deferred; the 34 PROVISIONAL decisions reviewed; one real release run, upgrade and feedback issue; the DRAFT label dropped; the owner's yes.

## Not checked

The other repos themselves; the full suite locally (CI's result was used); each "built" row by hand; the plugin inside a live Claude Code session; whether the text reads well to a newcomer.

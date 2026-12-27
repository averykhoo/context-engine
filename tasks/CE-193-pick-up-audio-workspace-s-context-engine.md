---
type: Task
id: CE-193
title: Pick up context-engine feedback from every adopting repo (audio-workspace, adhoc, zanzibar, intervals)
brief: Take entries into records here; never edit the entries in audio-workspace
pri: LATER
state: open
deps: []
goals: [G-6]
source: session 2026-11-06e
created: 2026-11-06
moved: 2026-12-12c
updated: 2026-12-27a
---

Pick up audio-workspace's context-engine feedback: `C:/Users/user/PycharmProjects/audio-workspace/docs/context-engine-feedback.md` (one entry per item, newest last). From 2026-11-06e, audio-workspace's `CLAUDE.md` tells its sessions to add entries there, so the file keeps growing. Read it whole, take every entry since the last pick-up into records here (a task, a comment on an existing one, or owner words through intake), and record in this item's Log which entry numbers were taken. Do not edit the entries there: the file's header says fixes are marked here.

State at 2026-11-06d (audit; 10 entries):
1. Setup registers the MCP server: CE-177 (LATER), ASK-33.
2. A green gate is enough to ship, as a framework principle: the owner said yes (US-20, 2026-11-06e); the FRAMEWORK change is its own task.
3. `ask new` accepts empty Options/Recommendation: probably fixed by CE-44 (`guards.py::ASK_PLACEHOLDER_RE`, G-W4); verify, then audio-workspace may only need a re-pin.
4. No way to record a partial owner answer without closing the ask: new.
5. Owner words and the ruling share one field; one `ask answer` over several ids: adjacent to CE-111, CE-113; the multi-id part is new.
6. A clean close can leave the banner stale, so the next gate goes red (G-W1): new; check against the current `session close` first.
7. Close eagerly vs a back-and-forth: the owner's view is US-21 (2026-11-06e): close eagerly fits ephemeral conversations, long-lived sessions fit design, and cheap enough sessions may remove the need.
8. The actor string `claude-code/<model-id>` writes model ids into committed records, against the harness rule on pushed files; conflicts with FRAMEWORK §6.5 and is adjacent to CE-122: needs an owner call.
9. fan-out.md: make "check the file on return, persist on receipt" required: small wording.
10. Every `ask answer` makes its own commit: new; pairs with 5.

The adhoc trial's feedback was taken in already (CE-7; frozen copy `docs/evidence/adhoc-feedback-2026-10-21.md`).

## Traps

- Entries 3 to 10 are agent-raised; only entry 2 (and the owner's view on 7) are owner words. Owner words go through intake verbatim; agent entries become tasks.

## Read first

- C:/Users/user/PycharmProjects/audio-workspace/docs/context-engine-feedback.md

## Log

- 2026-11-06e (claude-code/claude-opus-5-5): audio-workspace ba31e29d (2026-11-06e, local, unpushed; its gate passed): its CLAUDE.md now tells sessions to append context-engine feedback to docs/context-engine-feedback.md. US-21's criterion is AC-185 (planned).
- 2026-11-07e (claude-code/claude-opus-5-5): 2026-11-08 pick-up, entries 1-12 (all; next is 13): 1 CE-177/DEC-155; 2 US-20/CE-194; 3 done, no task (guards.py::ask_problems, CE-44/CE-158/CE-201; audio-workspace needs a re-pin); 4 CE-208; 5 and 10 CE-209; 6 and 7 done by CE-195 (DEC-163, US-21); 8 ASK-37; 9 CE-210; 11 CE-211; 12 ASK-38, its words not taken here as owner words. Also filed CE-212 (task show corrupts a body naming PLACEHOLDER, seen on this item). Calls: DEC-316.
- 2026-11-07e (claude-code/claude-opus-5-5): fix round 1: the milestone of DEC-316 (856bd83) committed CE-208, CE-209 and CE-212 lint-red (G-D3); fixed by hand and committed here. Root cause filed as CE-213 (task new, comment and section have no write-time G-D3 twin).
- 2026-11-07e (claude-code/claude-haiku-5-5): Done: feedback entries 1-12 taken into records (commits b489e83 CE-193: fix G-D3 citations and 856bd83 committed; log entries 1-12). Left for owner: answers to ASK-37 (entry 8 actor string) and ASK-38 (entry 12), and the audio-workspace re-pin for entry 3; entries 13 onward wait for the next pick-up.
- 2026-11-10a (claude-code/claude-opus-5-5): the owner answered entries 8 and 12: ASK-37 as DEC-324 (option D, carried out by CE-216); ASK-38 as DEC-325 (US-24 taken in; CE-217, CE-218). Still owed: audio-workspace's re-pin for entry 3, and entries 13 onward at the next pick-up.
- 2026-11-17b (claude-code/claude-opus-5-5): owner 2026-11-17 (verbatim): 'Okay collate all the feedback, let's handle that now and then we can upgrade those to 0.6 / The demo repo is a clone so the feedback might just be a duplicate'. Pick-up 2026-11-17b: entries 13 onward, adhoc's AD-112 collation, and the intervals/zanzibar 0.6 upgrades.
- 2026-11-17b (claude-code/claude-opus-5-5): pick-up 2026-11-17b: entries 13 onward taken (entry 13 -> F7, F13, F14) plus adhoc AD-112's collation and the intervals/zanzibar upgrade friction; filed as DEC-347, CE-238..CE-247, and comments on CE-166, CE-208, CE-209, CE-210, CE-211, CE-213, CE-216, CE-222; next pick-up starts at entry 14
- 2026-11-17b (claude-code/claude-opus-5-5): re-tier 2026-11-17b (agent's call, owner: 'let's handle that now'): CE-238 NOW; CE-239, CE-240, CE-241, CE-237 (owner-held on its 8 questions) NEXT; trials CE-224, CE-226, CE-227 to LATER. Filing verifier's notes on the frozen evidence doc: its F31/F33 action cells say NOW/NEXT where the filed tiers differed (now as intended); F15/F18 went unfiled because their tasks are closed, not because fable said wait; F22's new part (record 'no CI' once, push skips the watcher) is unfiled; F21's severity and adhoc hazard 3 carry fable's judgement unmarked.
- 2026-12-06k (claude-code/claude-opus-5-5): Pick-up 2026-12-06k: all four feedback files (engine-feedback-2026-12-06). Next: audio-workspace entry 17; adhoc after heading '2026-12-06: build verdict-critical code on opus'; zanzibar after '2026-12-06: a repo lint still reads the frozen pre-engine ledger'; intervals has none. Filed 4 tasks; woven into CE-210, CE-214, CE-216, CE-222, CE-249, CE-250, CE-267; owner rulings DEC-410..412.
- 2026-12-11a (claude-code/opus-5.5): rerank: to NEXT: adopter feedback (G-6) should feed the 0.7 plan before it freezes
- 2026-12-11b (claude-code/sonnet-5.5): pick-up 2026-12-11b: filed CE-310..CE-322 (13 tasks) and ASK-74 (strike/redact); comments on CE-309, CE-297, CE-220, CE-215, CE-249, CE-280, CE-274, CE-307; next pick-up starts: audio-workspace entry 19; adhoc after '2026-12-06: build verdict-critical code on opus'; zanzibar after '2026-12-10: criterion set cannot choose which marker file is the claimant'; intervals after '2026-12-10 · decision supersede takes OLD then NEW'; python-peass after '2026-12-07: what the adoption review and its fix ran into (engine pin 9062e76)'. Sources now include python-peass (and intervals has a file).
- 2026-12-18a (claude-code/opus-5.5): 2026-12-18a pick-up: census in .scratch/2026-12-18a/adopter-feedback.md; audio-workspace next starts at entry 19; adhoc 2026-12-12 gate-snapshot entry and intervals 2026-12-12 tasks= entry filed as new tasks; intervals supersede-undo commented on CE-215; python-peass 12-12 entries already on CE-280 and CE-317.
- 2026-12-22d (claude-code/opus-5.6): Owner, 2026-12-23 (verbatim): 'you can read all the local pc repos for feedback. i don't think repos on other pcs have feedback set up? but you can try messaging the agents on other pcs to see if they have stuff to say'. A reader is collecting every local repo's new entries; the one reachable session on another PC (Dsai container) was asked, with CE-351's commit-message question.
- 2026-12-22d (claude-code/opus-5.6): Pick-up 2026-12-23: 35 entries in five files, one new (audio-workspace 19: CE-357); another PC's session: CE-355, CE-358, CE-351; two agents without the plugin: CE-356. Next starting points and each repo's 0.7 upgrade notes: docs/evidence/engine-feedback-2026-12-23.md
- 2026-12-24b (claude-code/sonnet-5.6): DEC-479's issues replace these pick-ups by hand once the adopting repos have moved to them; close this then.
- 2026-12-24b (claude-code/opus-5.6): The scratch notes this item cites are now tracked: docs/evidence/scratch-adopter-feedback-2026-12-18.md (private details cut)
- 2026-12-27a (claude-code/opus-5.6): rerank: stays at LATER (G-6): pick-ups can still be done for any repo in reach; adhoc's pushed file has nothing new on 2026-12-27. Close it once the repos post issues instead (DEC-479).

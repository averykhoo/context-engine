---
type: Task
id: CE-301
title: "Reword release.md and the contract's push sentence for DEC-417: a release is its own session, its tag pushed while open on an older pushed green commit"
brief: Kit contract wording waits for the next contract version bump (DEC-394); runbook copies stay byte-equal
pri: HOLD
state: closed
deps: []
goals: [G-3, G-7]
source: session 2026-12-08c
created: 2026-12-08
moved: 2026-12-22d
updated: 2026-12-22d
status: deprecated
closed: 2026-12-22d
---

Carry out DEC-417 (ASK-63, fable's option A; docs/evidence/fable-rulings-ask63-2026-12-08.md). release.md now orders a tag push as 'ask, close, gate, push, watch'; reword it: the working session closes and pushes as today; the release session then tags that pushed commit (never HEAD, which holds its own open stub), watches the release run through upload, confirms live, runs the install trial and verifier, writes the evidence, closes and pushes main. The contract's 'a push the owner asks for comes after the clean close and carries its commit' gains the tag exception: a tag on a commit older than the session, already on main and CI-green. Update FRAMEWORK 6.8 and procedures.md § Push and CI to match; kit copies byte-equal.

## Log

- 2026-12-10b (claude-code/sonnet-5.5): ASK-71 filed: optional release-tag exception in CLAUDE.md beside 'close, then push (US-25)'; contract sentence still waits on ASK-67 (0.7)
- 2026-12-10b (claude-code/sonnet-5.5): escalated: planner->fable: contract vs runbooks until 0.7 left as is (CLAUDE.md untouched); RELEASE-NOTES line deferred (file dirty with CE-252 hunk). Runbooks, FRAMEWORK 6.8, kit copies done uncommitted. Still disagreeing with the new text until the owner adds the exception: the contract's Push sentence (ASK-67/DEC-394, 0.7) and this repo's CLAUDE.md § Procedures 'close, then push (US-25)'. RELEASE-NOTES line owed, goes with the 0.7 entry.
- 2026-12-10b (claude-code/sonnet-5.5): landed in 38f0967: release.md, procedures.md, FRAMEWORK 6.3/6.8/7.5, kit copies, guard test. Left open: the contract's Push sentence (ASK-67/DEC-394, 0.7 bump) and the RELEASE-NOTES line (file dirty with a CE-252 hunk; goes with the 0.7 entry)
- 2026-12-11a (claude-code/opus-5.5): rerank: to HOLD per DEC-431 (owner: hold until fixed properly); released when the 0.7 epic is filed (DEC-433), then an epic child (G-7)
- 2026-12-22d (claude-code/opus-5.6): closed: Carried by framework 0.7 (46e8f6b5, CE-330); verified independently; CI green on bfb34f80 (run 51237426368)

---
type: Decision
id: DEC-352
title: "CE-253: sabotage pointers in FRAMEWORK move to P20; what cites P7 stays; P21 adds guards in the engine and names the engine's charter by its fourth rank"
actor: agent (claude-opus-5-5)
decision_status: ACCEPTED
refs: [DEC-348, ASK-42]
tasks: [CE-253]
decided: 2026-11-26
session: 2026-11-25a
body_sha: sha256:5b510e8d0ce914c5c8c67d2465c0222e89157d8acd6710f17251341f4eb46b56
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-370
---

**Call (CE-253, PROVISIONAL).** Scope and two corrections to the task's own wording:

- (a) FRAMEWORK's sabotage pointers move to P20: §0.1 job 2, the §6.6 builder row, §8.2 G-T5; §7.5 cites both P7 and P20. One home per statement (P1).
- (b) What cites P7 for sabotage stays: the contract, the charter, and the code cites in guards.py, working.py and errors.py. P7 keeps its sabotage bullet, so they stay true; the contract and charter are not this task's (a contract change needs a version bump, DEC-310, CE-228; the charter is the owner's).
- (c) The sabotage runbook's `title:`, the kit README row and the route `note` that repeat it keep their "fail" wording: out of scope; a later pass may align them.
- (d) The task said "new record kinds, guards and routes come in through config". The engine takes kinds and routes from config, but a new guard is engine code: config only sets what guards read and which are off (§8.0). P21 says so, and says engine-only additions (a guard, an operation, a change mode) are added once in the engine for every repo, rather than claim a repo can add a guard by config.
- (e) FRAMEWORK is read by adopting repos whose own charters rank differently, so P21 names "the engine's charter, its fourth rank" (less context per procedure over more features), not "the charter's rank 4".
- (f) §7.4's "(P18 A)" becomes "(§6.10, P16)", since P18's A no longer means access.

**Why.** Each keeps every statement true after the rewording without reaching into files the task does not own, and corrects two task phrasings that would have made FRAMEWORK say something false.

Derived from: DEC-348

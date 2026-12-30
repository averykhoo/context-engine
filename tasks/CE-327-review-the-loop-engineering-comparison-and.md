---
type: Task
id: CE-327
title: Review the loop-engineering comparison and decide what the framework takes from it
brief: the owner picks takeaways; never merge principles without the per-rule loss list
pri: LATER
state: closed
deps: []
goals: [G-7]
source: session 2026-12-16a
created: 2026-12-16
moved: 2026-12-30e
updated: 2026-12-30e
status: deprecated
closed: 2026-12-30e
---

Review the loop-engineering comparison and decide what the framework takes from it

The owner (2026-12-16): "Keep the summaries and extracted page and url somewhere and make a task (or ask) to look at it later".

Sessions 2026-12-15d and 2026-12-15e compared https://jonathannen.com/principles-of-loop-engineering/ with FRAMEWORK.md.
Nothing is decided yet. The owner picks which takeaways to act on, and each becomes its own task or decision:
- a backpressure rule: bound what the next stage has not yet verified (open tasks, unpushed commits, pending questions);
- a stop-all switch with automatic triggers (e.g. a merge-conflict count, a second red gate in a row);
- a narrow "independent evaluator" umbrella over §6.6 and P14, both kept verbatim (not a merge: the analysis shows a merge loses detail);
- the after-action review (§6.12) built as a closed loop that changes the instructions, not only the code;
- a cold-read verifier tier for small tasks;
- a periodic pass that prunes guards newer models no longer need;
- and the stances where we disagree, above all agents editing FRAMEWORK.md rules provisionally (DEC-19) against the article's "the loop cannot rewrite its own instructions".

## Traps
- Do not merge principles into a general wording without the rule-by-rule loss list in the evidence file, § 3.
- The article's full text is not in the repo (public repo); re-fetch it from the URL.

## Read first
- docs/evidence/loop-engineering-2026-12-15.md (§ 1 disagreements and takeaways, § 3 the merge analysis)

## Log

- 2026-12-27d (claude-code/opus-5.6): From CE-227, dropped 2026-12-27 (DEC-511): its idea belongs with the cold-read verifier here, for high-risk tasks too. A second verifier gets only the task and the diff, no plan and no builder's report, so their framing cannot sway it. If picked: define high-risk first, record what each verifier found and the overlap, and adopt it only if it finds real defects the normal one missed. Estimated then at about $0.5 a task.
- 2026-12-30e (claude-code/opus-5.6): closed: Decided by the owner (DEC-529): fable reviews every weakening of a rule (CE-404); after-action changes and pruning go to CE-90; backpressure, the stop-all switch, the cold-read verifier and the umbrella principle are not taken
  residual risk: none

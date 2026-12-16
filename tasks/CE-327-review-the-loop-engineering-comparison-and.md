---
type: Task
id: CE-327
title: Review the loop-engineering comparison and decide what the framework takes from it
brief: the owner picks takeaways; never merge principles without the per-rule loss list
pri: LATER
state: open
deps: []
goals: [G-7]
source: session 2026-12-16a
created: 2026-12-16
moved: 2026-12-16a
updated: 2026-12-16a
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

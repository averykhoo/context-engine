---
type: Task
id: CE-90
title: After-action review and periodic review, for each project and for the framework itself, triggered by the owner
brief: Owner-triggered by hand for now, nothing built; the framework is a project, so the review applies to itself too
pri: SOMEDAY
state: open
deps: []
source: session 2026-10-15c
created: 2026-10-15
moved: 2026-10-30a
updated: 2026-12-31a
goals: [G-7]
---

US-12 (amended 2026-10-15c). The owner triggers these by hand today and does not need them built yet. Two loops:
- **AAR, per session:** what worked well and what could be improved (FRAMEWORK §6.12 has only a first note; today it goes in the ledger `summary:`).
- **Periodic review, per project:** is the system working? Read the AARs and the ledger, and decide which recurring notes become a task or a framework change. In Deming's Plan-Do-Check-Act terms this is Check and Act, which the framework lacks (session 2026-10-15c review).

Both apply to this repo as a project and to the framework as a project.

To design: where AAR notes live (a ledger field or a kind of its own); the review's inputs (AAR notes, flow measures the ledger can give, such as sessions per closed task, the age of owner questions, the pause-to-close ratio and red CI after a green local gate); its output (tasks, decisions, a dated evidence doc); and how the owner starts one (a procedure in procedures.md with its by-hand step, P16).

## Traps
- A review that only produces prose is the gap this task is meant to close: each finding must end as a task, a decision or "no change", with an id.

## Read first
- docs/stories/US-12-sessions-leave-an-after-action-review-so-the.md
- docs/framework/FRAMEWORK.md §6.12

## Log

- 2026-10-30a (claude-code/claude-opus-5-5): rerank: G-7: the owner said AAR/review 'does not need them built yet' (US-12). Record it as deferred with a reason in CE-164's new coverage map.
- 2026-12-30e (claude-code/opus-5.6): From CE-327 (DEC-529, owner: "okay to update ce90"): the review's output changes the instructions, not only the code; and each periodic review also lists the guards and rules newer models no longer need, and proposes which to prune. Pruning a rule is a weakening, so fable reviews it first (DEC-529). Source: docs/evidence/loop-engineering-2026-12-15.md § 1.
- 2026-12-31a (claude-code/opus-5.6): 1d1d569: CE-303, CE-350, CE-90, CE-404: the owner's three decisions written into the tasks (DEC-528..530)

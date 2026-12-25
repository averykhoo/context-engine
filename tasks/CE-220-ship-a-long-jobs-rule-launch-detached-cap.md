---
type: Task
id: CE-220
title: 'Ship a long-jobs rule: launch detached, cap workers, stop by process group, pin committed-output tools'
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-11-10b
created: 2026-11-10
moved: 2026-12-25a
updated: 2026-12-25a
status: deprecated
closed: 2026-12-25a
---

Ship a rule for long-running jobs in the kit (adhoc's layer-2 note, pasted by the owner 2026-11-10; audit: .scratch/adhoc-feedback-2026-11-10/audit.md items 7 and 8).

- Launch a long job detached, as one script. Never background an `&&` chain.
- Cap its workers when it is launched.
- Stop it by process group, and check with `ps` that it is gone. In adhoc, neither `ulimit -u` nor `taskkill /T` stopped Git Bash workers (its AD-52; the ulimit half here is DEC-131, docs/evidence/ulimit-gitbash-2026-11-01.md).
- A detached or login shell can resolve a different tool on PATH. In adhoc, `bash -l` picked up pixi's pdftotext, which would have silently rewritten committed text (its AD-75). Pin, by path or version, every tool whose output is committed, and record which one ran.

Changes: kit/docs/runbooks/fan-out.md (a "Long jobs" part under Watchers; the docs/runbooks copy stays byte-equal, LF), and FRAMEWORK §6.6 in place. CE-110 holds the owner's global-file half; this item is the half that ships.

## Log

- 2026-12-11b (claude-code/sonnet-5.5): feedback 2026-12-11b (intervals, '2026-12-07: the harness stops a background command after 2 hours'): the harness stops a background command at the 7200000 ms cap; a CORE-MATH run was lost and the CI watcher stopped before its verdict. What worked: detach, then a re-armed bounded waiter. Owner words US-33 (2-hour background cap). 0.7: fan-out.md Long gates only.
- 2026-12-24b (claude-code/sonnet-5.6): The audit this item cites (adhoc-feedback-2026-11-10, audit.md, items 7 and 8) is in the scratch folder of the owner's PC only; it was not rescued and no tracked copy exists. The points it raised are the ones listed in this item's body.
- 2026-12-25a (claude-code/sonnet-5.6): Built in 2044c117 (DEC-505; AC-257). fan-out.md was trimmed to its caps: the trailer-paragraph rule, never git stash, how the gate runs in a worktree (now a pointer to gate.md), the placeholder-id example, the line on workflow agents persisting, and parts of the stale-base and last-escalation lines; two trims to check are in CE-385. The process-group stop was tried on Linux only, not Git Bash.
- 2026-12-25a (claude-code/opus-5.6): closed: fan-out.md covers long jobs and the 2-hour background cap (2044c117)

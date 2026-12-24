LIVING. One part of [manual-mode.md](../manual-mode.md), generated from this directory: edit here, never there. Read [common.md](common.md) and [about-decision.md](about-decision.md) first.

### context-engine decision unlink

`decision unlink <id> <target>` removes one entry from a decision's `tasks`, the link added by
mistake. `<target>` need not name a record. Refuse, and write nothing, when:
- the id names no decision;
- `<target>` is not in its `tasks` (an alias counts as the record it names): a link in another
  field is not removed by this operation;
- it is the only entry of `tasks`, or the only one that is a closed board item, and the decision is
  an agent's call marked BUILT, which rests on a closed task: link the task that built it first.

Re-read the file, then take the entry out of `tasks`, and the key with it when it was the last.
The body and `body_sha` do not change. Log one `unlink` line with fields `["tasks"]`.

**Why:** `tasks` names the work that carried a decision out, and a wrong entry also blocks
`decision accept --built`; a hand edit would leave no op-log line.

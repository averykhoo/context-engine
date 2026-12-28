LIVING. One part of [manual-mode.md](../manual-mode.md), generated from this directory: edit here, never there. Read [common.md](common.md) and [about-decision.md](about-decision.md) first.

### context-engine decision unlink

`decision unlink <id> <target>` removes one entry from a decision's `tasks`, the link added by
mistake (`<target>` need not name a record), or one `code:` link of a REJECTED decision whose code
is gone. Refuse, and write nothing, when:
- the id names no decision;
- `<target>` is in neither its `tasks` (an alias counts as the record it names) nor its `code`: a
  link in another field is not removed by this operation;
- it is a `code:` link and the decision is not REJECTED: move the link with § context-engine decision
  relink, or supersede the decision where what the code did is gone (a SUPERSEDED decision's links
  are history, and G-T3 does not check them);
- it is a `code:` link that still names code, as § context-engine decision link checks it: code that a
  rejected decision asked for still stands, so remove the code first or keep the link;
- it is the only entry of `tasks`, or the only one that is a closed board item, and the decision is
  an agent's call marked BUILT, which rests on a closed task: link the task that built it first.

Re-read the file, then take the entry out of its field, and the key with it when it was the last.
The body and `body_sha` do not change. Log one `unlink` line with fields `["tasks"]`, or `["code"]`.
**Unlink code only where it was removed, not moved**: the check sees a dead link, not where the code went.

**Why:** `tasks` names the work that carried a decision out, and a wrong entry also blocks
`decision accept --built`; a hand edit would leave no op-log line. A rejected decision has no
successor to carry its dead `code:` link, so without this G-T3 stays red on it.

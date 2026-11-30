# Fable on "close before push" (US-25), 2026-11-30

FROZEN: Fable's review of the US-25 proposal as of 2026-11-30, session 2026-11-30a; the follow-up is CE-267.

**Verdict: adopt with changes.** The ordering (close, then Linux gate, then one push of HEAD) is right. The engine change is wrong in one place: the close must not *assert* a push it has not made yet. Derive the push from git, as orient already does, and record only the verdict.

## Objections and failure modes

1. **The close cannot know its own push.** The close commits, *then* the Linux gate runs, *then* the owner's push happens, if it happens. A `session close --carries-push` flag written before any of that is a claim, not a receipt. Two ways it lies: the Linux gate goes red after the close (rule: push only on green), or the owner withdraws. A closed session is never reopened, so the lie stands in an append-only ledger. The existing `pushed:` receipt is honest because it names a hash that already exists (`working.py::_pushed_receipt` refuses anything else). Keep that property.

2. **The flow trips orient's own detector.** `working.py` (the `Upstream` part) attributes a push to a session by time window; a push made minutes after the close falls outside every window and orient prints "came while no session was open: tell the owner". Under this flow *every* push does that. The fix is cheap and needs no flag: the pushed tip *is* a close commit whose last paragraph has `Session: <key>`; attribute the push to that key when the commit's trailer names a closed session. Fall back to the window check for pushes of other commits.

3. **Red after close.** Fine, but it is `session start --follows <key>` (fixes what the closed one left), not `--continues` (same conversation, more work). Orient's "verdict owed" line should say which.

4. **Concurrent sessions.** `git push` of HEAD carries the other session's commits too; that is true today and not made worse. The owed verdict must be keyed on the sha, never the session, since the reporting session is a different one by construction.

5. **The tail never fully closes.** Recording the verdict is itself a record write and a commit, so one unpushed commit remains until the next push. Accept it (one small record is a far better tail than a whole close), but do not add a separate op: let the verdict be a close receipt (`--ci "<sha>: green|red, <run>"`) mirroring `--pushed`, so it rides the next close's commit. For the records site: the pushed close means the site shows a closed ledger, which is the point; the verdict reaches it one push later.

## Simpler alternative (recommended)

No new flag, no new op. Three pieces, all reusing what exists:

- Orient: "CI verdict owed for `<sha>`" whenever the reflog's last push has no close receipt naming it (same lookup as `_push_recorded_by`), with `--follows`/`--continues` guidance.
- `session close --ci "<sha>: <verdict>"`: a receipt validated like `pushed:`.
- Attribute a push to the session whose close commit it is (trailer), closing the "no session open" false alarm.

Procedure text: in § Push and CI, step 0 becomes "run § Clean close first; the push is of the close commit"; the digest says "push requested; CI verdict owed", never "pushed".

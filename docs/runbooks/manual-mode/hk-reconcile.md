LIVING. One part of [manual-mode.md](../manual-mode.md), generated from this directory: edit here, never there. Read [common.md](common.md) and [about-hk.md](about-hk.md) first.

### context-engine hk reconcile

`context-engine hk reconcile [<sha> ...] [--text "<what changed>"]` (MCP `hk_reconcile`). With no
hash it takes every commit orient lists as foreign: this session's range and those of the newest
five abandoned sessions. With hashes (7 to 40 hex) it takes just those, and refuses one that is not
owed. `--text` needs exactly one commit; it may cite no id that has no record.

By hand: find the commits (`procedures.md` § Reconciling foreign commits, first row). Mint the next
key as § context-engine session start does, and insert at the top of the ledger:

```
## <key> · kind: foreign

- **commits:** <short sha> <author>: `<subject>`; <short sha> <author>: `<subject>`
- **reconciled by:** <your key>
```

A subject goes between backticks, a backtick inside it written as `'`, since it may hold another
repo's ids; your own words about what changed replace the backticked subject, without backticks.
Then log `hk.reconcile` for the new key, mechanical. With nothing owed, write nothing. It is not a
commit milestone: it goes with the next commit.

**Why:** the ledger has an entry for every change to the repo, so a human's work is visible to the
next session, and a commit an entry names is not listed again. What the commits made stale, and any
intent they state, stay a judgement: a task, a comment or a record of your own.

LIVING. One part of [manual-mode.md](../manual-mode.md), generated from this directory: edit here, never there. Read [common.md](common.md) and [about-decision.md](about-decision.md) first.

### context-engine decision supersede

`<new>` replaces `<old>`. Both must be decisions; `<new>` must not be SUPERSEDED or REJECTED
itself, and must not already supersede `<old>`. `<new>` must not be DEFERRED unless `<old>` is DEFERRED or REJECTED
(this is how an owner's yes to a DEFERRED decision is recorded: a new decision that supersedes it). Refuse when `<old>` is already superseded by another
decision (OKF v0.3 `superseded_by` names one replacement): the remedy is to supersede that one
instead, or link with `decision link <new> <old> --rel relaxes`. Refuse when `<old>` is the owner's own
decision (`actor: owner` or `human:<id>`, no `ruled_by`) and `<new>` is neither the owner's own nor a ruling on their
delegation (`ruled_by`, with their delegating words above `## Ruling`): record the owner's newer words and supersede
with that, or leave `<old>` standing. Refuse when `<old>` is newer than `<new>` (a higher id number: the arguments look swapped); the remedy names the swapped order, and a supersede already made is undone by the general rollback, not a new operation. Re-read both files, then in one change:
on `<old>` set `decision_status: SUPERSEDED`, `status: deprecated` and `superseded_by` to `<new>`'s
file name (its path relative to `<old>`'s directory); on `<new>` add `<old>` to `supersedes`. Log one `supersede` line per file.
Then search the open board items for `<old>` (title, brief and body above `## Log`, outside inline
code and fences) and re-read each that cites it.

**Why:** an agent's call must not stop the owner's own words counting. A link written in one direction only is a half-truth, and the engine writes both under
one lock. `status: deprecated` is OKF's word for "kept for history, no longer current" (§9.3).

Lint (G-D3) reads `superseded_by` as that path: a bare file name (no `/`, `..` or scheme) of a file
beside the record whose own `id` is the id its name leads with, and the mirror and cycle checks run on
that id. A file name with another id inside, or none, is red, and so is the old list of
ids since framework 0.7 (§ context-engine record migrate rewrites it).

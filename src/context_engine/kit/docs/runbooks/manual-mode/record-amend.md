LIVING. One part of [manual-mode.md](../manual-mode.md), generated from this directory: edit here, never there. Read [common.md](common.md) first.

### context-engine record amend

Where the repo keeps owner words apart (`[guards] words`), stop if `<id>` is a record of the words kind: a later message is a new record (§ context-engine record new), and its id goes in `words:` of the story it bears on; a slip in one is § context-engine record correct.

The only body change an append-only record takes (the engine takes the text as an argument, or
written to a file and passed with `--file`). If the record is stamped, its hash must match
first. If there is no `## Amendments` heading, add one at the end. Then append a blank line and
`- **<key> (<actor>):** <first line>`, with further lines indented two spaces (blank lines stay
blank). Stop first, as § context-engine record new step 2 does, if the entry, read as it will
stand, cites an id no record has: its first line follows the `- **<key> (<actor>):**` prefix, so
a `>` or a fence opened there hides nothing, and its other lines are indented, so a `## ` line
there is no heading.

**The line's hash:** every `amend` op line ends with `"sha"`, the hash of the entry's text: everything after the
header `- **<key> (<actor>):** ` (the `--speaker` lead or `see` pointer included), its indented and blank lines as
they stand, trailing blank lines dropped, one final newline, hashed as § The two hashes does (no other trimming).
Lint (G-D10) fails a record with no entry of that session, actor and hash, so an edited or removed amendment is red;
a change is a new amendment. A line with no `sha` is not checked. On an agent's decision, an entry whose header actor
is `owner` or `human:<id>` also needs its `amend` op line, or lint fails it. Not bound: entries `record retire`,
`record confirm` and `decision import` write, lines logged without a `sha`, and a forged op line.

After amending a decision (`--speaker` and `--see` too), search the open board items for its id
(title, brief and body above `## Log`, outside inline code and fences) and re-read each that cites
it. Nothing is refused: an amendment often leaves a brief right.

**Why:** owner intent changes by addition, so the original words and every change stay readable
in order, and the hash above the heading still holds.

**With `--speaker owner` (or `human:<id>`):** the text is that person's words,
verbatim; refuse any other speaker (an agent never claims the owner), and refuse text that already
opens with the lead below. The header stays `- **<key> (<your actor>):**`, since the recorder is the
true provenance, and the first line opens with `owner's words (by owner): ` (or `(by human:<id>)`)
before the words. Add `"speaker": "owner"` to the `amend` op line (after `mechanical`). A decision's
`decision accept --owners` then skips the entry as op-owned, lint (G-D10) fails an entry with that
lead and no `amend` op line of the same id, session, actor and speaker, and the session close
summary must quote the words (the close adds a `spoken: <N>: <ids>` receipt).

`--msg <id>` (or `<id>#<n>`, a quote) takes the words from a screened message of the owner's (§ context-engine msg screen) in place of `--file`; by hand, copy the words.

**Why:** an amendment's header actor is whoever recorded it, always the agent, so owner words in
one were indistinguishable from an agent's call and held back the owner's acceptance; the lead,
backed by an op line, tells them apart without rewriting who recorded it, and the digest shows the
owner every claim made in their name.

**With `--see <id>` and no text:** an agent's call is never an amendment to an owner's own decision (a
decision whose `actor` is `owner` or `human:<id>` and that names no `ruled_by`). Refuse an amendment
there unless your actor is the owner's, or `--speaker` is given. The call is its own decision, with
`refs` naming the owner's. Then the pointer: refuse unless the named decision exists and its `refs`
include this record, refuse any text or `--speaker` with it, and write only the line
`- **<key> (<your actor>):** see <id> (a call recorded as its own decision)`. Add `"see": "<id>"` to the
`amend` op line (after `mechanical`). `decision accept --owners` skips the entry as op-owned, and lint (G-D10)
fails an entry of that shape with no `amend` op line of the same id, session, actor and `see`, or with any
indented line under it (a pointer carries no text). Lint also fails any other amendment on an owner's own
decision that has no `amend` op line of the same id, session and actor (each op line backs one entry), whatever
its header says; a `corrected:` or `imported heading note:` lead counts as the op's only with its `correct` or
`import` op line of the same id, session and actor, one per entry (an `import` line only where it says
`"note": true`; one with no `note` key, written before the engine wrote it, still counts, so an older import does
not go red at an upgrade), and the `--owners` hold-back and `decision show` count one without as hand-written. It also fails any agent one whose op line is dated on or
after the date in force (the date is the op line's, never the header's): `[guards] agent_amend_from` in
`context.toml`, else the engine's cutoff (`decisions.AGENT_AMEND_REFUSED_FROM`, 2026-12-09). Entries logged before it
stay as they are. A repo whose older engine allowed such amendments sets the key to the day the new engine takes over
there; a day before the engine's cutoff is refused, and one after today is red with the cutoff applying meanwhile.

**Why:** the owner's decision stays the owner's words alone, an agent's call is reviewed as the decision it
is, and the pointer lets a reader of the owner's decision find it without any agent text in it.

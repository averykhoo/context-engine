LIVING. One part of [manual-mode.md](../manual-mode.md), generated from this directory: edit here, never there. Read [common.md](common.md) first.

### context-engine record retire

Retire a story (the kind `[guards] stories` names): the owner withdrew it, or it was recorded
again to replace a broken record (the wrong goal, actor or status when it was created: lint G-I1 and G-I2
name this step). `record retire <id> --by <who> --why "<words>" [--superseded-by <new id>]`.
1. Say whose call it is. `--by owner` (or `human:<id>`): the owner withdrew it, and `--why` is
   their words, verbatim (or written to a file and passed with `--file`). `--by agent`: allowed
   only with `--superseded-by`, which names the replacement story (a new record with the same
   words, made by § context-engine record new, with the story's body as it is and the right fields; redo a `corrected:` insertion with § context-engine
   record correct); `--why` says what was wrong. An agent never withdraws owner intent on its
   own: stop, and ask the owner.
2. Check before any change. The story's hash must match (as § context-engine record amend). A
   successor must be a story, not the same one, and not retired; for `--by agent`, its words as
   typed must be the story's: the body hash of both (§ The two hashes, corrections undone) is
   the same. A story that an earlier `retire` line of the op log retired is final, even if a hand
   edit has since undone it: stop; restore it from git, and to bring its intent back, record a
   new story. A story already `retired` with no such line was retired by hand: retire it here,
   so who and why are recorded. Stop as § context-engine record amend does if step 3's amendment
   cites an id no record has.
3. On the successor: add the story to `supersedes` (a list; a new key goes last). On the story:
   set `story_status: retired`, set `status: deprecated`, and with a successor add it to
   `superseded_by` (a path: the successor's file name, in the same directory; OKF v0.3 §6), each new key going last in that order. Then append an amendment
   as in § context-engine record amend, with the text `retired (by <who>): <why>`, or
   `retired (by <who>; superseded by <new id>): <why>`.
4. Log one `retire` line for the successor, then one for the story (table above), and commit
   them together. The successor goes first because its change is safe to repeat: if the story's
   write fails, the step can be run again.
5. With a successor, the criteria that came from the story still name it in their `from` cells,
   and lint G-T1 says a `live` successor has none: add the successor's id to those cells. A
   successor that is an agent's reconstruction is created `unconfirmed` (§ context-engine record
   new), so a confirmation of the story does not carry over: it waits for § context-engine record
   confirm, and G-T1 does not read it until then.

**Where the repo keeps owner words apart** (`[guards] words`, stories `replaced`): the story has no hash and no
amendments, so step 2's hash and words-as-typed checks do not apply, and the reason goes on a dated line under
`## Log` (`- <session> (<actor>): retired (by <who>): <why>`, appended as a task's log is), not under `## Amendments`.
`--by owner`: stop unless `--why` opens with the id of at least one record holding the owner's withdrawing words, then a
colon (several ids may stand before it; an id after it is not taken, since it may be words that still hold; a words record whose
`status` is unset or `stable`, or the owner's own decision that stands, e.g. `--why "SAID-n: never mind that one"`) that
the story's `words` does not list yet: its own words do not withdraw it. Of the ids before the colon, add those that name
such a record to the story's `words`, and leave out the rest; say which you took and which you ignored. From then on
no words record among them, old or new, is a source for a call or a new story, unless a story that is neither `retired`
nor `invented` cites them (§ context-engine ask decide, step 4). So where the same message asks for something else,
record that story, citing the message, before this retire. If the retire already ran, or the new instruction became only a
task, add the message's id by hand to `words` of a standing story that asks for it (`context-engine commit <path>`): it
counts again, and a new story may then cite it. `--by agent`: stop if the successor has `invented`, or its `words` lack
any id in the story's `words`: owner words never stop counting on an agent's call. The story's `retire` line also
carries `words` and `kept` (§ The op log line): its `words` as they now stand, and which standing stories still cite each.
Lint compares later hand edits with them; a line without them blames no edit.

**Why:** a story is the owner's words, so retiring one is owner intent, as recording it is: who
decided and why are kept with the story, under its amendments, and the op log line is what lint
reads. G-I2 fails a story marked retired that no logged `retire` retired (a hand edit of
`story_status`), and a story that a logged `retire` retired but that is no longer `retired` with
`status: deprecated`: a retirement is never undone, so the history stays readable. Where owner words are kept apart, it
also fails a hand edit that stops them counting: a `status` other than `stable` or a `ruled_by` on a words record, an id added to a
retired story's `words`, and a story (an agent's successor, say) that kept words counting when another was retired but has
since dropped them, been marked `invented` or lost its file, while no other standing story cites them. It does not see an id added just
before the retirement, nor an edit older than the latest retirement to list the words (its red clears then), nor words brought back by hand after it and dropped again, nor a deleted words record that no standing story cites. An agent's
retirement needs the story's own
words on the successor, so it moves a record and never drops owner intent. `status: deprecated`
is OKF's word for "kept for history, no longer current" (FRAMEWORK §9.3); a retired story
serves no goal (G-I1) and needs no criterion (G-T1).

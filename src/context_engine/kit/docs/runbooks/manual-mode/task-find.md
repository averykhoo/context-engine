LIVING. One part of [manual-mode.md](../manual-mode.md), generated from this directory: edit here, never there. Read [common.md](common.md) first.

### context-engine task find

`task find "<words>" [--head N]` lists the board items of every board kind, open and closed, most
like the words, best first: 10 by default, `--head 0` for all. One line each: the score, the id, the
tier, the title, then `  (closed <key>)` on a closed one. The score is shared wording over title,
brief and body (TF-IDF cosine, the `## Log` and record ids left out). No word in common prints
`no matching items`. A last line names any item that does not parse, which is not compared.

By hand: search the board directory, open and closed, for the two or three rarest words, and read
the titles of the files that match.

**Why:** look before filing, since one task filed twice splits its comments. The ranking finds more
than `task new`'s refusal does. A low score never means there is no duplicate.

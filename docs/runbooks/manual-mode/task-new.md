LIVING. One part of [manual-mode.md](../manual-mode.md), generated from this directory: edit here, never there. Read [common.md](common.md) first.

### context-engine task new

1. Pick the kind: task (`<prefix>-n`, `PRJ-n` say) or question (`ASK-n`; prefer `context-engine ask new`).
2. The brief is at most 120 characters. Every named dep must exist. The tier's cap must have room
   (NOW 1, counting open items of both kinds; NEXT 5, counting open questions apart from the other
   items, 5 of each). Otherwise, demote something first
   (`task promote <id> LATER`). The body may cite no record id or `<id> § <heading>` that lint G-D3
   would fail, or ids run together (outside the `## Log`, a blockquote and inline code); another repo's id goes in backticks.
   Where `[guards] links` lists the board's directory, nor a backticked `path::Name` that lint G-D3
   would fail (outside the `## Log` and fenced code); put ` (new)` after one the item will create.
3. Where `[working] dup_threshold` is above 0, look for the same item first: search the board
   directory, open and closed, for the two or three rarest words of the title and body, and read
   what matches. If one is the same task, file nothing and comment on it (reopen a closed one). For
   near matches that are other tasks, open the new item's `## Log` with `compared with <ids>
   (--not-dup): not a duplicate`, as a dated log line. Nobody computes the score by hand. An item
   that does not parse never blocks filing: the engine's reply names it as not compared.
4. Id: the highest number in the series + 1. Count file names *and* `id:` keys, open and closed, and skip every id an op log `new` or `import` line holds, its file gone or not (an id is never reused).
   Never reuse a number, and skip every id an `id.reserve` line of the op log holds. An id this
   session reserved is written with `--id` (§ context-engine id reserve). An item imported from a
   repo's own board keeps its number when it has one (`--id ASK-8` for an imported `Q8`), if no
   file and no `new` or `import` line of the op log ever had that id and no other session
   reserved it; it is written as the engine writes ids (no leading zeros).
5. File: `tasks/<id>-<slug>.md`. Slug: lowercase the title; replace each run of characters other
   than ASCII `a-z` and `0-9` (accented letters included) with `-`; strip `-` from both ends. If
   it is over 48 characters, take the first 48 and drop everything from the last `-` on, even a
   whole word. An empty slug gives `tasks/<id>.md`. The slug never changes afterwards.
6. Frontmatter, in order: `type`, `id`, `title`, `brief` (if any), `pri` (default LATER),
   `state: open`, `deps: [...]`, `goals: [GOAL-n, ...]` (for a task where `[guards] task_goals` names
   the kind: at least one goal of the charter, spelled as the charter spells it), `source: session <key>`,
   `created: <today>`, `moved: <key>`, `updated: <key>`, then `labels: [...]` when it has labels:
   each stripped, lowercased and listed once, one word of `a-z`, `0-9`, `_` and `-` opening with a
   letter or digit. `bug` says that what exists does something wrong; `epic` lets a blocked item
   into NEXT or NOW. Body, unless you write your own:

   ```
   <title>.

   ## Traps

   - none yet

   ## Read first

   - none yet

   ## Log
   ```

`--msg <id>` (or `<id>#<n>`, a quote) copies a screened message of the owner's (§ context-engine msg screen), each line quoted with `> `, under
a `## Owner words` section above `## Log`; by hand, copy the words there.

**Why:** one file per item, with no renames, so every reference keeps working. The caps keep the
board a ranking, not a pile (G-W5). The brief is a constraint, not a summary (FRAMEWORK §5.2). One
task filed twice splits its comments and is built twice.

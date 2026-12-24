LIVING. One part of [manual-mode.md](../manual-mode.md), generated from this directory: edit here, never there. Read [common.md](common.md) first.

### context-engine task comment

Append to `## Log` (create the heading at the end if missing) one line
`- <key> (<actor>): <text>`, with further lines indented two spaces (a blank line becomes two
spaces). The section is written as heading, blank line, entries. Never edit an earlier log line.
Stop first, unless `[guards] off` names G-D3, if the text, outside inline code, fenced code,
blockquotes and `*HISTORY —*` lines, cites an id of a configured series that no record or alias has
(one this session reserved passes), or runs ids together (`PRJ-1PRJ-2`). A mechanical comment, such
as one quoting commit subjects in housekeeping, is not checked. A `path::Name` is not checked
either: lint does not read a board item's Log.

**Why:** the log is the item's history in place. Being only ever appended to keeps it trustworthy.

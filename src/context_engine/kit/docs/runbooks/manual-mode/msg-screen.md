LIVING. One part of [manual-mode.md](../manual-mode.md), generated from this directory: edit here, never there. Read [common.md](common.md) first.

### context-engine msg screen

`context-engine msg screen <id> [--omit "<label>: <exact text>"]... [--quote "<exact text>"]...` (MCP `msg_screen`) says
what must be left out of one of the owner's messages before it is recorded. No message is taken by id without it.

- `--omit`: a private detail, exactly as it stands in the message; every place it stands is left out, and a record shows
  `[left out: <label>]` there. The label is `name`, `contact`, `key`, `link`, `path` or `other`.
- `--quote`: a passage worth recording alone, exactly as it stands; it is then `<id>#<n>`.
- With neither: you read it and nothing in it is private. Several ids go in one call.

Screening again only adds: a quote keeps its number and no omission is dropped. Refused, writing nothing: text that is not
in the message character for character, an unknown label, an omission over the edge of a quote (give the part inside and the
part outside as two), and a message with pasted or editor text or with no text. It writes positions and labels, never
text, to `messages.jsonl` in the lockfile's untracked directory, and no op log line. An omission too many is mended by
recording that message by hand.

When a message is taken (`--msg` on `record new`, `record amend`, `ask answer` or `task new`), the engine also refuses
while what it would record holds what looks like a key, a password or a mail address, naming the kind and the place; leave
the whole of it out, or, when it is not private, pass the words with `--file`. It knows the usual key prefixes and a
named value that holds a digit, so a password with no digit passes; and it knows no names, links or addresses of other
kinds: those are the reader's to find. The record drops blank lines at the message's ends.

By hand: copy the message to a file with a file tool, put `[left out: <label>]` where a private detail stands, change
nothing else, reread it as a stranger would, and pass it with `--file`.

**Why:** records may be public and a pushed one cannot be called back. A cheap agent misses things, so the session reads
after it, and the mechanical check comes last.

LIVING. One part of [manual-mode.md](../manual-mode.md), generated from this directory: edit here, never there. Read [common.md](common.md) first.

### context-engine msg list

`context-engine msg list` (MCP `msg_list`; give it your session key) lists the owner's messages in this session's own
conversation that are neither recorded whole nor settled, oldest first: id, time, length, opening words, flags, and the
quotes tagged in it (`#1`, `#2`). It reads Claude Code's own transcript each time and keeps no copy. Read from it: a
line or a queued command it marks as sent by a person, since the conversation's last close (with none recorded, since the
last close before the session opened). Not listed: background notices, other sessions' messages, hook output, slash
commands and what was typed after one, answers given in a question dialog, a subagent's prompt.

- `msg list <id>` shows one whole, as a record would hold it, and `msg list <id>#<n>` one quote, between a `--- message`
  and a `--- end of` line. Without the second line the reply was cut: run it in a shell.
- `msg list --unscreened` shows the messages nobody has screened, whole, as many as fit one reply (`[working]
  read_max_bytes`); `call again` says there are more. One too long for any reply is named, never cut.
- Flags: `not screened`; `n quotes taken`; `has pasted or editor text` (such a message is never taken by id: some of it is
  not the owner's; a short paste can arrive with no mark, so read before you record); `not typed` (dictated or prefilled).
- `owner messages not read: <why>` and `not all read: <why>` mean what they say; then work by hand. Why: `no-session-id`,
  `no-transcript`, `two-transcripts`, `unreadable` (or a broken row in `messages.jsonl` beside the lockfile), `off`
  (`[working] session_stats = false`), `no private directory` (the lockfile is at the root).

After a `/clear`, run it once in a shell with the session key: that adds the new transcript to those the session is
known by, and the MCP tool reads only those.

By hand: reread the owner's messages in the conversation since the last close, and note which are in no record yet.

**Why:** words nobody noticed exist only in a transcript that Claude Code deletes after a time (30 days unless set
otherwise), and a list by id saves an agent retyping them.

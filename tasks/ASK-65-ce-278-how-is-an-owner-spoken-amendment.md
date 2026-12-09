---
type: Question
id: ASK-65
title: "CE-278: how is an owner-spoken amendment recorded: agent header with an owner's-words lead, or owner header?"
pri: LATER
state: closed
deps: []
source: session 2026-12-09b
created: 2026-12-09
moved: 2026-12-09b
updated: 2026-12-09b
last_asked: 2026-12-09b
blocks: [CE-278, CE-286]
status: deprecated
closed: 2026-12-09b
answered: {on: 2026-12-09, session: 2026-12-09b, decision: DEC-420}
---

**Context:** CE-278 adds `record amend --speaker owner`, so words you speak can be added as an amendment to a decision. Today an amendment's header actor is always the agent that recorded it (DEC-377), so your words there read as the agent's. CE-286 (refusing agent amendments on your decisions) waits on this. It decides how your words are recorded, so it is yours (DEC-342 list A4).

**Options:**
1. The header keeps the recording agent, and the engine writes an `owner's words (by owner):` lead before your text; lint checks the lead.
2. The header actor reads `owner`; the recording agent is named only in the op log line.

**Recommendation:** 1, with the close digest listing every `--speaker owner` entry, so nothing recorded as yours goes unseen. It keeps who typed it apart from who said it.

## Log

- 2026-12-09b (claude-code/claude-opus-5-5): answered by the owner: DEC-420

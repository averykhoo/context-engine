---
type: Question
id: ASK-75
title: Should verbatim owner words be a separate record from user stories?
pri: NEXT
state: closed
deps: []
source: session 2026-12-22a
created: 2026-12-22
moved: 2026-12-22a
updated: 2026-12-22b
last_asked: 2026-12-22b
status: deprecated
closed: 2026-12-22b
answered: {on: 2026-12-22, session: 2026-12-22b, decision: DEC-462}
---

**Question:** Should verbatim owner words be a separate record from user stories?

**Context:** The owner, 2026-12-22, first message of session 2026-12-22a:

> Maybe we should segregate verbatim owner words from user stories

Today a story IS the owner's words: FRAMEWORK §3.2 has the body verbatim, append-only and hashed, and says the agent never rewrites the owner's prose into a template. So one record does two jobs: evidence of what was said, and the statement of what is wanted.

- Some stories are chat remarks, not requirements. US-26's whole body asks for a task and a second opinion; US-22's asks for help adding a task; US-34's is a sentence fragment. The usable statement is only in the title.
- The statement cannot be improved, because the body is frozen. A reader has to combine the words, their amendments and any `AGENT:` notes.
- The older stories (US-1 to US-9) already separate the two by hand, with `## Owner's words (verbatim)` and `## Notes`; later ones mostly do not.
- One message can hold a story, a decision and a task request, and the words are then split or repeated across those records.

**Why owner-only:** it changes what a story is in the framework, in every adopting repo, and reverses a stated rule of §3.2.

**Options:**

- A. Two records. A new append-only, hashed kind holds the owner's words as typed, with date and channel. A story becomes a short statement of the wanted behaviour, written by the agent, editable, and citing the words it came from. Applies to new intake only: existing stories and decisions stay as they are.
- B. One record, two parts. The story keeps the frozen words and gains an editable, agent-labelled statement section outside the hash. No new kind and no new ids, but words shared by several records are still repeated.
- C. No change. Only tighten intake, so that a request for a task stops becoming a story.

**Recommendation:** A, for new intake only, because the two parts have different authors and lifetimes: words never change, a statement should. One words record can also feed a story, a decision and a task without copies. The main risk is that the agent's paraphrase replaces the owner's meaning, so a story must cite its words, the engine must show the quote beside the statement, and the words win where they disagree. The cost is an extra write at intake and changes to §3.2, the intake runbook, record retire and confirm, and guards G-I1, G-I2 and G-T1. B is the cheaper fallback. Owner decisions keep their words in the body at first; moving them too is a later call.

**Blocks:** none

## Log

- 2026-12-22b (claude-code/opus-5.6): answered by the owner: DEC-462

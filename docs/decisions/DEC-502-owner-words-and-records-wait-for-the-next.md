---
type: Decision
id: DEC-502
title: Owner words and records wait for the next commit, and no commit deletes what nobody named
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-363, CE-343, CE-351]
refs: [DEC-481, DEC-36, DEC-460]
decided: 2026-12-25
session: 2026-12-24b
body_sha: sha256:c28f13190fb53c568b6dab544d173d644f110edd13008733db639591c9c44676
---

**Decision:** owner-word and record writes wait for a commit instead of each making one (the design of CE-363, CE-343 and CE-351).

- A waiting op line goes in with the session's next commit of any kind, at the end of a turn by the plugin's hook, with any engine write once the oldest has waited 30 minutes, or at `session start`; each other session's words are committed under its own key.
- A commit narrowed to paths or to its own call takes what its records cite, so it lints clean on a clean checkout.
- A file deleted by hand is never committed away: it is left out and named, with what needs it.
- Task closes and the other commits made at once take their own call's lines; the session's close and pause and `--sweep` take the whole lane.
- Engine commit subjects say what changed.

**Measured** by replaying six real days, each commit linted: 250 -> 199 commits (20%) with the end-of-turn hook, 186 without it. The plan's 29% was an estimate.

**Why:** DEC-481 (the owner's yes to batched record commits); it narrows DEC-36's owner-words milestone.

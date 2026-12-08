---
type: Question
id: ASK-63
title: Where do a release's tag push and install trial sit relative to the clean close?
pri: NEXT
state: closed
deps: []
source: session 2026-12-07a
created: 2026-12-07
moved: 2026-12-07a
updated: 2026-12-08c
last_asked: 2026-12-08c
status: deprecated
closed: 2026-12-08c
answered: {on: 2026-12-08, session: 2026-12-08c, decision: DEC-417}
---

Where do a release's tag push and its fresh-user install trial sit relative to the clean close?

**Context:** CE-267 put the close before every push the owner asks for (US-25), and release.md now orders a tag push as ask, close, gate, push, watch. A release also publishes, confirms the version is live and runs the install trial, which come after the push, so after the close. US-25 is silent on releases, and a release and a published tag are the owner's. The fable review of CE-267's wording (DEC-413) left this as NEEDS CONTEXT.

**Recommendation:** none (needs context): whether the owner wants a release's publish and install trial inside the session that closes (so the close records them) or in a following session, as a CI verdict is.

## Log

- 2026-12-07b (claude-code/claude-opus-5-5): fable brainstorm (owner asked, 2026-12-07b): docs/evidence/close-push-sequencing-fable-2026-12-07.md. Ranks A (release as own session) + B1 (push check keyed on code scope id, not sha; push_covering verified sha-only) + B5 (records-only push inherits the code's CI verdict) + B3 (rule: each check's key covers what it reads). Alternative G: staging ref ci/<session>. 7 open calls in its section 4.
- 2026-12-08a (claude-code/claude-opus-5-5): owner 2026-12-08a (US-25 amendment): the close is pushed eagerly because another PC may take the session for dead and abort or close it, a duplicate close; the next push may be days away. Rules out fable's option H (release close rides the next push). Note: session abandon --stale does this with no owner word after 3 closes or pauses elsewhere.
- 2026-12-08b (claude-code/claude-opus-5-5): fable 2026-12-08b (DEC-414 follow-up): still the owner's (A3 tag and release, A4 contract). Recommendation: option A, a release is its own session, and yes, it may push a tag while open, only on a commit older than the session, already on main and CI-green; never HEAD. Why not G: a CI config change, a tag public before its commit is on main, a session held open through CI. Cost: release.md and one contract sentence reworded. Evidence: docs/evidence/fable-rulings-ask63-2026-12-08.md
- 2026-12-08c (claude-code/claude-opus-5-5): answered by the owner: DEC-417

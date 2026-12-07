---
type: Question
id: ASK-63
title: Where do a release's tag push and install trial sit relative to the clean close?
pri: NEXT
state: open
deps: []
source: session 2026-12-07a
created: 2026-12-07
moved: 2026-12-07a
updated: 2026-12-07a
last_asked: 2026-12-07a
---

Where do a release's tag push and its fresh-user install trial sit relative to the clean close?

**Context:** CE-267 put the close before every push the owner asks for (US-25), and release.md now orders a tag push as ask, close, gate, push, watch. A release also publishes, confirms the version is live and runs the install trial, which come after the push, so after the close. US-25 is silent on releases, and a release and a published tag are the owner's. The fable review of CE-267's wording (DEC-413) left this as NEEDS CONTEXT.

**Recommendation:** none (needs context): whether the owner wants a release's publish and install trial inside the session that closes (so the close records them) or in a following session, as a CI verdict is.

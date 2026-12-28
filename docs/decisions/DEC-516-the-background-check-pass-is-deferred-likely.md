---
type: Decision
id: DEC-516
title: The background check pass is deferred, likely never; recording the owner's words becomes simpler or automatic
actor: owner
refs: []
decided: 2026-12-28
session: 2026-12-28a
decision_status: ACCEPTED
body_sha: sha256:d8938458abe612b1a912535ba716d51be931833bec4b9b70da1b8c33dc2cf4b8
tasks: [CE-397, CE-277, CE-395]
---

I guess it should be cheap to record what I say locally, so it can be recorded immediately, then that solves the possibility of things not being recorded so we really won't need this? Okay to close or defer to someday or likely never, at least for this defined job scope, and if it's not trivial to record human words let's make it simpler or automated to tag quotes and pull them out somewhere or put them into tasks?

## Amendments

- **2026-12-28a (claude-code/opus-5.6):** owner's words (by owner): Hmm maybe just use the transcript file? But you're right about the sanitization, can we get that done asap though? Maybe a haiku subagent with special instructions?

- **2026-12-28a (claude-code/opus-5.6):** owner's words (by owner): Which do you think is the better way to record user words? It might turn out that record when needed is the most efficient way in the end since less proactive work means less abortive work, even if it's by haiku that might save a bit

- **2026-12-28a (claude-code/opus-5.6):** owner's words (by owner): Okay let's just record when needed

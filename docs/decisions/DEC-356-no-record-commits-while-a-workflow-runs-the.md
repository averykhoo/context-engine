---
type: Decision
id: DEC-356
title: No record commits while a workflow runs; the commit message is written after the verifier passes
actor: owner
decided: 2026-11-26
session: 2026-11-26a
decision_status: ACCEPTED
body_sha: sha256:3fc0fddc15377152c46eb9bfd50d362486c23f36feaf27abcd480515c5346ff3
---

Owner, 2026-11-26 (session 2026-11-26a), in chat, answering the session's account of why the CE-253/CE-254 workflow (session 2026-11-25a, run wf_d9db9b98-34e) was expensive.

The session's three proposals, in its words (the session's, not the owner's):
1. "Trim the fixed 83k. It is paid on every call by every agent, so it's the biggest single lever."
2. "Stop causing my own failures. No record commits while a workflow is running, and write the commit message from the final diff after the verifier passes, not before."
3. "Narrow repeat verification. From round 2 on, check only the fix and re-run only the affected tests, not a full re-read plus a 20-minute gate."

The owner's reply, verbatim:

"Is the 83k not being read from cache?  If not then yes it sounds like we should prune it to the minimum that an agent needs, and stuff the rest into role specific context somehow? 

Okay to the 2nd point

And for the last one yes correct for unit tests but I assume integration tests have to be rerun? Like there might some tests that should be run when any code is changed? 

What should be in each agents startup context?"

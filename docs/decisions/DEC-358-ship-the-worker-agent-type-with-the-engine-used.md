---
type: Decision
id: DEC-358
title: Ship the worker agent type with the engine, used at every level of subagent, by a rule or a tool call, whichever costs fewer tokens
actor: owner
decided: 2026-11-26
session: 2026-11-26c
decision_status: ACCEPTED
body_sha: sha256:0eea650368103d58bdc3abb8f4b848fbfb90f99800e2fa6a55453b10f8fced95
---

Owner, 2026-11-26 (session 2026-11-26c), in chat, while the CE-259 build workflow (wf_0e1c049b-d7b) was pinning this repo's `.claude/agents/worker.md` type (every tool but the Remote Control bridge's; measured 81.0k -> 39.5k first-call tokens), verbatim:

"This probably also needs to be in the context engine init script or instructions and it needs to be something we can use across all repos right?"

The session's reply, in its words (the session's, not the owner's): ship the type with the engine, by its Claude Code plugin (`plugin/`) rather than an `init`-written copy per repo; the contract carries the rule to start every subagent as `worker`; the plugin form is untested. It offered: "The bigger saving needs the plugin carrier, which a later session can do unless you want it next."

The owner's next message, verbatim:

"It needs to be used for sub sub agents recursively too

Let's ship it with the engine yes, and make it a rule or tool call to start the subagent, whichever is easier or costs fewer tokens in the long run

I can restart this Claude cli when you're ready to test things

And yes let's go for the bigger saving after this"

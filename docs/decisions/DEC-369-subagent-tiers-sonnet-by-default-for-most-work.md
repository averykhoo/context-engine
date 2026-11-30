---
type: Decision
id: DEC-369
title: 'Subagent tiers: sonnet by default for most work, fable for decision making, haiku for babysitting'
actor: owner
decided: 2026-11-30
session: 2026-11-30c
decision_status: ACCEPTED
body_sha: sha256:883b6a32a662a4ebcc3ffaa4484d5a736644decaba9fd25bfa5a49f081ec108b
---

Btw we should try to use sonnet more, I saw in the stats you pulled recently that the vast majority of tokens are opus, I would expect sonnet to be capable of many of the tasks

Fair and count fable and haiku too. Fable should be reserved for decision making and haiku for any babysitting like task with minimal decision making

## Amendments

- **2026-11-30d (claude-code/claude-opus-5-5):** On CE-268's proposed mapping (agent asked: should verifiers drop to sonnet?):

  Hmm let's take a less risky move and make opus the verifier for now. Opus planning has not be a problem so far so we can continue that but it should escalate to fable if it's unsure. And get fables opinion on this whole thing too

- **2026-12-01a (claude-code/claude-opus-5-5):** On when to revisit "verifier opus for now" (agent asked for an exit criterion; Fable suggested sonnet shadow verifications and a disagreement rate):

  Okay we can randomly or targetedly run opus and sonnet verifiers, I feel like it depends on the verification process, if the planner wrote a script then maybe even haiku could do the job, but if it's an open ended task I would want opus to do it. But let's measure and not guess

  On the global CLAUDE.md "opus by default" subagent line:

  We can remove the opus by default line

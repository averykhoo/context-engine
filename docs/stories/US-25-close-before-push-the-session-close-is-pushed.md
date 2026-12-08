---
type: Story
id: US-25
title: 'Close before push: the session close is pushed with the work, and the CI verdict is owed to the next session'
actor: owner
story_status: live
goals: [G-3, G-7]
date: 2026-11-30
body_sha: sha256:6294832272b6fe77e34de9d563a33ba3f68d9d6b6f0ae1f59202a739e71aef80
---

btw i've noticed that in many repos, i'll say push and it'll happen during a session, but that means the session close is a new commit that's unpushed. maybe we should have a close and push command, or we should say to close before push? then again i suppose the ci watcher should happen during a session? any idea how to resolve this?

AGENT (2026-11-30a) proposed: when a push is asked for, run the clean close first so it is the last commit, its digest saying a CI verdict is owed; then the Linux gate, one push of HEAD with the close in it, and the watcher reporting in chat; the next session's orient lists "CI verdict owed for <sha>" until a session records it. The push itself stays out of the engine; `session close` only records that the close carries a push.

okay with the flow but get fables opinion too. and continue the gate and push

## Amendments

- **2026-11-30a (claude-code/claude-opus-5-5):** On the readers re-run before a push (an engine-written ledger line making the tests that read records stale, about 2 min):

  actually as long as it takes zero extra tokens running the extra check is fine, but ideally the agent shouldn't need to think about it before continuing to do stuff

- **2026-12-05a (claude-code/claude-opus-5-5):** Hmm I thought we were going to eagerly close and if ci has an issue we open a new session to fix it? I would rather have my pushes mostly complete since someone else pulling will other wonder why a task session is still open

- **2026-12-08a (claude-code/claude-opus-5-5):** On why the close is pushed eagerly (session 2026-12-08a, answering fable's open call on letting a release close ride the next push):

  okay so the reason for eagerly pushing the record is that a session on another pc may reasonably assume that an agent died and try to abort or close the session, which then introduces a duplicate close. at least this seems possible to me since the next push may not be for days if i swap to another pc

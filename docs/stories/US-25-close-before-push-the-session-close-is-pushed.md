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

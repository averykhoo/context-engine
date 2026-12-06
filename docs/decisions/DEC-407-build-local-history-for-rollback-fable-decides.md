---
type: Decision
id: DEC-407
title: Build local history for rollback; fable decides at rollback time what to keep or remove
actor: owner
decided: 2026-12-06
session: 2026-12-06g
decision_status: ACCEPTED
answers: ASK-59
body_sha: sha256:3ae5add00062fba5e99540de63b182c8cc9a1a33dc9e4f067f00aa5a0174bab8
---

Owner, answering ASK-59: *"Maybe get fable to help with the design of this, or decide if it should even be programmatic or if it should be more manual if it's too tricky. I like how jetbrains has local history for all files, and personally use that a lot to rollback without commits, but I'm not sure that's a good idea to replicate in this engine since it implies running a sort of parallel git and autocommit or managing a bunch of snapshots and deciding when to clear or not clear old stuff out. But if it's not too much effort it's probably the best way to handle it, since the agent can check which changes  it made in our own mini version control and that solves all the complexity with minimal effort needed to figure out which agent did what

How does the tool know which agent made the edit? Actually how do agents make edits? Is there a tool that's used that we can use to track edits? 

But I'm okay to build it, we can bring in fable to decide at the end what to keep or remove, it should be a really rare occurrence, so the token cost should amrotize to basically zero over the lifetime of the repo."*

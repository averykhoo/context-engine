---
type: Story
id: US-37
title: Stop agents filing duplicate tasks
actor: owner
story_status: live
goals: [G-2]
date: 2026-12-15
body_sha: sha256:dd4b06fef11b3c057bacd6f28eae81e05f52825b12d24877c32e729e1158771f
---

2026-12-15, first message:

> A couple times now the agent in some repo has filed a task without checking for duplicates, and has had to dedupe afterwards. I think we need some way to prevent that? Also what's the smallest useful embedding model?

2026-12-15, after the agent proposed a near-duplicate refusal in `task new` (title and brief, word overlap first, optional small embedding model later) and a `task find`:

> Shouldn't it cover task descriptions as well as titles? But yes make looking for dupes a task and let's just use tfidf or something like that for now

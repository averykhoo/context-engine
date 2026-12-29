---
type: Decision
id: DEC-518
title: 'Branch names start with the task id, and a branch is cleaned up when done: a strong recommendation'
actor: owner
decided: 2026-12-29
session: 2026-12-28a
decision_status: ACCEPTED
body_sha: sha256:35589f4e7f1d2c5266df3b8654e0dd51edd79b4d7d5ebb80235dec3861cdd553
---

btw can we make a new strong recommendation, branch names should always start with the task id, eg ce-123-some-other-info (or CE-123-something)

## Amendments

- **2026-12-28a (claude-code/opus-5.6):** owner's words (by owner): and always clean up the branch when done

- **2026-12-28a (claude-code/opus-5.6):** owner's words (by owner): can this be automated in the engine when an agent starts a task? or can they be told to do it whenever they open a session? or at least told not to reuse old branches

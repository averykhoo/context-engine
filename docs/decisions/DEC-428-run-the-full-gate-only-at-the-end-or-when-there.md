---
type: Decision
id: DEC-428
title: Run the full gate only at the end, or when there is so much change that tests alone do not inspire confidence; rely on tests for task completion; any adopter may do the same
actor: owner
decided: 2026-12-10
session: 2026-12-10b
decision_status: ACCEPTED
body_sha: sha256:532cfbbf8913f62ec908bba11b91f2a513cb7add1674d6af65fd305d6ddd4c9e
---

You can run the full push gate only at the end, or if you get to the point there's so much change that tests alone don't inspire confidence, and rely on tests for task completion otherwise. Also anyone using this context engine should be allowed to do that

## Amendments

- **2026-12-10b (claude-code/opus-5.5):** owner's words (by owner): I agree with the existence of a commit gate but 1 hour is a bit much

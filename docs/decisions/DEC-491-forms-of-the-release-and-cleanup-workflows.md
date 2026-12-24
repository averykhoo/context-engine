---
type: Decision
id: DEC-491
title: Forms of the release and cleanup workflows
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-365]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:f127fc0e6d46e1070d69beb864eeca9a8f7a7e05fddb8bbea75c263b1cc4e1f5
---

**Decision:** the release and cleanup workflows (CE-365, DEC-481) take these forms.

- The tag is `v<version>`, and a `.dev` version is refused: 0.7.0.dev0 needs a version bump before a release.
- The check runs in a read-only job. The job that writes waits on the `release` environment and pushes the tag with git alone, running no file of the repo. A missing environment, or one with no required reviewer, is a refusal.
- A commit whose workflow files differ from main's tip is refused: GitHub is reported, not proven, to refuse such a tag from a job's token. The tag by hand is the way round.
- Only `push` and `workflow_dispatch` runs count as green CI.
- The cleanup deletes a `ci/` branch only at the head it checked, and only when that head is on main.

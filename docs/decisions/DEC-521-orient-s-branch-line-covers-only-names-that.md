---
type: Decision
id: DEC-521
title: Orient's branch line covers only names that lead with a task id
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
decided: 2026-12-29
session: 2026-12-29a
body_sha: sha256:a405eed0d81c394935af38062dc6394b47a85e97b7918c2b42036b8157a8d78b
tasks: [CE-400]
---

CE-400 speaks only about branches whose name leads with a board id. A merged branch with no id (`fix-login`) gets no line: naming those too would nag on `develop` and release branches, or need a list of long-lived names. `session start` prints nothing; `session tasks` does, since that is where the task is named.

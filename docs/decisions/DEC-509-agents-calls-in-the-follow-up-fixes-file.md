---
type: Decision
id: DEC-509
title: "Agents' calls in the follow-up fixes: file permissions, odd commit text, and the issue layout"
actor: claude-code/opus-5.6
decided: 2026-12-26
session: 2026-12-25b
decision_status: PROVISIONAL
body_sha: sha256:cdff03b70daf305347ea381289bba5348483740a2481ae99575e49d7ca621ad1
---

Calls made while closing the batch's small gaps; all cheap to undo.

- A record write copies the replaced file's permissions on Linux and macOS only: on Windows the one bit there is read-only, and copying it would break the cleanup.
- Unprintable characters in a commit's subject or author, control bytes above all, become spaces where the engine prints or records them.
- When the workflow hook cannot read a script it stays silent and the workflow starts unchecked, as before; deep nesting no longer causes that.
- An engine issue has a fixed layout, three lines and four headings, the same in the steps an agent follows and in GitHub's template.

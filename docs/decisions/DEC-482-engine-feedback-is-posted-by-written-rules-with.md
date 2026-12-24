---
type: Decision
id: DEC-482
title: Engine feedback is posted by written rules, with no engine code
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-274]
decided: 2026-12-24
session: 2026-12-24b
body_sha: sha256:7d257c93221384f3fa6a853c22384f4ceba08cdcebcb66f523dff68dff85f309
---

**Decision:** posting, reading and closing engine feedback issues are agent steps in written rules (CE-274, DEC-479).

- No engine code changes; the orient hook makes no network call. The network steps are an agent's.
- The posting steps are a part of procedures § Housekeeping plus a reminder row in § Clean close, not a procedure of its own, which would need a skill and a FRAMEWORK subsection.
- This repo's steps for reading, filing and closing issues are in docs/feedback-issues.md, named by one CLAUDE.md line: docs/runbooks/ must equal the kit, so adopters would otherwise get them.
- An adopter's agents post without asking by default; the kit README says so before adoption and a CLAUDE.md line turns it off. The contract's "Who decides" rule and FRAMEWORK P8 carry the matching exception.
- A repo that cannot post keeps the same safe text as a task on its own board, which is committed and so outlives a cloud machine.
- An issue is new when no task or ledger line says `issue #<n>`; no GitHub label.
- The owner's issue is filed at LATER and ranked as usual; it is never owner words or approval, since agents post under that account. "Few" issues from others, triaged without asking, is five or fewer.
- An issue closes with its reason once the fix is on main with CI green; refusing another person's issue is the owner's call.
- The After-action review bullet left CLAUDE.md for room under its byte cap; FRAMEWORK §6.12 holds it.

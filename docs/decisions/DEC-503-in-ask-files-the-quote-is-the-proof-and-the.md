---
type: Decision
id: DEC-503
title: In ask-files the quote is the proof and the tool finds its line number
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-361]
refs: [DEC-476]
decided: 2026-12-25
session: 2026-12-25a
body_sha: sha256:16d2debfc3d86a5abe92e570be578bbc175288a518309f8c318f69b57d54cb89
---

**Decision:** in ask-files the verbatim quote is the proof, and the tool finds its line number itself (SAID-42 leaves this to the agent).

- A quote found once in the file it names is accepted, and the number shown is the one the tool found, whatever number the model gave.
- A quote found several times is accepted only where the model's number is at one of them; otherwise the place is dropped and named.
- A quote found nowhere, or too short to prove anything, is dropped as now.
- The trial's fixed pass rule is not changed while it runs. Its saved replies are scored a second time under this rule, at no model cost, and both scores are shown.

**Why:** a wrong number beside a right quote loses a good place for a clerical slip. The quote is what shows the text exists; a search gives its line and as much context as is wanted.

**Not solved by it:** a right quote still does not prove the model's sentence, or that no place was missed.

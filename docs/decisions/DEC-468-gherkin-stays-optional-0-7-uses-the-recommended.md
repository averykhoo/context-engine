---
type: Decision
id: DEC-468
title: Gherkin stays optional, 0.7 uses the recommended wording, push CE-339 on green CI, retire US-26 and merge US-33 after CE-349; the other repos are not upgraded or interrupted for now
actor: owner
refs: [DEC-460, DEC-463]
tasks: [CE-270, CE-330, CE-339, CE-349, CE-242]
decided: 2026-12-22
session: 2026-12-22d
decision_status: ACCEPTED
body_sha: sha256:2bcd774ddd8c007dd500ee3b6866a7c38668ac97b1c4e5b67b09ccfa25c09ab9
---

> Yes and okay to all but the other repos are busy and I don't want to interrupt them right now, and i think changing the engine under them might be disruptive

AGENT: context. The owner was answering this list, put in chat by the coordinator on 2026-12-22:

1. Gherkin (CE-270): keep it as an optional way to write acceptance criteria, mostly for apps, and not core, as the fable opinion says.
2. The 0.7 contract wording: go ahead with the recommended wording for the 14 open calls (2, 3, 5 to 9 and 11 to 18).
3. Permission to push once CE-339 is verified, on the condition that CI is green before `main` moves.
4. Upgrading the other repos to 0.7 once it is released. This is the item the "but" holds back.
5. After CE-349: retire US-26, which was really a task request, and merge US-33 into US-29.
6. A new milestone after 0.7.

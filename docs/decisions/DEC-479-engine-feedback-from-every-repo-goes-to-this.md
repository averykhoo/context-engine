---
type: Decision
id: DEC-479
title: "Engine feedback from every repo goes to this repo's GitHub issues: no PII, code details only from public repos; work starts by itself only on the owner's own issues"
actor: owner
refs: [US-28]
tasks: [CE-274]
decided: 2026-12-24
session: 2026-12-24b
decision_status: ACCEPTED
body_sha: sha256:8ae0ac7ec0039e09ddb3cc7c4ecc6cc4b91ea1232896b47e0fc67e8cc7228651
---

Hmm how sensitive would the examples be? In the end we want to add the examples as case studies into this repo and they get pushed right? Since we document the reason behind each rule? If it'll be public anyways then it can just go into the context engine issues and get handled there?

(next message)

I think a little context around the issue is probably fine but yes avoid pii and only mention code details if the repo is already public (no point sanitizing public code)

For sensitive or private repos you can ask but you can just use your discretion (or check w fable) and publish the bug with less detail if it's generic enough, then follow up with details later after asking if extra details would help? 

I think only automatically start work on issues from my account, like filing it as a task, but do bring up new issues and maybe triage them if they're aren't too many

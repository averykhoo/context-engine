---
type: Decision
id: DEC-532
title: "Every repo's required gate scope leaves records and prose out: a docs edit or a close needs lint alone"
actor: owner
decided: 2026-12-31
session: 2026-12-31c
decision_status: ACCEPTED
body_sha: sha256:e8be032d4f1376175c09027ca5677e8dafa33710cc45ba14460456b47257a20c
---

Question asked (agent, 2026-12-31): whether audio-workspace should exempt docs, task and record files from its engine gate's typecheck, keeping lint. It was the one repo whose `[gate] require` named a scope covering every file.

Owner, 2026-12-31, verbatim:

> 1 okay yes and make this a general recommendation for all repos using context engine, docs changes (or engine closes etc) shouldn't need to relint all code

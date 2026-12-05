---
type: Decision
id: DEC-381
title: Every rule, test and guard has a reason behind it, kept in its own kind's form; no unified store and no single check
actor: owner
decided: 2026-12-05
session: 2026-12-05c
decision_status: ACCEPTED
body_sha: sha256:0cf07ee937186faebd397769064ae0abca81dd02dab4a4abf8323d4ec039ba83
---

It seems like a good idea but I'm not sure it can be enforced by a check, since we have different patterns for how we store and link the reasoning or stores behind each thing, and it doesn't seem like we should be unifying them since they really are different

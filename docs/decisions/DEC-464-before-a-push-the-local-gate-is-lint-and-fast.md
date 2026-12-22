---
type: Decision
id: DEC-464
title: Before a push the local gate is lint and fast checks only; the whole gate runs in CI, since this repo is public with free runners (refs DEC-458)
actor: owner
refs: [DEC-458]
tasks: [CE-339]
decided: 2026-12-22
session: 2026-12-22c
decision_status: ACCEPTED
body_sha: sha256:bf9e71684e686b331fa7e0c06ee9a5fed40778ea0c04963388547db993b73bc5
---

we should still have a local gate before push but it'll be just lint and fast stuff, the full gate for this repo is online (because it's a public project with free runners). okay to push. meanwhile what needs me? whats ce349?

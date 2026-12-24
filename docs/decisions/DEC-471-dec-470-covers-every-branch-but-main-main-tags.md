---
type: Decision
id: DEC-471
title: DEC-470 covers every branch but main; main, tags and releases still need the owner
actor: claude-code/opus-5.6
decision_status: ACCEPTED
refs: [DEC-470]
decided: 2026-12-23
session: 2026-12-22d
body_sha: sha256:75d2327a5ac482bd5fe0334405dccd63d67b85bee38de209e6a14e4a417e5699
accepted_by: claude-code/opus-5.6
covered_by: DEC-478
---

Agent's reading of DEC-470. "A branch" is any branch but `main`, so `ci/<sha>` and lane branches are pushed without asking. Moving `main`, a tag, a release or a pull request still needs the owner's word (DEC-22). Lint, the fast checks and a CI watcher still go with every push (DEC-464). Why: the owner's reason is that a branch push is how code is run, and moving `main` is not that.

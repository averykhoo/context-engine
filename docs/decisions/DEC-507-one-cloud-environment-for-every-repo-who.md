---
type: Decision
id: DEC-507
title: 'One cloud environment for every repo: who installs the engine, and when set-up is offered'
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-387]
refs: [SAID-47]
decided: 2026-12-25
session: 2026-12-25b
body_sha: sha256:ea7a32809a4e8a91b44fb5507c752648042a8c7a13eb05beb7493f684adfbbb6
---

How the cloud environment serves every repo (SAID-47, CE-387):

- The set-up question is asked only in cloud sessions, once, when a session starts in a repo with no context.toml. A PC is never asked, nor is a resume, /clear or compaction.
- A no, or no answer, lasts for that session only: the engine is not used, nothing is written to the repo, and a later new session may ask again.
- The installer is the plugin's `scripts/cloud-setup`. The environment's setup script is a copy of it, which only saves time: a session started from a snapshot skips that script, so the SessionStart hook installs whatever is missing.
- Each repo runs the engine at the pin its CLAUDE.md names. Only a release tag or a hex commit id is accepted, and two different pins are refused. The repo gets nothing but an ignored pointer file.
- The engine's own repo is known by its origin URL, not its layout, since its script is run.
- A failure never stops the session: it is reported in one line.

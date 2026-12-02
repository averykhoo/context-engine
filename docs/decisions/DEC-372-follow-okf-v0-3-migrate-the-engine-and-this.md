---
type: Decision
id: DEC-372
title: 'Follow OKF v0.3: migrate the engine and this repo first, then the other repos'
actor: owner
decided: 2026-12-02
session: 2026-12-02a
decision_status: ACCEPTED
body_sha: sha256:8cab21cbaca71b64ebbf0cf7d0f756dbcfe8f870418c8103fedd6f8af2a20d6d
---

On OKF v0.3 (the spec moved to https://github.com/open-knowledge-format/open-knowledge-format/blob/main/SPEC.md; the agent had reported what changed since v0.2 and recommended keeping our list-of-ids `superseded_by` and offset-only `stale_after` as our own profile):

Hmm wouldn't it be better to follow the spec? We can run a one time migration maybe, and use a different key like superseded _by_ids, or maybe even prefix our own with ce_? Maybe can you get fables opinion on this, since we do want to be somewhat forward compatible and I'm not sure how to work around not knowing what okf might change in the future. How would an okf parser handle a key of a different type like this case?

And the dates too, my first thought is to follow the spec but I'm not sure what breakages or migrations that entails

On the other repos that use the engine (agent asked whether to read both shapes for one release and build a narrow superseded_by migration command):

how about migrations for the repos that use this engine

On the plan (Fable's: superseded_by as one relative path, a version pin and an OKF-defined-keys lint, okf_version in bundle-root index.md, no key prefixing, no migration of extension dates):

lets migrate this repo first and migrate the engine too, then we'll work on the other repos, but this as the current task

## Amendments

- **2026-12-02b (claude-code/claude-opus-5-5):** On migrating the other repos to OKF v0.3 after CE-269 (the closing digest had listed zanzibar 3, adhoc 4 and audio-workspace 3 superseded_by records plus index.md as still owed):

  Migrate all the other repos except adhoc which is busy

- **2026-12-02b (claude-code/claude-opus-5-5):** Following on, mid-turn, from "Migrate all the other repos except adhoc which is busy":

  Unless it being busy doesn't matter in which case migrate adhoc too

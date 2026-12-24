LIVING. One part of [manual-mode.md](../manual-mode.md), generated from this directory: edit here, never there. Read [common.md](common.md) first.

### context-engine upgrade

Say what moving this repo's engine pin to a newer engine will ask, and write nothing in the repo
(FRAMEWORK §8.0). The engine runs it from a clone of the new engine; by hand:
1. Clone the engine in full (not shallow) and check out the ref to move to. Read line 3 of its
   `src/context_engine/kit/contract.md` and say whether that framework version is a beta
   (`-beta`: the contract may still change) or frozen.
2. Find the pin: `commit_id` in `.context-engine/env/.../context_engine-*.dist-info/direct_url.json`;
   without one, the ref in the repo's install line or in its latest upgrade's ledger line.
3. In the clone's `docs/framework/RELEASE-NOTES.md`, for each `**Upgrade (at <sha>):**` run
   `git merge-base --is-ancestor <sha> <pin>` in the clone: exit 1 means the step is owed, 0 means
   the pin is past it, anything else is no answer (fetch the missing history). Read each owed step.
4. Copy the repo somewhere temporary (a git clone of it, plus its files on disk). There do kit
   README § 4, step 2: the new kit block, the new contract, the new runbooks and agent types
   (`.claude/agents/`), leaving a runbook or agent type that
   differs from the old kit's (the old kit is in the env's `context_engine/kit/`) for a merge by
   hand. Run the new engine's lint in the copy and keep its failures. Ignore one that names a file
   git ignores: the copy lacks it.
5. Look in `context.toml` for `[working] decision_index` (no longer read) and an empty `[gate] command`.
6. Delete the copy. Write nothing in the repo.

It runs from a clone, takes three lints (the repo as it is, the copy before the kit goes in, the
copy after), so allow minutes in a large repo, and it does not check the repo's gate, its own
scripts or prose the upgrade makes stale.

**Why:** some guards run only once the new kit block is in place, so a lint before the upgrade
understates what the upgrade asks, and a release-notes section's date misleads about which steps
are owed: ancestry of the pin says.

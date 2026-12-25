# tools/

One place for this repo's scripts (CE-279, US-29; DEC-192). Every `tools/*.py` is listed once in
the table below, **maintained** or **historical**; `tests/test_tools.py` fails on a script not
listed, a row with no script, or a script that hard-codes a session key.

- **maintained**: current at HEAD, and sessions re-use it. Fix it when it drifts. It reads
  `CE_SESSION` and `CE_ACTOR` from the environment and never writes a key into its source.
- **historical**: the sabotage script of one task, evidence of what that task's commit broke, its
  patterns pinned to the source as it stood at that commit. It is not refreshed and not re-run at
  a later HEAD (its rows go stale as the source moves: DEC-192's `sabotage_ce5.py`, five rows).
  To re-run one, check out that commit in a worktree (`git worktree add <dir> <sha>`) and run it
  there.
- A new per-task sabotage script is historical from the day it is written. A script sessions
  re-use is maintained and goes in this table as such.
- A wrapper around the gate is not needed: `context-engine gate run --push --detach` is the one
  command, and `gate wait <id>` waits for it (fan-out.md § Long gates).

| script | status | what it is |
|---|---|---|
| `check_decision_import.py` | maintained | checks a decision-import file before `decision import`; test: none |
| `cloud_setup.sh` | maintained | sets up this repo in a cloud session, from its clone; the plugin's `scripts/cloud-setup` runs it (CE-387); test: none |
| `count_context.py` | maintained | counts the bytes of the context a session loads; test: none |
| `ci_chunks.py` | maintained | the test files of CI chunk i of n (gate.yml, CE-339); weights in `ci_chunk_weights.json`; test: tests/test_ci.py |
| `ci_cleanup.py` | maintained | deletes origin's `ci/` branches already on main (ci-cleanup.yml, CE-365); test: tests/test_release_workflow.py |
| `linux_gate.py` | maintained | CI's gate job on a commit in a Linux container; the by-hand fallback when CI cannot run (CE-339: no longer declared as a push check); test: tests/test_ci.py |
| `release_check.py` | maintained | every check before a release is tagged (release.yml, CE-365); test: tests/test_release_workflow.py |
| `sabotage_ce1.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce113.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce126.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce14.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce15.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce150.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce165.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce18.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce185.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce195.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce2.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce21.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce225.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce23.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce24.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce25.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce253.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce26.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce269.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce269_step2.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce269_step3.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce28.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce3.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce309.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce324.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce33.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce38.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce42.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce45.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce49.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce5.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce55.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce67.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce68.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce77.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce78.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce8.py` | historical | the sabotage its task's commit ran; patterns pinned to that commit |
| `sabotage_ce279.py` | historical | the sabotage CE-279's commit ran, in a copy of the tree; patterns pinned to that commit |
| `sabotage_ce339.py` | historical | the sabotage CE-339's commits ran, in a copy of the tree; patterns pinned to those commits |
| `sabotage_ce349.py` | historical | the sabotage CE-349's commits ran, in a copy of the tree; patterns pinned to those commits |
| `migrate_story_words.py` | maintained | moves each owner story's body into a words record, under an unchanged hash, and rewrites the story as an agent's statement citing it (CE-349); a dry run unless `--apply`; reads statements from a TOML file; test: tests/test_migrate_story_words.py |
| `stitch_manual_mode.py` | maintained | stitches `docs/runbooks/manual-mode/` into `manual-mode.md` and mirrors both into the kit; `--check` writes nothing; test: tests/test_manual_mode.py |
| `token_days.py` | maintained | counts tokens per day, folder and model from this machine's Claude Code transcripts, as rows for a sheet (CE-380); reads only; test: tests/test_token_days.py |

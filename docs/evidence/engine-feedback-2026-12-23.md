# Engine feedback pick-up, 2026-12-23 (CE-193)

FROZEN 2026-12-23. What the adopting repos and other sessions reported, and what each repo needs for 0.7.

## Local repos

Read by one agent, read-only. 35 entries in five files, 34 already taken, one new: audio-workspace entry 19
(`.gitkeep`, CE-357). No new entry changes the contract or FRAMEWORK. The agent did not re-verify the earlier
mappings.

Next pick-up starts:

- audio-workspace: entry 20
- adhoc-microphone-array: after "2026-12-12: the scoped gate cannot gate a commit while other sessions edit the tree"
- graph-reachability-zanzibar-index: after "2026-12-10: `criterion set` cannot choose which marker file is the claimant"
- intervals: after "2026-12-12 · `record new decision --set tasks=X` accepts an id that is not a board item"
- python-peass: after "2026-12-12: the "MCP server not seen" notice with the plugin installed (engine pin 9062e76)"

For CE-312, from zanzibar's note: the id check must not trip on text that quotes a bad token as an example, or
nobody can describe the bug. It needs an escape, such as a code span.

## Other sessions

- A session on another PC (engine 0.6.0.dev0): commits that damage binaries (CE-355), commit subjects (CE-351), and
  seven smaller points (CE-358).
- Two agents without the plugin, relayed by the owner: cloud sessions (CE-356).

## What each repo needs for 0.7

From searches of each `CLAUDE.md` and ledger only; check again before upgrading. All five say `framework: 0.6` and pin
the engine in `.context-engine/env/`. None mentions `[gate.ci]` in `CLAUDE.md`, so that rule changes nothing for them.

| Repo | Watch for |
|---|---|
| python-peass | closest to ready: smallest `CLAUDE.md`, plugin already documented; pin `9062e76c`; re-test the "MCP server not seen" notice |
| audio-workspace | pin `8e253bb0`; its own `fable` rule; a line cap on the Contract route that the longer 0.7 contract may exceed |
| intervals | find the newest pin; its own push section and `tools/gate.py`; a stray `tasks:` link in a stamped record |
| graph-reachability-zanzibar-index | find the newest pin; a paused session to resume first; its own gate cadence and `fable` rules; its own id-shape check |
| adhoc-microphone-array | find the newest pin; the largest `CLAUDE.md`, several local `fable` rules; "pushes ask each time" narrows the branch rule, which is allowed but should be said |

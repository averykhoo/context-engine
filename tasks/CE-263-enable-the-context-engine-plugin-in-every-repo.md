---
type: Task
id: CE-263
title: Enable the context-engine plugin in every repo on this machine that runs the engine
brief: Each repo's engine must have context_engine.hook; drop its own orient hook and local MCP server
pri: LATER
state: open
deps: []
goals: [G-1]
source: session 2026-11-27b
created: 2026-11-27
moved: 2026-11-27b
updated: 2026-11-27c
---

Enable the context-engine plugin in this repo and in every repo on this machine that runs the engine (owner, DEC-360: "The plugin should be enabled for this repo and asap for the other repos using context engine, to avoid wasting tokens").

Measured 2026-11-27 in a Remote Control session (CE-261 L2): with the plugin, a default subagent starts at 44.1k first-call tokens against 83.1k without it, at every depth.

Repos with a `context.toml` on 2026-11-27: adhoc-microphone-array, audio-workspace, audio-workspace-demo, context-engine, graph-reachability-zanzibar-index, intervals.

## Traps

- The plugin's hooks run the repo's own engine (`plugin/scripts/ce-engine`: `.context-engine/engine-python`, or `.context-engine/env`). A repo whose engine predates `context_engine.hook` gets no rewrite and no refusal, silently (DEC-359 D1). Check each repo's engine has the module, or move its pin.
- Installing the plugin beside a repo's own SessionStart orient hook and local-scope MCP server duplicates both: about 1.5k for the second orient at each top-level start, plus a second name for each engine tool in every agent. Remove the repo's own copies as the kit README's install steps say. Never run `init` in this repo.
- Only the CLI install at local scope has been tried under Remote Control (INV-266). The committed `.claude/settings.json` route has not.
- Other sessions may be running in those repos: check their open sessions, and commit nothing there without their own procedures.
- `claude rc` must be restarted in each repo before its sessions pick the plugin up.

## Read first

- `src/context_engine/kit/README.md` § the plugin's install steps
- `docs/evidence/worker-hooks-spike-2026-11-26.md` § L2

## Log

- 2026-11-27b (claude-code/claude-opus-5-5): census 2026-11-27b (.scratch/ce-263/census.md): no other repo's engine has context_engine.hook: adhoc-microphone-array and audio-workspace pin 5e38301, graph-reachability-zanzibar-index and intervals pin 989982a, all before 380cf23, which is unpushed; each env is a non-editable git+https install of its pin. Order: push the engine, move each repo's pin past 380cf23 (kit README § 4 Upgrade; all four are framework 0.6, so no contract change), then remove its settings.local.json orient hook and local MCP server (adhoc-microphone-array, audio-workspace) and install the plugin at local scope. audio-workspace-demo is a worktree of audio-workspace (demo/offline, framework 0.5) with no engine env, settings or MCP: owner's call. No open sessions anywhere.
- 2026-11-27c (claude-code/claude-opus-5-5): rollout 2026-11-27c (.scratch/ce-263/rollout.md; verifier per repo): intervals 989982a -> f0469ad (fb132fc, 5ec521a) and graph-reachability-zanzibar-index 989982a -> f0469ad (b12659a, 13667c4): own orient hook removed, plugin installed at local scope, a headless probe's general-purpose child ran as context-engine:worker with orient once from the plugin; unpushed. adhoc-microphone-array and audio-workspace BLOCKED: each has a live rc conversation running an MCP server from the old engine env (kit README § 4 step 1: owner's call). The directory marketplace installs plugin/ as it is at install time, not the pin (graph's copy already carries 755256a's role types). intervals' gate:rest red on unchanged code: a test oracle at ctx.prec 60 (filed IV-24 there).
- 2026-11-27c (claude-code/claude-opus-5-5): plugin snapshots refreshed 2026-11-27c: intervals f0469adb126a -> ceca9b1b06cb, graph-reachability-zanzibar-index b380d75c4eab -> ceca9b1b06cb (claude plugin update --scope local); takes effect at their next rc restart.

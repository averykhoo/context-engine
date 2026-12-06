FROZEN 2026-12-06: a measurement as taken; its conclusion is in docs/engine.md (push checks and detached runs).

# CE-279 spike: does a detached child outlive the tool call that started it

Run 2026-12-06 by the CE-279 builder (a subagent; its own Bash tool call, not the coordinator's).
`launch.py` spawns a Python child that appends a heartbeat line every second for 90 s and, at
second 2, runs a console grandchild (`cmd /c echo`). The launching call ended at once.

| flavour | creationflags | result |
|---|---|---|
| breakaway | CREATE_NEW_PROCESS_GROUP, CREATE_NO_WINDOW, CREATE_BREAKAWAY_FROM_JOB | survived: 37 heartbeats 34 s after the call ended; grandchild ran |
| plain | CREATE_NEW_PROCESS_GROUP, CREATE_NO_WINDOW | survived the same way |

Neither flavour needed the breakaway here, so the harness does not kill the launching call's job
members; the design keeps breakaway with a retry without it for a job that forbids it. Not tested:
a child started by the MCP server's process (ruling 4's extra case): a builder has no MCP tool; the
coordinator or owner can run it. Run: `python spike/ce-279-detach/launch.py <heartbeat file> breakaway`.

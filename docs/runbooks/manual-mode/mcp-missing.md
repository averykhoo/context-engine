LIVING. One part of [manual-mode.md](../manual-mode.md), generated from this directory: edit here, never there. Read [common.md](common.md) first.

## When the MCP tools are missing

The MCP server is a thin layer over the same functions the CLI calls, so nothing is lost
without it:

1. Run every operation as `<interpreter> -m context_engine ...` for the rest of the session.
2. Install the plugin, which brings the server: ask the owner to run `claude plugin install
   context-engine@context-engine --scope local`. Only where the plugin cannot be installed,
   register the server by hand once for this machine: `claude mcp add --scope local
   context-engine -- <interpreter> -m context_engine.mcp` (check it with `claude mcp get
   context-engine`). Never do both: a repo that did removes the hand registration with `claude mcp
   remove context-engine --scope local`.
3. Tell the owner to restart Claude Code once, after the install; the tools appear at the next start. The first tool
   call that reaches the engine writes `<lockfile dir>/mcp-seen` (by default
   `.context/mcp-seen`, never tracked), and orient's `MCP server not seen` part goes; deleting
   the file brings it back.

**Why:** Claude Code starts MCP servers only when a session launches, so nothing done mid-session
brings the tools in. The plugin carries the server, so one restart after its install is the only
one. A hand registration carries the interpreter's absolute path outside the
repo, so no machine path is checked in. A repo that also keeps a `.mcp.json` naming the
interpreter through a variable (`${CE_PYTHON}`, say) gets it only if the variable was in Claude
Code's starting environment; an `env` block in `.claude/settings.local.json` reaches the agent's
shell but not `.mcp.json`.

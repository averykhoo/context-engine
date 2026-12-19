---
type: Decision
id: DEC-260
title: "CE-177: orient's MCP notice has no opt-out: rank 2, shown until a tool call writes the mark (DEC-155)"
tasks: [CE-177, CE-280]
actor: claude-code/claude-opus-5-5
decided: 2026-11-08
session: 2026-11-07e
decision_status: PROVISIONAL
body_sha: sha256:6cb7f66c8d004550612febeeb1eb0b71be407af4d8b8831ebc5eeca8d548ec96
refs: [ASK-57]
---

A build-time call for CE-177, the agent's own, PROVISIONAL until the owner reviews it.

Orient's MCP notice has no opt-out key. It is a rank-2 part and shows on every orient until a tool call writes the mark, since DEC-155 makes registration a required setup step.

## Amendments

- **2026-12-20a (claude-code/sonnet-5.5):** Overtaken in part by CE-280 (DEC-395, DEC-397), an agent's note: the premise that registration is a required setup step (DEC-155) is gone, since the plugin, strongly recommended, brings the server and the CLI carries every operation. The notice is still rank 2, still without an opt-out key and still cleared only by the mark, but it now recommends the plugin (heading `MCP server not seen: the plugin is recommended`) and never suggests `claude mcp add`; with the plugin enabled it reads `MCP server not seen: plugin enabled, not called yet`, with no install command.

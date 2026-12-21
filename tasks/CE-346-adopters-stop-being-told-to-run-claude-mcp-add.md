---
type: Task
id: CE-346
title: "Adopters stop being told to run claude mcp add: README, runbooks, FRAMEWORK say plugin first; orient says ignore the contract's mcp-add bullet"
brief: 'DEC-461 option 2: no contract edit (CE-330 holds it)'
pri: NEXT
state: closed
deps: []
goals: [G-4]
source: session 2026-12-21a
created: 2026-12-21
moved: 2026-12-21a
updated: 2026-12-21a
status: deprecated
closed: 2026-12-21a
---

Adopted repos' agents still run `claude mcp add` and ask for a restart although the plugin brings the server. Fix everything that needs no contract version bump; the kit contract's "To register it, once per machine" bullet stays until 0.7 (CE-330).

Option 2 of the coordinator's answer (owner, 2026-12-21a):
- Reword the kit README's MCP paragraph (`src/context_engine/kit/README.md`), `manual-mode/init.md` and `manual-mode/mcp-missing.md` (kit copies byte-equal; regenerate the stitched manual-mode.md with tools/stitch_manual_mode.py), and FRAMEWORK §6.9 step 2, §8.0.2, §11.1/§11.2 (plugin first, the CLI the fallback; DEC-395, DEC-397), with `claude mcp add` kept only as the fallback where the plugin cannot be installed.
- Orient, in an adopted repo where the plugin is loaded (or always, while the contract still carries the bullet), prints one line: the plugin brings the MCP server; do not run the contract's `claude mcp add`; a restart is needed only once, after `claude plugin install`. Drop the line when the 0.7 contract lands.
- Mention the cleanup for repos that already did both: `claude mcp remove context-engine --scope local`.

## Traps

- tests/test_kit.py and tests/test_working.py assert init/orient lines say no `claude mcp add`; AC-195 is about the old mcp-add notice.
- Kit copies must stay LF and byte-equal; never hand-edit the stitched manual-mode.md.
- Do not edit docs/framework/contract.md or the kit contract (CE-330 holds them).

## Read first

- CE-280's log (what it already changed), src/context_engine/bootstrap.py::PLUGIN_INSTALL

## Log

- 2026-12-21a (claude-code/sonnet-5.5): closed: done in 837ff582: plugin-first README/runbooks/FRAMEWORK; orient line (working.py::Engine.mcp_contract_note) shows whenever the repo's contract carries the claude mcp add bullet, regardless of plugin detection (detection reads local settings only and the mark clears after first call, while the bullet still misleads); drops itself at the 0.7 contract. Verified PASS (opus). Scoped gate green (1546 passed); whole gate not run. Note: CE_AGENT leaks into gate tests (7 fail when set).
  residual risk: none

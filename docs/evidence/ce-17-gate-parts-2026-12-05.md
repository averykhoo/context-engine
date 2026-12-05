FROZEN: measured 2026-12-05, kept as evidence.

# CE-17 evidence: gate parts and run ledger (2026-12-05)

Built earlier as CE-78 (scopes) and CE-181 (parts); CE-17 verified and claimed it with tests.
Gate on the tree: `gate run` exit 0, 2399 passed; ids g1/all:f353da1f65b027cd, g1/code:ae8b044eb5ec3f9e.
Independent verifier re-ran every sabotage first-hand with a fresh PYTHONPYCACHEPREFIX: all red, restored.

Notable: the plan's proposed break (`stale = []` in the status parts) did NOT bite; the test
`test_the_cli_runs_parts_and_requires_them` was strengthened with a HANDOFF.md edit that leaves
`code` covered but `code+parts` red, and then the break went red.

Residuals: the ledger append is unlocked until G-V3 (CE-135), so concurrent part runs are not
safe yet (CE-276); the scope id excludes interpreter and env.

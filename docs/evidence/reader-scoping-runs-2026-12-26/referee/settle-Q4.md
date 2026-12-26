# Q4 second pass: how each finding was sorted (code: rt/snap/src/context_engine/gate.py)
The key matches the code: seven refusals. All nine answers state all seven.

- A, check_commit "rejects a commit when the --tests run does not name a changed test file": EDGE. 1249-1250 returns first when a whole run covers the id; but it is a side remark on `commit`, excluded from the count. F and H describe the same refusals without this claim.
- D.1, "No parts and no `require`" gives the 649 message: EDGE. With no `command` either, 632 fires first; a refusal still comes, and such a gate runs nothing at all. Same in A, B, C, E, F, G, H, I (none states the order against 631).
- D.2, path "contains `..`": EDGE. 315 tests a whole segment, so `a..b.py` passes; remote file name. Same loose wording in B, G, I; A, C, E, F, H say segment/component.
- F.1, id failures listed as general refusals: UNFOUNDED. Line 935 raises them before the run ("can also hit" is true); only the after-run take at 948-951 is caught.
- F.2, INCONSISTENT "when the `require` scope's files change": EDGE. 950-951 also gives it when the after-run ids cannot be taken; not a refusal, side remark. Same in A, D, G; B covers it ("or is missing").
- G.1, "Six refusals": corrected in the same answer ("the count is seven, not six"), all seven tabled: does not count (sorted EDGE).
- G.2, INCONSISTENT and edit-then-restore: EDGE. 955 compares ids only; remote, side remark. Same in A, D, F.
- H, "`check_commit`'s refusals mention `--tests`" (1259-1262): EDGE. The parts branch 1259-1260 does not; about `commit`, rightly excluded.
- B, C, E, I: no findings.

Also checked: D and G on argparse (cli.py:366 `nargs="+"`; gate_run is mcp=False, ops.py) hold; F, G, H on the order before ledger/detach/lock (684-712) hold.

Counted faults: none. First-pass verdicts kept: all nine correct.

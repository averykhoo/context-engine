# CE-167 import script, kept as evidence (CE-182)

FROZEN 2026-12-12 (session 2026-12-12a). Owner DEC-439 (ASK-68): keep `ce167_import.py` as tracked evidence, then delete the zanzibar backup.

The frozen note `docs/evidence/ce167-zanzibar-cutover-2026-11-03.md` cites the import script by sha256 `a11f78beeb9a098ab889e18c59544e03a4d88f7af1717ded5cadaeede526ddfc`
under a path (`tools/`, `.scratch/ce-167/tools/`) that never held it in git. It is now tracked at
`docs/evidence/ce167-zanzibar-cutover-2026-11-03/ce167_import.py`, byte-equal to the backup copy and to the `.scratch/ce-167/tools/` copy
(sha256 checked 2026-12-12). It is a record of what ran on zanzibar rehearsal r3 and on live, not a maintained tool: do not run or edit it.

Not kept, on purpose: the checkers (`check_board.py` 6cbe45a6..., `check_decisions.py` 12ff4560...), `gate_stream.sh` (2de69945...), the backup's
`live-logs/` and `gate-logs/` (run logs; their verdicts are in the frozen note, and the gate logs were copied into zanzibar's `.gate-runs/` on 2026-11-04a),
and the backup's README.txt (its facts: bundle, refs, 4373 untracked files, the credential file deliberately not copied, are already in the frozen note's backup line).
The zanzibar backup folder was deleted to the Recycle Bin on 2026-12-12 under DEC-439.

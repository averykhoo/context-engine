---
type: Decision
id: DEC-400
title: 'CE-279: a detached gate run is a re-exec child with a state file, and green comes only from rows'
actor: claude-code/claude-opus-5-5
decided: 2026-12-06
session: 2026-12-06c
decision_status: ACCEPTED
body_sha: sha256:c8dd1299ebda095950c703fd05a13614030ec1e328c0eaccefb3e25cd9f1c356
accepted_by: claude-code/opus-5.5
covered_by: DEC-448
---

The builder's call on CE-279 (US-29): `gate run --detach` re-executes the engine as a child (`gate run ... --run-id <id>`) in its own process group with no console window (Windows: `CREATE_BREAKAWAY_FROM_JOB`, retried without it; POSIX: its own session), output to `<ledger dir>/<id>.out`. The child takes the lock exactly as a foreground run does, writes `detached/<id>.json` (`running`, then `finished` with its exit and reply, or `refused`), and tags every row it appends with `run`. `gate wait <id>` polls that file; `gate status` lists live and abandoned runs. Nothing in coverage reads the state files: a row is written only when a command ends, so a killed run leaves none and can never read green; a `running` file whose process is gone, or no longer named in the lock's holder line, reads ABANDONED.

Spike (spike/ce-279-detach/FINDINGS.md, 2026-12-06): a child started from a subagent's tool call survived it, with and without breakaway. CLI only this round; exposing the start over MCP changes FRAMEWORK §8.0.2 and is the owner's (ruling 4).

Cheap to undo: one module (`gate_detach.py`) and two flags.

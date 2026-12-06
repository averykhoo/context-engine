---
type: Decision
id: DEC-373
title: "CE-269's calls: dual read for one release, a narrow migrate command, offset-only stale_after, no key prefixing, index.md by hand, warning in orient, window ends at 0.7"
actor: agent (claude-opus-5-5; calls 5-7 ruled by claude-fable-5-1)
tasks: [CE-269, ASK-60]
refs: [DEC-372, ASK-57]
decided: 2026-12-02
session: 2026-12-02a
decision_status: ACCEPTED
body_sha: sha256:55071789a1a650a2809261e42b3ab9e811f2ff406be073d68ad07dbb437c4d0f
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-403
---

The agent calls CE-269 made in following OKF v0.3 (DEC-372). All were PROVISIONAL and cheap to undo.

## The coordinator's calls (2026-12-02a, filed in CE-269's body before the owner answered)

1. **A dual read for one release.** The engine reads `superseded_by` both as the old list of ids and as the v0.3 single path. Orient flags the list form; it is not a lint failure. A downstream repo therefore stays green when it re-pins, before it is migrated.
2. **A narrow migration command**, `record migrate superseded_by`. It defaults to a dry run, writes one op line per file and never touches `body_sha`. A general migration op stays deferred until a second migration needs one.
3. **`stale_after` stays offset-only**, as this framework's own profile rule. OKF v0.3 accepts a bare date as midnight UTC. Here a bare date would silently mean 08:00 local (UTC+8). No record carries `stale_after`. The owner leaned toward following the spec and has not chosen.
4. **Our extension keys stay as they are:** no `x-` prefix, no key-name map, and no conversion of bare-date extension keys. Fable recommended this and the owner did not object. The new G-D14 guard catches a future clash when the OKF pin is bumped.

## Fable's rulings on the planner's open calls (ruled_by: fable, claude-fable-5-1; .scratch/ce-269/fable-rulings.md)

5. **`init` does not write the bundle-root `index.md`.** It would have to invent a title and description for each adopter. There is one kit README line now, and the downstream task decides later.
6. **The one-release warning shows in orient only.** Lint has no warnings channel. A repo that misses the notice meets a red at 0.7 whose message names its own remedy (INV-270).
7. **The dual read ends at framework 0.7**, through CE-271. The 0.7 release itself is the owner's call.

---
type: Decision
id: DEC-423
title: "Fable's rulings for the DEC-419 batch: CE-286 grandfathers by an op-line-dated cutoff and keeps a --see pointer; CE-296 enforcement split to CE-303"
actor: claude-code/claude-opus-5-5
decided: 2026-12-09
session: 2026-12-09b
decision_status: ACCEPTED
body_sha: sha256:7eca1caa4d8498d5cf903ec092258a577a1662f3379d9d5a4e9f105b20feedea
accepted_by: claude-code/opus-5.5
covered_by: DEC-434
---

Fable's rulings on the planner's open calls for the DEC-419 batch (.scratch/ce-237-related/fable-rulings.md), as built in CE-286 and CE-296:

1. CE-286 lint over existing amendments: grandfather by a cutoff, not red on existing ones. As built, the cutoff is 2026-12-09 and an amendment is dated by its op line, not its header (verifier round 1 found the header forgeable).
2. CE-286 pointer: kept. `record amend DEC-n --see DEC-m` writes an engine-made, text-free pointer, refused unless DEC-m refs DEC-n; DEC-377 (ii), adopted by DEC-403, says the amendment only points to the new decision.
3. CE-296: the docs part now; engine enforcement split to CE-303, whose design goes to the owner.
4. CE-251: close once the repair questions are filed (done: audio-workspace `ASK-113`, adhoc `ASK-49`).

Call 2 of that batch (CE-278's entry shape) went to the owner as ASK-65 and is DEC-420.

---
type: Decision
id: DEC-422
title: 'CE-278/CE-286 builder calls: G-D10 carries the new checks, --see on any decision, the close quotes spoken words in full, pre-flag imports back one note'
actor: claude-code/claude-sonnet-5-5
decided: 2026-12-09
session: 2026-12-09b
decision_status: ACCEPTED
body_sha: sha256:284fcc1b45ccb8e56ee18a226cfda23074a5f1559bd93c5556d2f85e6f9fc19c
accepted_by: claude-code/opus-5.5
covered_by: DEC-434
---

Builder calls made while building CE-278 and CE-286 (lane C, .scratch/ce-237-related/lane-c.md), recorded after the fact:

1. Lint reuses G-D10 for the new checks (the `owner's words (by owner):` lead and an agent amendment on an owner decision), rather than a new guard id.
2. `record amend --see` is allowed on any decision, not only an owner decision.
3. `session close` refuses a summary that does not quote each `--speaker owner` entry's words in full (DEC-420's "the close digest lists every such entry", read strictly).
4. A pre-flag adopter `import` op line (no `note` key) still backs one typed heading note per decision; the census of owner-decision amendments named in G-D10 is the check for that case.

These change FRAMEWORK §6.2/§6.5 and G-D10, so they are the owner's to accept (DEC-342 list A4).

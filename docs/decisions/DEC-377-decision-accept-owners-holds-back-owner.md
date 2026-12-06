---
type: Decision
id: DEC-377
title: decision accept --owners holds back owner decisions whose amendments hold hand-written text, and lists them
actor: claude-code/claude-sonnet-5-5
tasks: [CE-251, ASK-60]
refs: [DEC-162, DEC-342, DEC-347, ASK-58]
decided: 2026-12-05
session: 2026-12-05c
decision_status: ACCEPTED
body_sha: sha256:306b7cc97443383f8c1fc88c197ab94da48381f6e3372e9ebf42a1efd1bcce72
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-403
---

`decision accept --owners` holds back an owner's PROVISIONAL decision whose `## Amendments` hold hand-written text, lists it in the reply (id, how many amendments, by whom) and leaves it PROVISIONAL. An id given by name is accepted as before, the caller's word that it was read. Corrections (`corrected:`), waivers (`waived:`) and imported heading notes do not count, nor does an entry whose header actor is the owner's own. When every candidate is held, the sweep is refused, writing nothing, and the refusal names each one. `decision show` marks an owner decision whose amendments are hand-written: `amendments: N by <actors> (not covered by an owner's acceptance)`.

**Finding.** An amendment's header actor is whoever recorded it (`CE_ACTOR`, always the agent), not whoever spoke, so owner words recorded as amendments carry an agent actor too (DEC-348, DEC-369, DEC-372 here). The engine cannot tell an agent's call from owner words there. Any mechanical rule is therefore conservative: hold every hand amendment, and a reviewer releases it by naming its id.

**Rejected.** Refusing the whole sweep (it would block the clean records for the sake of a few). Skipping silently (the held records would stay PROVISIONAL with no explanation). Classifying by text heuristics ("Agent decision", "PROVISIONAL", "Owner" leads): brittle, and can be fooled both ways. A `--list-held` dry run: more surface for a sweep run once per repo (the fable reader's ruling).

**Proposed, for the owner's ruling (not applied).** (ii) An agent's call is never an amendment to an owner decision: it is its own PROVISIONAL decision with `refs`, and the amendment only points to it. This would be a FRAMEWORK §6.5 rule change. Also open, and filed as a follow-up: a `--speaker owner` flag on `record amend`, so owner words in an amendment can be told from an agent's call (`hand_amendments` already exempts owner-shaped actors).

**Repos that already ran `--owners`** (audio-workspace 14, adhoc 4): the repair is an owner call, raised separately.

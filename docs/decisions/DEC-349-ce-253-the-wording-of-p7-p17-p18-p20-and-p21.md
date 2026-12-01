---
type: Decision
id: DEC-349
title: 'CE-253: the wording of P7, P17, P18, P20 and P21'
actor: agent (claude-opus-5-5)
decision_status: ACCEPTED
refs: [DEC-348, ASK-42]
tasks: [CE-253]
decided: 2026-11-26
session: 2026-11-25a
body_sha: sha256:86d2a9525e436f17525d5881c5056958c4fd2263e26709e68b86727a51a50fd9
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-370
---

**Call (CE-253, PROVISIONAL, A4: FRAMEWORK §1 wording).** The principles' headlines and P18's lines read:

- P7: "Every tracked text component has a schema and a cap; every rule that matters has a guard; every guard has caught a regression, real or injected (P20 widens this to every check)." Its sabotage bullet stays, ending "(P20)", so the kit contract's "FRAMEWORK P7" stays true.
- P17: "Design for safety: foresee whom a change can hurt, and remove the harm by design rather than by asking anyone to remember a rule." (fable's draft, docs/evidence/principles-rework-advice-2026-11-25a.md §3). The "Here:" mapping and the hierarchy of controls are unchanged.
- P18: "Design for maintainability: build the upkeep in (F.A.M.E.)." with maintenance including day-2 operations (upgrades, adoption into other repos, migrations, rollback), and the lines F, Forecast the upkeep; A, As simple as possible; M, Minimise interventions; E, Enable through standard components. A design review (§5.2) answers them as its `F:`, `A:`, `M:` and `E:` lines. The Use line says "P17 and P18's F, A, M and E" instead of the bare acronym.
- P20: "No check is believed until it has caught a regression, real or injected." Because-sentence: "A check that has never gone red is not a check; it is a comment that costs CI time." Body: every kind of check (test, guard, refusal, hook, CI watcher, verifier's claim); inject exactly the regression, read the failure, restore and see green; record `Sabotage: <what was broken> -> <check> red`; a check that cannot be made to go red is a finding; the word is sabotage, the procedure is docs/runbooks/sabotage.md, G-T5 mechanises it and the runbook stays its fallback (P16).
- P21: "Design for extension: add without editing the core." Config extends (kinds, routes, guard inputs), adopting repos map onto their own files (§11.4), the kit is replaced whole at a pinned version, engine-only additions go in the engine once; it pulls against P18's A, and less context per procedure wins over more features (the engine's charter, its fourth rank).

**Why.** P18's meanings are the owner's (DEC-348, third amendment: "the a in fame can be 'as simple as possible' and the e can be about standard components", then "Okay to recommended p18 and 20 and 21"). P20's headline is the owner's approved "caught a regression, real or injected"; P7 drops "shown to fail" because the owner found "fail" ambiguous. P20's because-sentence adapts a line from the zanzibar repo's docs/sabotage-procedure.md (2026-07-29), which the owner remembered as "a test that cannot fail is a comment that costs ci time"; that attribution is kept here and goes to the why-file (CE-254), not into §1, because §6.12 sends origin stories out of the spec. P20 and P21 take the next numbers (P3).

**Rejected.** Renaming the review keys (owner: keep the letters); P20 as "caught a deliberate break" (owner: "break is not what I'd call the code sabotage").

Derived from: DEC-348

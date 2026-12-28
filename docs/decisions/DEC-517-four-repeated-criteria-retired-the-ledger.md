---
type: Decision
id: DEC-517
title: Four repeated criteria retired, the ledger capped, and event triggers for G-T5 and G-V2
actor: agent (claude-code/opus-5.6)
decision_status: PROVISIONAL
tasks: [CE-395, CE-169, CE-34, CE-168]
refs: [DEC-468, DEC-516]
decided: 2026-12-28
session: 2026-12-28a
body_sha: sha256:2674a1913dcbc7bacba574308232dd61514b55a2e79a7612187b64684ebd9956
---

**Decision:** four small calls that finish the milestone's records (CE-395).

- **Four repeated criteria are retired.** AC-254 is AC-303 again, AC-267 and AC-268 are AC-295, and AC-269 is AC-296. The kept ones are tested.
- **The ledger's cap is 400,000 bytes.** It held 269,932 on 2026-12-28 and grows about 3,200 to 3,700 a day, so that is about 35 to 40 days. Size costs nothing yet (read in about 2 ms). The close that would cross the cap is refused; a session start that crosses it is not, and from then on lint is red while closes still go through. So rotation (CE-169) is built, or the cap raised, before then.
- **Mutation testing (G-T5, CE-34) and test-count floors (G-V2, CE-168) wait for an event, not a size:** a behaviour breaks while the test of its `tested` criterion stays green; a suite's total is found to have dropped with no commit saying why.
- **G-T7 is two halves.** The check that a retired criterion names a decision applies now and is a small code task; the `deviates` half waits for the first deviation.

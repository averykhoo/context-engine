---
type: Decision
id: DEC-458
title: 'CI is the whole gate: push to a ci/ branch, fast-forward main on green; Windows in CI; gate split into chunks; readers only where affected'
actor: owner
decided: 2026-12-20
session: 2026-12-20b
decision_status: ACCEPTED
body_sha: sha256:5282e860829fc8d376a661f5e67cbfec22f42dbe261dde103e1fb26efde40cff
---

Agent's question (2026-12-20b): Want me to record that as your decision (the next push goes through a ci/ branch with no local whole gate or linux_gate) and file the two tasks (branch-then-fast-forward push with Windows CI; affected-readers only)?

Owner:
Okay let's do that, and also if it makes sense let's break the gate into chunks so they can run separately sequentially or in parallel, idk if GitHub has a timeout for jobs but we just might hit it if it's all in a big job per os

## Amendments

- **2026-12-20b (claude-code/opus-5.5):** owner's words (by owner): Okay to both os-es in parallel if the windows one is not too slow

  Don't touch the adhoc jobs, I'll poke that agent

  Hm as fable about that last qn, it seems reasonable but I'm not sure if there are tradeoffs or possible footguns esp when there are multiple things in parallel

---
type: Decision
id: DEC-454
title: "A principle: everything keeps its backstory (Magnesia-style, as Plato's Laws), the codebase too, stored separately and never inline, for token efficiency"
actor: owner
decided: 2026-12-19
session: 2026-12-19b
decision_status: ACCEPTED
body_sha: sha256:9d1cd6c4ac966d779ddc2471d84e23aee66f369e42524fa8b40be087349a8a82
---

Similar to how we have backstories for every principle and rule I do believe in having them for the codebase, may e this could be a principle in itself, but I think the stories should be kept separate as it (1) bloats context when not needed, (2) gets overwritten and lost, (3) confuses the cheaper agents trying to navigate the code, and (4) we should always store the backstory separately. If we have a principle for storing the reasoning and story for things it can mention magnesia, which I brought up the first time we talked about it, but also it should say it's to be stored separately and not inline for the sake of token efficiency

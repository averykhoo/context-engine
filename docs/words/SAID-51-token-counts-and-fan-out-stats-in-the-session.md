---
type: Words
id: SAID-51
title: Token counts and fan-out stats in the session close, as structured fields
actor: owner
date: 2026-12-27
body_sha: sha256:71bcaede6774df8c2f13f635ccb097b233a1cda8c848e97f777c70c4d4f112d3
---

Is there a value to the session open and close logs? What's in them?

What if we record tokens used in there?

Does it take tokens to fill in these fields? If it's automated by a script it should be a structured field

Hmmm any downside to the token totals being public?

Why not the model like 5.6

Everything using this context engine would also get token counts in their git right?

Number of subagents might also be good to have, or number of messages or calls to agents, or some fan out stats, but yes that generally looks right, anything we could measure that would be helpful?

---
type: Decision
id: DEC-353
title: "CE-254: the because-sentences of FRAMEWORK §1, §0.2's reworded stance, §6.12's new bullet, and the why-file's text"
actor: agent (claude-opus-5-5)
decision_status: ACCEPTED
refs: [DEC-348, ASK-43]
tasks: [CE-254]
decided: 2026-11-26
session: 2026-11-25a
body_sha: sha256:f0d12d8f4e603b2d7910ebc5d57ea2e882ff881e99b4f3b71fa97262d42ed2d8
accepted_by: claude-code/claude-opus-5-5
covered_by: DEC-371
---

**Call (CE-254, PROVISIONAL, A4: FRAMEWORK §0.2 and §1 wording).** FRAMEWORK §1 ends every principle's first paragraph with one `Because:` sentence and a link to its own section of `docs/framework/principles-why.md` (P10, P13 and P20, whose headline paragraph already says the because, get the link alone); §0.2's "Not too simple" now reads "Every component is here because something went wrong without it, or nearly did. Most of those failures are on record, and where none is, the reason is argued and says so", pointing at the why-file; the top "What is not here" list and §6.12 gain a pointer to it. The why-file's preambles, record lines and labels are as committed.

**Why.** The owner asked for "motivating stories behind them, like the laws in platos magnesia" and settled the labels for P3, P12's no-stash clause, P14, P15, P16, P17 and P18 (DEC-348, its last two amendments); the sentences themselves are the agent's wording. §0.2's old claim, that every component exists because its absence caused a recorded failure, was false as written for P3's core, P9, P12's no-stash clause, P14, P15's umbrella, P16 and the imported pair (docs/evidence/principles-origins-census-2026-11-26.md); the new text follows the owner's "as far as I recall just about everything has a motivating incident or near miss".

Labels beyond the owner's list are agent calls: P2 READ with its liveness clause REASONED (append-layering is dated; the liveness cases are undated or recalled); P8 READ with who-decides REASONED (an owner instruction with its reason, no failure); P9 REASONED, its recorded losses listed as after the rule; P21 REASONED (the census did not cover it; its source is DEC-348's words). Owner recollections are cited as "owner recalls (DEC-348), UNVERIFIED", with no detail the owner did not give; P14's anecdotes are left out at the owner's word. The two v0.1 attributions the census could not find ("27 files absorbed", "D-157 three doc warnings lost") are left out.

The builder changed one line of the planner's draft: P21's record now says the owner "asked whether it 'deserves a different point', and approved P21", since the owner's words were a question.

Derived from: DEC-348

## Amendments

- **2026-11-25a (claude-code/claude-opus-5-5):** Verifier round 1 (CE-254) corrections, PROVISIONAL like the call.

  (1) §0.2's "Not too simple" now reads "Nearly every component is here because something went wrong without it, or nearly did, and most of those failures are on record; the rest are argued, or taken from prior art, and say so", not the text quoted above, which still said every component had a failure or near miss. The owner said "just about everything" and, of P3, "not that I remember" (DEC-348), and the why-file labels P17 and P18 IMPORTED and P21 REASONED with no incident.

  (2) The Why above overstates what the owner settled. In DEC-348's last two amendments the owner called P3, P12's no-stash clause, P14 and P15 reasoned; of P16 he gave a recollection, not a label; P17 and P18 he did not mention. P16 REASONED and P17 and P18 IMPORTED are agent calls from the census (docs/evidence/principles-origins-census-2026-11-26.md), alongside the agent calls the Why's last paragraph lists.

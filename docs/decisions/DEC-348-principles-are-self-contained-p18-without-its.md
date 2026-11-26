---
type: Decision
id: DEC-348
title: Principles are self-contained (P18 without its acronym), sabotage becomes a principle, and every principle gets a motivating story
actor: owner
decided: 2026-11-25
session: 2026-11-25a
decision_status: ACCEPTED
body_sha: sha256:acab6293bdd149e51dcee9dfa8c994bc9cda6a8c3c142ca93d11a0d2b2ac36d3
---

Owner, 2026-11-25 (session 2026-11-25a), after the session listed the charter's ranked principles and FRAMEWORK §1's P1-P19 in chat, with P17 and P18 summarised from their headings:

"P17 - could be phrased better since we're not designing physical systems, but it's probably fine

P18 - the principles should not contain acronyms that need further googling, it should be self contained, can you expand that acronym or rewrite it so it doesn't need one

The sabotage rule should probably be a principle too, it's been a very productive rule in writing tests and guards and can be promoted to a principle


Also I know this wasn't something I asked for before but it would probably be good if all principles had motivating stories behind them, like the laws in platos magnesia"

## Amendments

- **2026-11-25a (claude-code/claude-opus-5-5):** Owner, 2026-11-26 (session 2026-11-25a), after fable's advice (docs/evidence/principles-rework-advice-2026-11-25a.md) and its four questions were relayed in chat:

  "P18 - I'm okay to keep the acronym but spell it out in full in the principle or choose another line that works for A? And aside from maintainability there's also extensibility which is kind of what we also want from this

  Maybe also a rephrase of "every guard has been seen to fail" to some other word than fail, since there's a bit of ambiguity - did the guard itself fail or did it go red when something tripped it?
  Tbh the gold standard is still whatever SQLite does that it adopted from nasa or the military but that's a bit much for me for a general purpose repo
  There was a line somewhere in this or another repo about the sabotage that said something like "a test that cannot fail is a comment that costs ci time", which i think might work for the headline principle but would be great for the blogpost

  What are the charters five again"

- **2026-11-25a (claude-code/claude-opus-5-5):** Owner, 2026-11-26 (session 2026-11-25a), after the session proposed P18 as "Forecast the upkeep, keep it Accessible by hand, Minimise drift, Extend through standard parts (F.A.M.E.)", P20 as "caught a deliberate break", and asked which principles would be recorded REASONED:

  "The original was

  Four important principles dictate the DfM process, which can be coined as the F.A.M.E principle:
  (a) Forecast maintenance – Designers should understand the impact of their designs and the expected 
  downstream maintenance works, thereby making necessary upstream design provisions.
  (b) Access for maintenance – Designers should give due considerations for all areas requiring access 
  for inspection and maintenance, thereby making necessary design provisions.
  (c) Minimise maintenance interventions - Designers should give adequate attention to materials 
  performance and detailing to minimise common and critical defects.
  (d) Enable simple maintenance – Designers should consciously consider standardisation and 
  prefabricated components to facilitate easy inspection and productive maintenance.


  Imo minimize maintenance and enabling as-simple-as-possible maintenance is pretty important, esp when we consider maintenance as including day 2 ops, but maybe the a in fame can be "as simple as possible" and the e can be about standard components?

  Or maybe extensibility shouldn't be merged in at all and deserves a different point, day 2 is its own point?

  I'm okay to rewrite the acronym since it's not a well known one, and we can always backfill it later for things that already use it

  How about caught a regression? Or injected regression? "Break"  is not what I'd call the code sabotage, but if that's a commonly used term maybe it's fine

  Lmk which are to be recorded reasoned, I might remember a motivating incident that I might not have mentioned, or that was triggered too long ago to have been recorded"

- **2026-11-25a (claude-code/claude-opus-5-5):** Owner, 2026-11-26 (session 2026-11-25a), after the session proposed P18 (F forecast the upkeep incl. day-2 ops, A as simple as possible, M minimise interventions, E enable through standard components), P21 (design for extension: add without editing the core) and P20 ("No check is believed until it has caught a regression, real or injected"), and relayed the origins census (docs/evidence/principles-origins-census-2026-11-26.md) with a recall question per REASONED, MIXED or weak principle:

  "Okay to recommended p18 and 20 and 21

  P14 - there was an incident using codex with one of the early gpt5 releases (ie quite long ago), and on a separate codebase. Iirc there was also a situation where a test vector was discovered to be wrong, and while it was correct to rewrite the test it shouldn't be done silently. Spec narrowing never happened silently but I think I was trying to get the session to stop asking to do it, since at the time we hadn't worked through the task. But let's not record all of this and just take it as reasoned plus unverifiable anecdotes

  P16 no session got stuck because the one affected session read the source and performed the steps manually of it's own accord - this meant it just cost tokens plus a verifier, not a break with the framework or a block. I think the more common situation was where I had upgraded the framework but wasn't at my desk to restart Claude, so to avoid using the old procedure in the old mcp, it correctly decided fo fallback to manually running scripts

  P3 not that I remember, this is probably reasoned, plus we're following the stamdard practice we're inheriting from jira like systems

  P15 sonnet and haiku (before the 5.5 release) occasionally hallucinated the wrong place to start looking at, which never caused problems in the long run but did cost extra tokens. Minimizing the need to gather context from scratch (regardless of whether its by reading code or docs or trial and error) is the key here, but I think that's also reasoned

  P12 I feel like something very minor happened and there was a conclusion that stashing has no value add vs committing and branching when everything is local, and when multiple agents run concurrently stashing has some potential for error, so I guess this was reasoned, but tbh I have not thought through the reasoning in detail and I'm okay to overturn this if you and fable think otherwise, or have some way to ensure race conditions don't occur when running agents in parallel on the same worktree

  P2 I recall some docs where we recorded the current gate status including number of passing tests etc, and task progress, and long ago there was just a single handoff md doc, but that's long enough ago that it's not super applicable to this context engine. We might be able to get away with reading the last modified time or git history now that we've formalized the context engine and don't edit md files by hand

  P9 I had to repeat stories or ideas in the last before we introduced this, so there were certainly motivating incidents, I just can't remember what they were about

  It's likely true that many failures were not recorded, but as far as I recall just about everything has a motivating incident or near miss"

- **2026-11-25a (claude-code/claude-opus-5-5):** Owner, 2026-11-26 (session 2026-11-25a), after the session recommended keeping P12's no-stash clause as REASONED (git stash takes every uncommitted change in the shared tree and the stash list is shared by every session in the checkout) and asked whether to file the owner's idea of reading P2's liveness from git history as a LATER task:

  "Okay we'll keep the never stash rule and look into the redesign of p2 later"

- **2026-11-25a (claude-code/claude-opus-5-5):** Owner, 2026-11-25 (session 2026-11-25a), words given in chat between the decision's first text and its first amendment, recorded late (the CE-254 close found them unrecorded):

  While the session was filing the first tasks: "Hmm wait can you give your opinions first, or fables opinions"

  After the session's opinions on P17, P18, sabotage as a principle and motivating stories: "Maybe the reasoning / story can go in a separate file, that the principles link to? Kind of like dogfooding the framework into itself?"

  After the session endorsed the separate file (one section per principle, a link from each principle, a route, a guard, one inline "because" clause) and asked whether to get fable's opinion or go ahead: "And yes let's get fables opinion on what to do and how"

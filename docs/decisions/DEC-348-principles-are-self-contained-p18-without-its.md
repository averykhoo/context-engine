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

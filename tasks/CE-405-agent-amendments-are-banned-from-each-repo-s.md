---
type: Task
id: CE-405
title: Agent amendments are banned from each repo's upgrade date, not one fixed date
brief: "19 legitimate old notes block audio-workspace's upgrade: lint is red and nothing clears them"
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-31a
created: 2026-12-31
moved: 2026-12-31a
updated: 2026-12-31a
labels: [bug]
status: deprecated
closed: 2026-12-31a
---

Start the ban on agent amendments to the owner's decisions from each repo's upgrade date.

G-D10 (`guards.py::agent_amendments`) fails an agent's amendment on an owner's decision whose op line is dated on or
after `decisions.py::AGENT_AMEND_REFUSED_FROM`, a constant: the day this repo's engine began refusing them. A repo on an
older pin wrote them legitimately after that day, and nothing clears them: the record is append-only, `record waive` takes
only G-D3, and the remedy only prevents the next one. Found by `upgrade --dry-run` on audio-workspace: 19 in 14 decisions,
12 of them the owner's own words recorded under the agent's name.

Wanted: a `[guards]` date key a repo sets once, at its upgrade, to the day the new engine took over there. Unset keeps the
constant. A date that is malformed, earlier than the constant or in the future is refused, so the key cannot switch the guard
off. The write refusal in `record amend` stays unconditional. Everything else G-D10 checks (no op line, forged leads, edited
text) is unchanged. The remedy names the key; the kit README's Steps by pin and RELEASE-NOTES say when to set it.

## Traps

- It loosens a guard, so a fable reader reviews it before the push (DEC-529).
- An older engine refuses a key it does not know: every machine of a repo moves together.

## Read first

- `src/context_engine/guards.py`
- `docs/runbooks/release.md`

## Log

- 2026-12-31a (claude-code/opus-5.6): closed: Built in 971356eb: [guards] agent_amend_from gives a repo's own first day of the ban; a date after today is a lint failure, not a refusal. Reviewed by fable (ship) and an independent verifier (pass). The remaining gap, a date later than the amendments it is for, is CE-408
  residual risk: none

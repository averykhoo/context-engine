# Sprint ranking, 2026-12-20a (fable)

FROZEN 2026-12-20 (session 2026-12-20a). Transcribed from .scratch/2026-12-20a/sprint/fable-ranking.md, a fable ranking agent's proposal for DEC-456; agent analysis, not owner words; a partial read with no second verifier. The coordinator applied its promotes (CE-336 NOW; CE-211, CE-335, CE-298, CE-320 NEXT) and filed CE-338.


Ranked against the charter's milestone "Framework fully built" (G-7; reviewed NEARLY, both exit
criteria met, CE-308 log) and DEC-453 (no rush for 1.0: clean up, let it run). So the sprint is small
engine fixes that adopters and coordinator sessions keep hitting, each finishable by an agent with a
targeted `gate run --tests`, since the whole gate waits for a quiet machine.

## 1. The sprint

NOW (1):
- **CE-336** (S/M) refuse demote-the-blocker, `task new --pri NEXT` with open deps, `dep add` on a NEXT
  task. G-2: DEC-374 has a write-time refusal on promote only; procedures § Rerank step 2 still says
  "check that by eye". Context from CE-275 is fresh. No owner needed.

NEXT (5, in order):
1. **CE-330** (L) 0.7 contract bump. G-7, the milestone's main item. NEEDS THE OWNER: paused at the
   review of 19 wording calls; nothing an agent can do first. Stays in NEXT (see 2).
2. **CE-211** (M) `commit` counts op-line-named record paths against the gate scope. G-6: cost
   audio-workspace ~90 min on a records-only commit; brief is fully specified (repro first, test,
   sabotage). Makes the code match `gate.py::check_commit`'s docstring, so no contract change.
3. **CE-335** (M) `commit` takes only op lines naming a path it carries. G-3: trap struck 3x on
   2026-11-26c. Same files as CE-211 (`working.py::Engine.commit`, `commit.py`): same agent or after it,
   never in parallel. FLAG: see call (a), it changes behaviour the 0.6 contract sentence describes.
4. **CE-298** (S/M) clean close step 7 runs the readers by tool (AC-223). G-3, US-25. Both deps
   (CE-267, CE-309) are closed, so it is unblocked; it was in NOW on 2026-12-11a. No owner needed.
5. **CE-320** (S) `gate run` with git off PATH misreports the ledger. G-6 (python-peass feedback);
   cause verified in `gate.py::_ignored`, the fix is named in the brief. No owner needed.

Bench, first in when a slot frees: CE-337 (S, G-6, CE-325 follow-up, context fresh), CE-193 (M, G-6:
"let it run a while" is what produces adopter feedback; read-only on the other repos), CE-312 then
CE-313 (M each, G-2, US-31/32; CE-313 depends on CE-312, so CE-312 enters NEXT first, DEC-374).

DEC-374 check: none of the six has an open dep (CE-298's are closed); read from `task list`.

## 2. Demotes out of NEXT

None. **CE-330 stays in NEXT**, first. Reason: HOLD items are never read by a rerank and drop out of
the standup, and this is the one item the milestone turns on; five tasks today wrote hand-over notes
into its log (CE-280, CE-275, CE-325, CE-334). Its cost is one of five slots, and slots are not the
constraint this sprint (CPU is). Alternative in call (b).

Moves into HOLD, proposed (each with the comment naming what releases it):
- **CE-271** LATER -> HOLD: its code landed 2026-12-18a; what is owed is a RELEASE-NOTES line under a
  `## 0.7` section that does not exist yet. Released by CE-330's integration. G-7.

Everything else at LATER and SOMEDAY: keep where it is. The contract riders CE-207, CE-228, CE-229,
CE-262, CE-302, CE-305 and CE-214 are all named in CE-330's plan
(`.scratch/2026-12-11a/contract-07/plan.md`) and close with it; they need no slot of their own. G-7.

## 3. Proposed drops and closes (owner)

- **CE-331 close as done, not a drop**: its log says all three parts landed (ed964d9 contract-why.md,
  1961c99 test and route, 750f02b site pages); what is left is the 0.7 wording, which is CE-330's.
  A verifier should confirm the three commits before `task close`.
- **CE-94 drop** (rules cite the incident that justified them, DEC-47, your words): P22 and
  `principles-why.md` (CE-334, DEC-454) now give every rule a backstory stored apart, which is most of
  what CE-94 asked for. What P22 does not carry is an `INC-n` record kind, the back-fill from
  FRAMEWORK-v0.5, and "retire a rule whose incident can no longer happen". Drop, or keep only that
  last part as a smaller task.
- **CE-256 retire** (article ideas, "how I vibe code"): serves no charter goal; § Rerank says such an
  item is flagged. It is your own note, at SOMEDAY, and costs nothing there; drop only if it lives
  elsewhere.

## 4. Calls I am unsure of (owner)

a. **CE-335 before or with 0.7?** The 0.6 contract says `commit` "takes this session's op lines still
   uncommitted". CE-335 narrows that, so shipping it before CE-330 makes the contract sentence false
   in every adopter until the bump. Options: build now and carry the sentence in CE-330 (my pick, the
   trap is live); or hold it as a CE-330 rider.
b. **CE-330 in NEXT or HOLD while it waits on you?** I kept it in NEXT for visibility. If the 19
   wording calls will wait weeks, HOLD frees a slot (CE-337 takes it) and is released by your review.
c. **INV-284 has no open board item.** The `test_commit.py` timing flakes and the whole gate owed
   after the manual-mode split are named only by closed CE-325 and the op log. CE-211 and CE-335 both
   work in that test file, so the flakes will muddy their targeted runs. File a task (S/M, G-2) and
   put it ahead of CE-211? I would.
d. **62+ commits unpushed.** Not a ranking item, but each sprint task adds to one push whose whole
   gate has not run since the split. A quiet-machine window for `gate run --push` before CE-211 and
   CE-335 land would keep a red result attributable.
e. **CE-308** (review the milestone, then plan 1.0): left at LATER per DEC-453. If "let it run a
   while" has an end date, that date is what releases it; say so and it can go to HOLD with it.
f. **CE-47** (trim CLAUDE.md; needs you to read the diff): left at LATER. It is cheaper after the 0.7
   contract lands, since the trim is against what the contract carries. The plan does not name it.

## Limits of this read

Read: charter, procedures § Rerank, `task list` (all tiers), `task show` for 17 items, and the plan
grepped for rider ids. The other LATER and SOMEDAY items were ranked on title and tier only; the
machine was slow (two reads ran past 120 s), so I did not open every brief as § Rerank step 1 asks.
CE-331's and CE-271's "landed" status is from their logs, not from the commits.

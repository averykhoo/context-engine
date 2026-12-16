# Loop engineering article vs the framework, 2026-12-15

FROZEN 2026-12-16 (session 2026-12-16a). Source: Jon Williams, "Principles of Loop Engineering", 2026-12-14,
https://jonathannen.com/principles-of-loop-engineering/ (read in full on 2026-12-15 by curling the raw HTML; WebFetch
returned only a summary). Sessions 2026-12-15d and 2026-12-15e asked what the framework can take from it, what the
framework has that the article lacks, and whether merging principles would lose detail. These are agent findings, not
owner words, and nothing here is decided. The article's full text is not kept here because this repo is public: re-fetch
it from the URL (a local copy may remain in `.scratch/loop-engineering/raw/`, which is throwaway).

Sections, in order: (1) where the framework disagrees with the article (coordinator, 2026-12-15); (2) the full read of
the article and the cross-check of the first read (sonnet reader); (3) what the framework has that the article lacks,
and the merge analysis rule by rule (sonnet reader); (4) the first read (reader, 2026-12-15d), kept for the record: its
point 3 and its automerge claim are corrected in (2).

## 1. Where we disagree with the article (coordinator, 2026-12-15)

The first two were checked against the article's text; the others are a reading of the agents' notes.

1. **Shipping a known regression.** The article builds on "tolerance for a level of regression", corrected later by
   revert or "forward-only correction", and maximises throughput (T = C/(1-A)). P19 and DEC-22 never push a known
   regression: a green gate and the owner's permission come first. This is the deepest difference: the article trades
   correctness for throughput; the framework spends owner attention (P8) on correctness up front.
2. **When the tool breaks.** The article's andon: "stop the line when a PR goes wrong, and fix the tool before carrying
   on". US-11 and manual-mode do the step by hand, then fix the engine. A middle way: finish by hand, but file the engine
   fix as a baton before any other work.
3. **Who maintains the harness.** In the article a human edits prompts, skills and lint rules, and "the loop cannot
   rewrite its own instructions". Here agents edit FRAMEWORK.md as they build (DEC-19), and their rule changes are
   PROVISIONAL decisions the owner reviews afterwards; only `contract.md` is guarded (G-D0). An agent can loosen a rule
   in FRAMEWORK.md, provisionally, before anyone sees it. This is the one most worth a decision.
4. **Duplication vs one home (mild).** The article lets agents "repeat code for longer than DRY would allow" for
   parallelism; P1 insists on one home per statement. P1 is about records and docs, the article about code, so this is
   scope more than conflict.

Not disagreements: the article skips gradual backpressure (we have no backpressure on unverified work at all); its
reviewer on a different model matches our builder/verifier tiers; it prunes harness hooks as models improve, which P6's
"way out" allows but we never do.

Candidate takeaways (from sessions 2026-12-15d and e): a new backpressure rule (bound what the next stage has not yet
verified); a stop-all switch with automatic triggers (e.g. a merge-conflict count); a narrow "independent evaluator"
umbrella over §6.6 and P14 only, keeping both verbatim; the after-action review built as a closed loop (the article's
"the second change is the one that matters"); a cold-read verifier tier for small tasks; a periodic pruning pass.

## 2. The article in full, and the cross-check

### "Principles of Loop Engineering" (Jon Williams, jonathannen.com, 2026-12-14): full read, 2026-12-15

Source: raw HTML fetched with curl (34,783 bytes; tag-stripped text at raw/page.txt, 3,996 words incl. CSS noise). WebFetch alone returned only a summary, so the curl copy is the first-hand text. I saw the whole article: intro, 9 sections, 5 footnotes. Author's setting: his product "Pyn", one monorepo, ~100-200 PRs/day.

#### 1. Structured summary

Thesis: Loop engineering designs loops where AI works autonomously, evaluates results and corrects, repeatedly. It needs (1) a clear, ideally measurable goal and (2) tolerance for a measured level of regression, with ability to test, control and revert. "The goal isn't absolute, it's meta-stability." (Not slow march to perfection; also avoid local maxima.)

Principles, in article order:
1. Backpressure: stop making PRs when the queue is full. Slow end (the human reviewer) tells the fast end to wait; cap open PRs at L per loop and pause at L.
2. Avoid cycles: one owner per output, else agents oscillate (A changes X, B reverts) and burn tokens. Loops form a DAG.
3. Close the loop: shipped features with no feedback are open loops; they collapse at a cliff, not gradually.
4. Give loops a purpose: one measurable purpose each; no "mega loops"; agents have tunnel vision.
5. The codebase is the harness: instructions, bots, DBs, MCPs, review live in the monorepo, so fixes compound.
6. A loop has to be able to subtract: if no loop can remove code, the loop is incomplete.
7. Slow feedback makes a loop unstable: the later the measure, the more to revert.
8. The loop cannot rewrite its own instructions; another loop (a supervisor) can.
9. Stop triggers and a kill switch: a number that pauses the loop, and a manual stop.

#### 2. Core parts in detail

#### Framing
- Goal must be "directly or indirectly measurable or observable". Systems must be "adaptable" more than "strictly correct at a moment in time".
- Regression is tolerated if you "understand the consequence and you can measure it", plus revert, or forward-only correction.
- Principle 9 later says the two stop triggers "are the tolerance for regression ... written as a number the loop can check" (ties framing to P9).

#### 1 Backpressure
- Motive: no point making a PR when 500 are queued; deep backlog invites conflicts, "logjam".
- Mechanism: limit L of open PRs per loop; reaching L pauses that loop. Each loop has its own L (bugfix, patching, monitoring, FIXME loops "would each fill the queue by lunchtime"). Hit rate depends on how fast PRs clear.
- Footnote 1: more sophisticated gradual backpressure exists, "not warranted for my cases".
- Automerge is "my goal, but it's not absolute. Not everything should automerge."
- Formula: T = C / (1 - A); C = review capacity per period, A = automerge ratio.
- Numbers: day with 100 PRs = 23 automerged + 77 by hand: 77/(1-0.23)=100. Going to 200 came from improving automerge, not more review; he reviewed less. Footnote 2: at 60% automerge the same 77 reviews carry ~190 PRs/day. Footnote 3: his goal is 10 detailed reviews a day.
- As A -> 100%, review stops being the limit; other bottlenecks dominate: CI/CD speed, users' ability to absorb changes. High A gives "flex" so you are not "shackled to the system 24/7".

#### 2 Avoid cycles
- "A feedback loop is cyclic by nature. The cycles to avoid are the ones between loops, in write ownership and dependencies."
- DAG: outputs flow downstream, not back.
- Easy case: keyword-research loop is the only writer of keyword data; others consume. "Standalone research assets" are a good start.
- Hard case: coding agents; "You can have lanes, but guaranteeing ownership is harder." Fallback: track merge conflicts as a proxy; at a threshold the loop pauses.

#### 3 Close the loop
- Open loop = feature shipped, no feedback. Many engineers "built one half" from "an obsession with shipping".
- Dream: tie to value/revenue, but "a long bow"; start with trusted measures, usage and bugs; layer more later.
- Example: at Pyn an agent reads PostHog session recordings, finds problems and fixes them with the review bot. Cases: user changed something, went back, saw stale data; user could not log in because the error message did not appear.

#### 4 Purpose
- Single measurable purpose. "Agents have tunnel vision": change plus docs in one loop gives verbose comments on minor changes.
- Docs loop: scheduled runner, takes a small batch of recent changes, reads the whole feature first; never saw the tasks, "no stake in any of them"; purpose is the whole support site.
- Some loops temporary/intermittent: performance as its own loop, since per-change focus misses it (local maxima/minima).

#### 5 Codebase is harness
- "compounding interest": harness grows with the codebase. Harness here = systems and processes (not the coding UI): e.g. automerge: an evaluator sorts each PR by "how many eyes it needs"; a separate agent grades how far the PR description can be relied on.
- Bots ship with markdown, databases, MCPs, all in one monorepo with the product; code review too. "An agent that changes the product can change the harness the same way."
- After a fix, agents check it worked and instructions change: look for similar issues and keep them out of new code. "A bug fix fixes one bug. A change to the instructions applies to every change after it." Second change "is the one that matters".
- Starts by hand: "one of the most important human inputs"; half his day goes to the harness; slow at first, pays back more with each model release.
- Limit stated: only part self-improves (support docs, patching, customer-reported bugs run without him); "a human still sets the macro direction".

#### 6 Subtract
- Loops should remove code: deprecate, refactor, clear TODOs. Engineers automated feature shipping; cleanup does not fit a busy backlog.
- Refactor first: shared utilities and global styles "hurt parallelism"; let agents repeat code longer than DRY allows, refactor pass later, as its own loop.
- Old backlog (bug picked up a dozen times) is "stale inventory"; let the system clear it.
- Harness too: each model release moves mistakes, so "a hook that was essential last quarter is noise this quarter"; he deletes tools as readily as he builds them.

#### 7 Slow feedback
- Control theory: delay raises instability risk; also depends on gain (size and frequency of corrections).
- Layers: (a) lint from a PostToolUse hook after every file write, error messages written as prompts, before any PR; (b) build: CI at January was ">13 hours of builds" at 100 PRs/day; 10 minutes -> 90 seconds over weeks; bigger win was contention/queuing (fewer runners, less queueing). Footnote 4: a third of that was the agent listing checks it ran (tsc, lint, unit tests) in a git trailer; PR build skips those, main reruns all. (c) cold read: an agent that has not seen the PR description describes the change from the diff; a judge grades agreement. "Each time a PR got stuck we looked into it and corrected the sequence that led there." PRs graded C or worse: 33% (Sep) -> 15% (Oct) -> 8% (Nov). Footnote 5: PRs shrank (median 106 -> 37 changed lines); size-matched it is 28%, 13%, 10%.
- Rollbacks and tests also feed back; "be mindful of how long user loops can really take".

#### 8 No self-rewrite
- "... But a supervisor loop can rewrite subordinate instructions." Principle 5's instruction changes obey this: changing loop differs from following loop.
- Same separation: PR reviewers did not write the PR and "the review runs on a different model"; cold read uses diff and codebase alone; docs loop.
- Human also rewrites: on seeing a repeated mistake in review he changes the prompt, skill or lint rule.

#### 9 Stop triggers / kill switch
- Triggers already given: open-PR limit; merge-conflict threshold. Automerge triggers: evaluator holds architecture, security, interface changes for the human; a PR the cold read grades below A cannot automerge.
- Kill switch = manual stop; Toyota andon cord, "pull so a problem got fixed at the source and not passed downstream". His version: "stop the line when a PR goes wrong, and fix the tool before carrying on."
- Also: cheap deploys and easy rollback "give you the confidence to push harder".

#### 3. Cross-check against report.md (earlier read)

Note: report.md itself lists the 9 correctly; the coordinator's list in the task is what is imprecise in places.
1 Backpressure: AGREE. Evidence: cap L open PRs, pause; T=C/(1-A).
2 Avoid cycles: AGREE (one owner, DAG, merge-conflict proxy with pause threshold).
3 Close the loop "(fix the sequence that caused a failure)": IMPRECISE. P3 is feedback on what ships from usage and bugs (PostHog recordings). "Corrected the sequence that led there" is in P7 (cold read, stuck PRs). report.md's own line for 3 is right.
4 One purpose: AGREE (docs loop example, temporary perf loop).
5 Codebase is harness: AGREE; flattened: the point is instructions change after a fix, not only "lint".
6 Subtract: AGREE; includes pruning obsolete harness hooks per model release.
7 Fast feedback: AGREE with cold read. Imprecise detail: the judge grades agreement between agent-from-diff and the PR description; also three layers (lint hook, build, cold read) not just one.
8 Can't rewrite own instructions: AGREE, but "supervisor" and "reviewer on a different model" are two separate examples; also the human edits instructions.
9 Stop triggers + kill switch: AGREE (andon).
Automerge goal: IMPRECISE. It is "my goal, but it's not absolute"; some PRs (architecture/security/interface) never automerge; A is a ratio to raise, tied to the throughput formula.

#### Missed or flattened
- Framing: meta-stability, tolerance for measured regression, revert or forward-only correction; goal measurable.
- Backpressure: per-loop L; gradual backpressure deliberately skipped (fn1); human review target of 10 detailed reviews/day; at high A the bottlenecks move to CI and user absorption; "flex" so the human is not on call 24/7.
- Open loops collapse at a cliff, not gradually (P3); "obsession with shipping"; start with trusted simple measures.
- Agent "tunnel vision" as the reason for one purpose; docs loop has no stake in the tasks.
- Refactoring as own loop, tolerating duplication over DRY for parallelism; stale backlog as inventory.
- Control theory: gain as well as delay; queuing theory (CI contention) matters more than raw build time; build time numbers (13h, 10 min -> 90 s).
- PostToolUse lint with error messages written as prompts.
- Cold-read grade also gates automerge (below A cannot automerge); C-or-worse rate numbers with size-adjusted footnote (confound: PRs shrank 106 -> 37).
- Automerge evaluator: "how many eyes" per PR, and a separate agent grading how far the PR description can be relied on.
- Human work: half his day on harness; start by hand; human sets macro direction; only a carve-out is self-improving.
- Deploys cheap, rollback easy, to push harder. Stop at the source (andon): fix the tool before carrying on.

## 3. What the framework has that the article lacks, and the merge analysis

### Framework side of the loop-engineering comparison (2026-12-15)

Article (jonathannen.com/principles-of-loop-engineering, fetched 2026-12-15) has 9 principles: backpressure, avoid cycles
(one owning loop per asset), close the loop (feedback from production), one measurable purpose per loop, codebase is the
harness, a loop must be able to subtract, slow feedback is unstable, the loop cannot rewrite its own instructions
(supervisor loop does; "reviewer != author"), stop triggers and a kill switch. Earlier notes: `.scratch/loop-engineering/report.md`.
All FRAMEWORK refs below are `docs/framework/FRAMEWORK.md`, grepped to exist 2026-12-15.

#### Part A. What the framework has that the article lacks

#### A1 Owner intent and provenance (article: NONE as a theme; it has no human-intent layer)
- Intent layer, charter/stories/criteria/chain (§3): NONE. Owner words recorded verbatim (§6.2 item 1 "Record it verbatim, now"), append-only, hash-stamped; criteria define correct; guarded chain goal->story->criterion->test (DR1).
- P3 stable ids never reused: NONE. Citations survive; one id form.
- P4 provenance (who / when / how known READ|REASONED|UNVERIFIED): NONE.
- P8 owner attention scarcest; "who decides" test (reversibility first), PROVISIONAL decisions, arbiter, ask rationing, `last_asked`, "later is never an answer" (§5.3): NONE (article only says route arch/security to a human). Owner digest (§5.6): NONE.
- Intake §6.2 and decision recording §6.5 (actor vocabulary, `ruled_by`, an agent call never reads as owner agreement): NONE.
- Deviation register (§3.5), residual-risk register (§7.4): NONE.
- P14 honesty norm (criteria/goldens never edited to pass): WEAK (article's "cannot rewrite own instructions" is adjacent, not the same: this is about oracles, not instructions).

#### A2 Records and drift (article: NONE; it treats the repo as harness only)
- P1 one home per statement; P2 change mode + liveness; P5 derived numbers generated, measured ones dated; P6 cap the growing dimension, "give every component a way out"; P7 schema+cap+guard per component; §2.1 separations; §4 drift catalogue DR1..DR11 with guards: NONE as a systematic method. P6 "way out" is WEAK-YES to article 6 (subtract).
- P13 behaviour claims checked against code, not decision log: NONE. DR3 "no guard catches this" (semantic falsehood): NONE.
- P21 extension without editing the core; kit replaced whole at a pinned version (§8.0): NONE.
- P18 maintainability (F.A.M.E.): NONE.

#### A3 Session continuity (article: NONE)
- P15 design for an agent with no context (stamped with what it is true for): WEAK (article 5 "codebase is the harness" is the nearest).
- P9 skip what is recoverable, never what would be lost; P10 evidence into a tracked file the same hour: NONE.
- Working state §5 (orientation note + one-session banner, board NOW/NEXT, batons, pause records, ledger with receipts, abandoned-session detection §5.5 rule 1): NONE.
- Procedures §6.1 start, §6.3 clean close ("close eagerly"), §6.4 pause, §6.9 bootstrap, §6.10 humans outside the procedures, §6.11 housekeeping (three tiers, "carries out intent already recorded, never forms new intent"): NONE.
- §6.13 rollback close (no stash/reset/revert; undo is new commits, op log never rolled back): NONE (article has a kill switch, not a safe undo).
- §6.14 rerank (the sprint): NONE. §6.12 AAR "a first note, not a design": WEAK for article 3 (close the loop), and the framework itself says it is unbuilt.

#### A4 Safety and assurance (article: article 9 only)
- P17 design for safety, hierarchy of controls eliminate > reduce > collective > individual, residuals to the register, design review with declared threshold (§5.2): WEAK (article 9 is one control, the kill switch).
- P16 by-hand fallback for every programmatic process: NONE.
- P19 green gate is the whole release decision; a human-only check is a gap: NONE (article wants auto-merge, but no gate-completeness rule).
- P20 no check believed until seen to fail (sabotage, `Sabotage:` trailer, G-T5 mutation): NONE. Article never grades the graders' checks.
- Guard-the-guards (P7: floors with ratchet, extractor headroom, "each guard's docstring says what it does NOT check"): NONE.

#### A5 Several writers and delegation (article: article 2 only)
- P11 delegate reading, disjoint ownership: YES (article 2, one line).
- P12 concurrency normal, commit by path, no stash: WEAK (article 2 is about loops oscillating, not a shared tree).
- §5.5 rules: session key minted under a lock, banner write only if unchanged (`banner.set(text, seen)`), engine commits by path under the lock, op-log union merge: NONE.
- §6.6 roster, tiers by cost, build ladder, `escalated:` ladder sonnet->opus->fable->owner, size floor, `## Open calls`, one-capped-reader rule: NONE.

#### A6 YES (one line each)
- Article 1 backpressure: PARTIAL (NEXT cap on questions §5.3; `[housekeeping] max_writes` G-W10; NEXT at most five §6.14).
- Article 2 avoid cycles: YES (P11, §6.6 disjoint file ownership).
- Article 3 close the loop: WEAK (P20/P13 and §6.12 AAR unbuilt; no post-ship measure).
- Article 4 one purpose: YES (§6.6 one agent per task, one check per agent; research repos "direction plus measures" §3.3.1).
- Article 5 harness in the codebase: YES (P1, P15, P16, runbooks).
- Article 6 subtract: YES (P6 way out, §6.7 demotion, §7.3 archive, §6.11).
- Article 7 slow feedback: WEAK (G-V1 gate runs only when code changed; `gate run --tests`; write-time refusal P7).
- Article 8 no self-rewrite: YES in practice (contract.md replaced whole, G-D0; P14; §6.6 verifier never the worker), not stated as a principle.
- Article 9 stop triggers/kill switch: WEAK (`## Kill bar` §5.2, pause §6.4, `session.abandon`, push owner-gated P8); no automatic stop on a metric, no stop-all.

#### Part B. Merge candidates

Method: for each source rule, text is quoted above (P-numbers) or in the cited section; "obligations" list what the rule carries; LOST = what the proposed one-line merged wording would drop.

#### B1 "One owner per asset" (proposed to subsume P11, P12, §5.5, kit-owns-contract G-D0, operation-owns-field)

Proposed wording: every mutable asset has exactly one writer-role; others only propose; lint fails a write by a non-owner.

| Source | Obligations/exceptions/rationale it carries | Kept by merge | LOST or distorted | Fits? |
|---|---|---|---|---|
| P11 "Delegate reading to save context; parallelise building only when file ownership is disjoint. Judgement stays with the session." Because: context is spent reading; builders sharing files undo each other | (1) delegate reading, verdicts not dumps; (2) coordinator rule, every task above size floor to a subagent; (3) disjoint ownership for builders, no fan-out on a dependency chain; (4) agents audit, session decides; (5) housekeeping-write exception (typed, logged, revertible `hk_` ops, only carrying out recorded intent, never forms intent; audit-only for irreversible deletes) | only (3), the disjointness half | (1),(2),(4),(5) and the context-saving rationale; the "no fan-out on a dependency chain" rule is about ordering, not ownership | PARTLY: the half after the semicolon only |
| P12 "Concurrency is normal, and running sessions in parallel is a goal to build toward." Because: in a shared tree, anything that moves every uncommitted change at once moves another session's work too | working-state files safe with several writers (§5.5); commit by path; never `git stash`; re-check `git status` before commit; another session's commit can absorb files | none of the mechanics | the goal (parallelism is wanted, not just survived); the git-operation bans; the stash rationale. Ownership does not tell you what to do with a SHARED asset (the tree, the banner, the op log) which has several legitimate writers | NO: it is about making multi-writer safe, the opposite of single owner |
| §5.5 rules for several writers (5 rules) | key minted under lock; banner written only if unchanged (optimistic concurrency, `banner.set(text, seen)`); batons keyed by session, any session may `baton.done` with evidence; engine commits by path at milestones; locks (G-V3); worktree recommended | none | all of it. §5.5 is explicitly many-writers-one-asset (banner, ledger, op log): shared assets with compare-and-set, the reverse of one-owner. Rule 3 lets ANY session close a baton | NO |
| Kit owns contract.md (G-D0 "fails when it differs from the installed engine's `kit/contract.md`", §8.0, P21 "kit is replaced whole") | repo's own rules go outside the kit markers in CLAUDE.md; `CLAUDE.md` wins where it narrows | the owner/non-owner split | the two-zone file (owner zone and repo zone in one file); the narrowing precedence; version pinning; why (upgrade loses edits, repos drift) | YES, clean instance |
| Operation owns field (CLAUDE.md Rules: "Never hand-edit what an operation owns: `body_sha`, `type`, `id`, a board item's `state`, `status`, `pri`, `deps`, `moved`, `updated`; a story's or decision's text above `## Amendments`"; §0.2 "Hand edits stay legal ... the gate's lints catch what they break"; G-W7) | tool-owned frontmatter; hand edits legal but linted (not impossible); amendments as the only append path | owner/non-owner | "hand edits stay legal, lint catches" (the merged wording says lint FAILS a write; actual design allows it then reds the gate); append-only exception (`amend`) is a controlled write by a non-owner | YES, but the writer-role here is a tool, not a role |

Distortions: "others only propose" is false here: owner's stories are written by the coordinator verbatim (§6.2), amendments by anyone via `amend`, batons closed by any session, `ask answer` by the coordinator for the owner. "Lint fails a non-owner write" is not what P7/§0.2 say (write-time refusal plus lint at rest; hand edits tolerated). It also drops P2's four change modes (replaced / append-only / generated / stamped), which are finer than owner/non-owner.

VERDICT B1: DON'T merge. UMBRELLA only for the true instances, not for P11/P12/§5.5. Proposed wording, placed beside P2 (change mode) as a corollary, not above P11/P12:
"Every mutable asset names who may write it and how (P2). Where one writer-role owns it (a kit file, a tool-owned field, a builder's file set), a write by another role is refused at write time and re-checked by lint; a hand edit stays legal and is caught. Where an asset is shared by design (banner, ledger, op log, the working tree), §5.5's rules govern instead."
Keep verbatim: P11 (all five obligations), P12, §5.5, G-D0 text, P21 kit bullet, CLAUDE.md "operation owns" line. The only cross-ref to add: "P11's disjoint-ownership clause is an instance." Article 2 supports P11's ownership clause only.

#### B2 "Independent evaluator" (verifier-is-never-the-worker §6.6, P13, P14, P20, planner's open calls to fable)

Proposed wording: no loop grades its own output or edits its own rules; evaluation and rule change belong to a different role, where possible a different model.

| Source | Obligations/rationale | Kept | LOST or distorted | Fits? |
|---|---|---|---|---|
| §6.6 "to verify, it sends another agent, never the one that did the work, and the work a commit, a push or a record write carries is verified that way first"; roster: verifier "another agent than the one that did the work; a skeptic by default", most tier; fixer is not the verifier; "a verifier split" is a doubt trigger | different agent; skeptic default; most tier; pre-commit/push/record-write scope; coordinator makes final call by reading the report not files | different role | the model-tier rule (verifier on the MOST tier, builder usually on READING tier: a different tier is by cost design, not independence); skeptic stance; the scope list; coordinator's final call | YES, core instance |
| P13 "Behaviour claims are checked against the code, never against the decision log." | the source of truth for a claim is code; decisions say what was MEANT | nothing | everything: it concerns WHAT is checked against (code not records), not WHO checks. A same-role reader can violate it; an independent one can too | NO |
| P14 "criteria, goldens and oracles are never edited to make a test pass." Because: a test edited to agree with the code no longer checks it. Default: code is wrong; changing a criterion is a decision with an actor | oracle immutability by the party under test; default blame; decision with actor | the "do not edit own rules" half | the default-assumption rule; the route (decision with actor, P8); applies even with ONE agent and no second role | YES (self-edited oracle), partly |
| P20 "No check is believed until it has caught a regression, real or injected." | sabotage; read the failure not the exit code; record `Sabotage:` trailer; unkillable check is a finding; applies to a verifier's claim too | none | nearly all: it grades the CHECK, which a separate evaluator would itself need (who evaluates the evaluator?). It is evidence-based, not role-based, and is satisfied by the same agent injecting a fault | NO (orthogonal: it is the meta-check) |
| Planner's open calls to one arbiter (§6.6 build ladder, "never by the planner", briefed with plan and calls alone, capped output, at most one per task, `escalated: planner->fable`) and "When in doubt, escalate" | doubt triggers (close call, underspecified, verifier split); cost: fable only as one capped reader; PROVISIONAL `ruled_by`; owner as last resort | different agent | this is ESCALATION, not grading: it decides an unsettled call, not an output; model is chosen by cost/strength | NO / weak |

Distortions: "where possible a different model" misstates §6.6: independence there is agent identity plus tier, and fable use is restricted ("never fan out", "unless the owner asks"), so the model clause would conflict with the cost rule. Also adds a rule (separate rule-changer) that the framework does not state; it holds only in effect (contract.md via G-D0, criteria via P14).

VERDICT B2: UMBRELLA, narrowly. Candidate wording as a new principle sitting after P14: "The party that produced an output or an oracle does not grade it or change it. Verification is by another agent (§6.6); an oracle is changed only by a decision with an actor (P14); a check is trusted only after it has failed on purpose (P20); a claim about behaviour is checked against the code (P13)." Keep verbatim: §6.6 coordinator and roster text, P13, P14, P20 with all bullets, §6.6 ladder and escalation. P13, P20 and the arbiter are cross-references, not members; do not claim "different model". Article 8 maps to the first two clauses only.

#### B3 "Bounded in-flight work" (NEXT cap, `[housekeeping] max_writes`, review threshold, size floor)

Proposed wording: every producer has a declared cap on unverified output and pauses at it.

| Source | Obligations/rationale | Kept | LOST or distorted | Fits? |
|---|---|---|---|---|
| NEXT cap on owner questions (P8: "standing owner questions are bounded by the NEXT cap (§5.3)"; §5.3 "the NEXT cap bounds how many questions are being pressed at once"; §6.14 "NEXT at most five") | rationing the owner's attention; promotion to NEXT obliges raising in chat one line each, `asked:` receipt proves it; `last_asked`, overdue after 5 sessions/7 days, G-W8 refuses close; "later" never an answer | cap + stop | triage before raising; receipts; reminders; the cap also applies to tasks (NEXT holds five); the rationale is the OWNER's attention, not agent output | YES, true backpressure (reviewer = owner) |
| G-W10 `[housekeeping] max_writes` ("No budget by default ... a run whose plan is over it stops before any write and asks, and the owner may tell it to write anyway (`--anyway`)") | optional, with provenance (G-D9); counted and measured; no default because sizes vary | cap + pause | "no budget by default" and the override by the owner's word; measurement role | PARTLY: it is a safety valve on a deterministic script, not unverified agent output (tier-0 calls no model) |
| Design-review threshold §5.2 (declared `review: [record-kind, guard, write-op, git-loss, long-lived, shipped]`; review required before NOW) | risk-triggered, declared not computed; below threshold needs none (P8) | none | it is a gate on RISK, not volume; no counting of in-flight work | NO |
| Size floor §6.6 (at most 2 files and 30 changed lines, no test added, no framework paths, no new refusal/guard/kind; under it: direct edit plus one read-only review, FAIL lifts above floor) | decides process weight by diff size and kind; exempt from coordinator rule | none | cost/ceremony rule (skips planner and builder ladder); caps size of ONE task, not number outstanding | NO (inverse: below the floor, less control) |

Distortions: "pauses at it" is wrong for the floor and the threshold (they route, not pause). "unverified output" fits only the NEXT cap in spirit and none of them literally counts unverified output. What actually bounds unverified output here: the gate before commit (P19), verifier before commit/push/record write (§6.6), G-W8/`asked:` receipts, one task per commit. The article's real gap (cap on open unverified work per agent/loop) is NOT filled by any of the four.

VERDICT B3: DON'T merge the four. Do ADD a new rule (the article's backpressure) rather than relabel: "Producers bound what the next stage has not yet verified (open tasks in flight, unmerged commits, questions pending). Only the NEXT cap and `max_writes` exist today." Keep all four sources as-is, cross-referenced only from NEXT cap and `max_writes`.

#### B4 Other groupings I find more natural

1. P3 + P4 + P5 + P2 (record integrity: stable ids, provenance, derived-vs-dated numbers, change mode). Merge loss: P3's id form/prefix table and reservation rule, P4's who/when/how-known triple, P5's four number forms. Verdict UMBRELLA ("a statement can be traced and its age told"), sources verbatim.
2. P7 + P19 + P20 + P14 (assurance chain: guard exists, runs in the gate, has failed once, oracle not edited). Loss if merged: P7's room/write-time/at-rest triple, guard-the-guards bullets, P19's human-only-check-is-a-gap rule and owner sign-off exception. UMBRELLA; the "caught a regression" clause is already P7's parenthesis.
3. P9 + P10 + P15 + P16 (nothing lost, nothing unreadable, nothing unrecoverable). P15 already says it is "the reason for P4, P5, P9 and P10 and P12", so an umbrella above P15 exists. UMBRELLA only; P16's by-hand fallback and P9's never-skip list are distinct.
4. P17 + P18 (already paired as a checklist "Use:" paragraph) and P6 + P21 (growth/extension caps). Already grouped; no change.
5. P1/P6/P21 vs P18 pull is stated in P21 itself; do not merge.

#### Overall recommendation
No MERGE (replace) for any group. B1 and B2 as narrow UMBRELLAs (B1 only for kit/field/builder-set instances; B2 only for verifier + oracle edit), B3 DON'T. Source rules keep their full text because each carries obligations the merged lines drop (B1: P12's whole goal and §5.5's compare-and-set; B2: P13 and P20 are about evidence, not role; B3: nothing counts unverified output).

## 4. The first read (2026-12-15d)

### Loop engineering (jonathannen.com) vs this framework -- 2026-12-15
Article claims (9): backpressure (cap open PRs L; throughput ~ C/(1-A)); avoid cycles (one owning loop per asset, DAG, conflict count as proxy);
close the loop (shipped change needs feedback); one measurable purpose per loop; codebase is the harness (a fix also updates instructions/lint);
loops must subtract (deprecate, refactor, delete stale harness); slow feedback destabilises (lint on write, "cold read" judge, record checks in a trailer);
loop cannot rewrite own instructions (supervisor can; reviewer != author, different model); stop triggers + kill switch (andon cord; route arch/security to human).
Classification
1 Backpressure: PARTIAL. NEXT cap on owner questions (FRAMEWORK P8, 5.3), housekeeping `[housekeeping] max_writes`. No cap on open/unverified work per loop or agent count.
2 Avoid cycles: ALREADY (P11, 6.6 disjoint file ownership; contract "tasks that touch the same files go to one agent"). Missing: conflict-count tripwire.
3 Close the loop: PARTIAL. P13/P20, AAR 6.12 stated as "a first note, not a design"; CLAUDE.md "open idea, not built". No post-ship measure.
4 One purpose: ALREADY (6.6 roster: one agent per task, one check per agent; task size floor).
5 Codebase is harness: ALREADY (P1, P15, P7 "every rule that matters has a guard", P16, 7.5 runbooks, plugin skills).
6 Subtract: ALREADY mostly (P6 "give every component a way out", 6.7 demotion, 6.11 housekeeping, 7.3 archive, record.retire). Missing: harness-tool pruning as models change.
7 Fast feedback: PARTIAL. `gate run --tests` changed-only, G-V1 only-when-code-changed. No cold-read judge; no write-time lint inside agent loop beyond engine write checks.
8 No self-rewrite: ALREADY (contract.md replaced whole, G-D0 fails on edit; "criteria never edited to pass", P14; verifier never the worker, 6.6; opus verifier over sonnet worker = different model). Not stated as a general principle.
9 Stop triggers/kill switch: PARTIAL. review triggers (5.2 `review:` list), `## Kill bar`, P8 push stays owner's, pause 6.4, session.abandon. No manual stop-all / no automatic pause on a loop metric.
Contradicted: none found. Article's automerge goal is NOT APPLICABLE-ish: here pushes are owner-gated by design (P8, DEC-22 in CLAUDE.md).


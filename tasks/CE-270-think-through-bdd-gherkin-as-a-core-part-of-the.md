---
type: Task
id: CE-270
title: Think through BDD / Gherkin as a core part of the engine (US-26)
brief: Design call only, no build; Fable's opinion first; criteria (AC-n) and G-T5 are the likeliest overlap
pri: SOMEDAY
state: closed
deps: []
goals: [G-2, G-7]
source: session 2026-12-02a
created: 2026-12-02
moved: 2026-12-22d
updated: 2026-12-22d
status: deprecated
closed: 2026-12-22d
---

Think through whether BDD / Gherkin should be a core part of the context engine (US-26). This is a design question; build nothing yet.

## Questions

- What would Gherkin replace or join? The candidates are criteria (`AC-n`, docs/criteria.md), story text, the sabotage rule (DEC-11) and the planned G-T5 (mutation per criterion).
- Should a scenario be a record kind (OKF markdown with Gherkin in the body), or `.feature` files the engine indexes?
- How do scenarios bind to tests in a repo of any language (G-6)? Consider pytest-bdd, behave, cucumber-js, or a language-neutral "claimed by" link like criteria have today.
- Who writes scenarios: the owner, an agent from the owner's words, or both? Where does the owner's verbatim text stay (append-only stories)?
- Cost to the four adopted repos, and the migration path for existing criteria.
- What makes it "core" rather than an optional kind?

## Fable's opinion

Date: 2026-12-02. Read: US-26, CE-270, docs/charter.md, docs/criteria.md (head), FRAMEWORK §3.2, §3.3, §8.2
(G-T1..G-T7), context.toml `[guards]` and the Criteria/Tests routes, kit `context.toml.template` `claim`,
`src/context_engine/guards.py::claim_sites`. Nothing written outside this file.

## 1. Recommendation: optional, as a criterion form. Not core, and not a new component.

**Main reason: the framework already has it, in the right place.** FRAMEWORK §3.2: "Templates belong to
criteria: BDD scenarios follow the Gherkin template (§3.3)". §3.3's table makes the criterion's form depend
on the kind of project: product/app = BDD scenario; library/algorithm = property; port = parity; research =
direction plus measures; formal = theorem. Gherkin is the row for apps. Making it core would overturn that
table and fight G-6 (every repo, whatever its language or shape): of the five repos, only audio-workspace is
an app. This engine is a library (criteria are properties, ~200 `AC-n` rows), intervals and zanzibar are
algorithm/index repos, adhoc is research (§3.3.1, where pass/fail criteria are replaced outright).

What it joins or replaces:
- **Criteria:** joins. A Gherkin scenario is one way to write a criterion's text; the row, `from`, status
  vocabulary and G-T1/G-T2/G-T6 chain stay as they are.
- **Stories:** never. §3.2: the owner's input is free prose and "the agent never rewrites the owner's prose
  into one [template]" (P9, principle 1). Gherkin must not become a second owner-words channel.
- **Sabotage (DEC-11) and G-T5:** orthogonal, replaces neither. Gherkin says what a test should check; it
  says nothing about whether the step definitions bite. A scenario bound to hollow steps is DR7 exactly.
- **G-T5:** unaffected; mutation per criterion works per `AC-n` whatever the row's prose shape.

**Main risk:** scenario rot and ceremony. The known BDD failure mode is feature files that read well, bind
through brittle step regexes, and drift from the code while staying green (DR3: semantically false prose
naming only live things, which no guard catches). Second risk: agents paraphrase owner words into
Given/When/Then and the scenario, not the story, becomes what gets read.

## 2. Shape, if adopted (optional form)

- **`.feature` files the engine indexes, not a record kind.** A table cell cannot hold a multi-line
  scenario, and a Gherkin record kind would duplicate what every BDD runner already parses. The criteria
  table row keeps the one-line title, `from` and status; the scenario body lives in
  `tests/features/<slug>.feature`, each scenario tagged with its id.
- **Binding (G-6, language-neutral):** the tag is the claim. `claim_sites` already scans every file under
  `[guards] tests` regardless of extension, and the kit's default `claim` regex matches `criterion: AC-n`,
  so a tag `@criterion:AC-7` (or a `# criterion: AC-7` comment) in a `.feature` makes the row claimable
  today with **zero engine change**. The runner (pytest-bdd, behave, cucumber-js, godog, SpecFlow) is the
  repo's business, run by the repo's own gate; the engine never executes scenarios. `manual` criteria
  keep their driver `@scenario` declaration (§3.3), which is the same idea.
- **Who writes:** the agent, from the owner's words, as for every criterion today (inform and proceed,
  §3.3). The owner's words stay verbatim in the append-only story; the scenario carries `from: US-n`.
  If the owner dictates a scenario, it is filed as a story like any other prose and a criterion derives.
- **Engine work, at most:** a line in §3.3 and the kit template comment saying `.feature` tags are
  claims; optionally `criterion new --feature <path>` to append a tagged scenario stub. No parser, no
  dependency, no new kind, no new guard.
- **What would make it "core":** lint requiring the Gherkin form (G-T2 accepting only tagged scenarios).
  That is the thing to refuse: it costs every non-app repo a runner and a step layer against principle 4
  (less context per procedure) and G-6.

## 3. Cost and migration

- **This repo:** nothing to migrate. Property rows stay; the criteria doc already has its form.
- **intervals (16 rows), zanzibar (7):** wrong form for their kind; cost is zero if optional, a runner plus
  step definitions each if core.
- **adhoc:** research; §3.3.1 replaces criteria with direction and measures. Gherkin does not apply.
- **audio-workspace (50 rows, app with a Python server and node side):** the only natural fit, and the
  one place a cost is worth paying: one `.feature` per live story for new criteria; old rows untouched.
- **Migration path for existing criteria, everywhere:** none required. Ids never change (P3); a row may
  gain a scenario behind it when its test is next touched. No bulk rewrite.

## 4. Smallest experiment

audio-workspace, one session, one live story with 3-5 criteria not yet `tested`. Write them as one
`.feature` tagged `@criterion:AC-n`, bind with pytest-bdd on the server side, run the repo gate and
`context-engine lint`, sabotage one step red (DEC-11). Measure:
1. Did the owner read the `.feature` and correct something the AC table row would not have surfaced? (The
   only thing BDD buys is an owner-readable spec; if the owner does not read it, it buys nothing.)
2. Lines and tokens per criterion (row + scenario + steps) against a plain test claiming the row.
3. Did G-T2 see the tags with config only (no engine change)?

**Kill bar:** no owner correction within two sessions, or steps costlier than the tests they replace, or
an engine change needed to bind: Gherkin stays as it is now, one named form in §3.3, nothing built.
**Pass:** write the `.feature` convention into §3.3 and the kit template comment; still optional.

## Open calls

- Whether to build even the small `criterion new --feature` helper, or leave it config-only after a pass.
  I lean config-only: it is one tag line an agent can type.
- Whether the experiment should run on the node side (cucumber-js) instead, to test G-6 harder. Server
  side is cheaper; node proves more. Owner's call on which matters.

## Read first

- docs/stories/US-26-*.md
- docs/criteria.md (head)
- FRAMEWORK.md, the criteria and guard sections (G-T*)

## Log

- 2026-12-22d (claude-code/opus-5.6): rerank: no exit criterion needs it; the fable opinion US-26 asked for is in the body, only the owner's answer is left
- 2026-12-22d (claude-code/opus-5.6): closed: settled by DEC-468: Gherkin is an optional form for criteria, not core; nothing to build now
  residual risk: none

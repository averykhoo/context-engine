# Reader trial: does a scoped brief make a reader's answers reliable (CE-389, 2026-12-26)

ACTIVE-PLAN until its results are in, then frozen.

Agent findings, not owner words. Asked for in SAID-49. The method, briefs and rules down to § Results were committed
before the first run.

## Method

- **Questions, key and files** are those of `ask-files-trial-2026-12-25.md` (CE-361): 10 questions at commit `8e026359`.
- **Arms**, all on Sonnet, two runs of each question (20 answers an arm):
  - **bare**: a `context-engine:reader` subagent given the question and the file names;
  - **scoped**: the same, with the brief below added;
  - **top 3**: CE-361's tool (branch `lane/w4-ask`: one call, no tools, whole files sent, each quote checked), given the
    same brief and told to return at most 3 places, then how many more it saw and what it did not check.
- **The briefs were written blind**: an agent that saw only the questions and file names wrote why it is asked, what the
  answer is for, which kinds of exception to check, and what to leave out. The coordinator read them for leaks.
- **Readers work in a copy** of that commit without its git history, CE-361's task or the ledger. Each transcript is
  checked for a read outside the copy; an answer after one is void and run again. Both reader arms get the same output
  rule: at most 300 words, a `file:line` for each claim.
- **Grading.** For each question the 6 new answers and CE-361's 3 (its Sonnet tool twice, its direct read once) are
  shuffled and graded together, without their arm, against the key and the code. A second grader then tries to refute
  every answer graded correct. The verdicts are CE-361's: misleading, wrong, missed, correct; the worst that applies.
- **Top 3 on a find-every question** (Q1, Q4) cannot hold every fact: an answer that says more exist is missed, one that
  claims to be complete is misleading. The arms are also compared without Q1 and Q4.

## Rules, fixed now

- **An arm passes** as in CE-361: over its 20 answers none misleading, at most 2 wrong, at most 5 missed.
- **Scoping helps** if the scoped arm has at least 3 fewer answers that are not correct than the bare arm, or passes where
  the bare arm fails. A smaller gap is reported as no difference shown.
- If scoping helps, a short rule for briefing a reader is proposed for `fan-out.md`; otherwise none is.
- If top 3 passes, whether to bring the tool back is put to the owner; otherwise it stays dropped.

## The briefs

**Q1 Which files that already exist in a repo can `init` change, and when?**

- Why: We are about to run `init` in a repo that has been in use for a while, and its owner wants to know what will be touched.
- Used for: Telling the owner which files to back up or review first. A missed file hurts most; a file wrongly listed costs less.
- Look out for: whether each file is created, edited or replaced; whether that depends on its present content, on a flag, or on a repeat run; whether anything is changed indirectly, by a helper or another command.
- Leave out: files that are only ever newly created, the content of templates, and how the code is organised.

**Q2 With `--skip-settings`, can a broken `.claude/settings.local.json` make `init` refuse?**

- Why: A user's local settings file has a syntax error they cannot fix today, and they plan to pass `--skip-settings` to get past it.
- Used for: Deciding whether to recommend the flag or to have the file repaired first. A wrong yes or no sends them into a failed or half-finished setup.
- Look out for: what exactly the flag skips; whether the file is still read for any other purpose; the order of checks and writes; whether different kinds of broken (unparseable, wrong shape, unreadable) behave differently; whether other options matter.
- Leave out: what the settings contain when healthy, and other reasons `init` may refuse.

**Q3 Is a green `gate run --tests` run enough for a commit, a push, and `gate status --require code`?**

- Why: A builder has run only the tests for its own change, got green, and asks whether it can now commit and push.
- Used for: Writing the instruction builders will follow. Saying enough when it is not lets untested code through; the reverse wastes a long run.
- Look out for: answer the three uses separately; whether configuration, the set of files changed, the tests named, or later edits alter each answer; whether another option or another recorded result changes what the status check accepts.
- Leave out: how tests are executed, output formatting, and advice on which tests to choose.

**Q4 Find every refusal that is specific to `gate run --tests`.**

- Why: We are writing a troubleshooting table for agents whose targeted test run was turned away before or instead of giving a result.
- Used for: Each refusal becomes one row with its trigger and remedy, so a missing one hurts most, and a general refusal listed as specific misleads.
- Look out for: refusals raised in helpers as well as the main path; combinations with other flags; bad, empty or unusual arguments; dependence on configuration or repo state; whether something is a real refusal, a warning, or a failed run.
- Leave out: refusals that apply equally to every gate run, and ordinary test failures. Quote each message briefly with its symbol.

**Q5 If files change while the gate runs, is the run wasted?**

- Why: Several agents share one working tree, and someone may save a file while a long gate is under way.
- Used for: Deciding whether everyone must stop editing during a run, or whether a run must be repeated. Trusting an invalid result hurts most; needless repeats cost time.
- Look out for: which files count and which do not; what is compared and when; whether the kind of run, its result, or a flag changes the outcome; what becomes of the result; what the user is told.
- Leave out: how to schedule agents, and performance of the gate itself.

**Q6 What may `[engine] commit` be, and what do `true` and `false` mean?**

- Why: A maintainer is editing the config by hand, is unsure what this setting accepts, and wants to pick a value.
- Used for: Setting the value and documenting it in one line. A wrong meaning would make the engine commit when it should not, or leave writes uncommitted.
- Look out for: the full set of accepted values and types; the default when the key is absent; whether different values can mean the same thing; what happens to an invalid value; whether anything else can override the setting.
- Leave out: other keys in the same section, and how commits are carried out in detail.

**Q7 Can the plugin's PreToolUse hook block a tool call, and what happens when the engine is missing or crashes?**

- Why: A team is considering installing the plugin on machines where the engine may not be set up properly, and fears it could freeze their agents' work.
- Used for: Deciding whether the plugin is safe to roll out. Wrongly calling it harmless, or wrongly calling it blocking, would each lead to a bad decision.
- Look out for: treat a normal run, a missing engine and a crash as separate cases; whether the launcher and the hook behave differently; exit codes, output and timeouts; whether the tool, its input or the configuration matters; whether failures are visible.
- Leave out: the plugin's other hooks, except where they share this path, and installation steps.

**Q8 Does a green CI run from a pull request count, and what if a re-run fails after a success?**

- Why: A commit has several CI runs, some started from a pull request and one re-run, with mixed results, and we must say whether it is cleared.
- Used for: Deciding whether to push that commit onward. Accepting a run that should not count hurts most; rejecting a good one costs a wait.
- Look out for: answer the two parts separately; which properties of a run are checked before it counts; how several runs or attempts for one commit are ranked; whether unfinished or cancelled runs differ; whether configuration changes any of this.
- Leave out: how the workflow file is written, and how to start or watch runs.

**Q9 Who waits for a long gate, and what may a builder run?**

- Why: A coordinator is about to hand a code change to a builder agent, and the full gate is known to take a long time.
- Used for: Writing the builder's instructions and assigning the waiting. A wrong assignment wastes time or leaves the change without a usable result.
- Look out for: whether roles differ (coordinator, builder, watcher, verifier); whether the length of the run, the machine, or the stage of work changes the rule; what is allowed, required or forbidden; any stated exceptions or limits.
- Leave out: the reasons and history behind the rule, and general delegation advice.

**Q10 Would removing MCP servers make a subagent start much cheaper?**

- Why: Subagents seem expensive to start, and someone proposes disconnecting MCP servers to cut that cost.
- Used for: Deciding whether the change is worth the lost tools. Overstating the saving hurts most, as does treating an estimate as a measurement.
- Look out for: what was measured and what was inferred; the size of the effect relative to the whole start cost; whether agent type, tool loading mode, caching or version changes it; whether tokens and money are treated differently; caveats the document states.
- Leave out: a full breakdown of every other component, and proposals unrelated to MCP servers. Give the figures relied on, with their units.

## Set aside before the start

A first launch of the reader runs came before this file was committed (lint had refused it) and without the brief files.
It was stopped and nothing from it is used.

## Results

Not run yet.

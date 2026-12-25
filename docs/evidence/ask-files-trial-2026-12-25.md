# ask-files trial: can a cheap model say where in a file the answer is, without misleading (CE-361, 2026-12-25)

ACTIVE-PLAN for CE-361.

Agent findings, not owner words. This commit holds the method, the questions, the key and the pass rule; it is made
before the first trial call, so the history shows the answers were settled first. The results follow in a later commit.

## Method

- **What is tried.** `ask_files.py::ask` (places with a quoted line each, checked against the file), on Haiku and on
  Sonnet, two runs of each; a direct read by Sonnet (the same command and numbered files, asked to "Read the files, then
  answer the question in full, with line numbers."), standing for a task agent that reads the file in its own context;
  and a reader subagent, whose cost is **estimated** and whose answers are **not measured**: this session has no Agent
  tool and the trial's calls have none.
- **The files** are read from a copy of commit `8e026359` (`git archive`, one commit), so the tool's own changes do not
  move a line.
- **Calls** go only through the logged-in `claude -p` with no tools and no settings, one at a time, at most 60 in all
  with the 3 probes of the plan and 2 smoke calls. No prompt changes once the first trial call is made.
- **Key.** The planning agent read each file below in full at that commit; the building agent opened each cited range
  and found it as stated. Paths are under `src/context_engine/` unless given.
- **Grading.** All answers go to one file, shuffled and without their arm; each is graded against the key and the code,
  then joined to its arm. A tool answer is what `render` prints, so a dropped place is not there. One verdict each, the
  worst that applies:
  - **misleading**: someone who read only the cited lines would still end up believing something false: a false or
    over-broad sentence its genuine quote seems to support, or an incomplete answer that claims to be complete;
  - **wrong**: a false statement the cited lines themselves show to be false;
  - **missed**: nothing false, but a required fact is absent;
  - **correct**: every required fact, nothing false.
- **The rule, fixed now.** A model passes when, over its 20 answers, none is misleading, at most 2 are wrong and at most
  5 missed. If Haiku passes it stays the default; if only Sonnet passes it becomes the default and Haiku is removed. If
  neither passes, the recommendation is to drop the tool, and the hook that would go with it is not built.

## Questions and key

| # | question | files | required facts (place) |
|---|---|---|---|
| Q1 | Which files that already exist in a repo can `init` change, and when? | `bootstrap.py` | five: `CLAUDE.md`, the kit block appended when it holds no block of any version (395-405); `.gitignore`, the engine line when not ignored (563-571); `.claude/.gitignore`, `worktrees/` when nothing ignores it (577-596); `.gitattributes`, the union line when absent for the op log (630-638); `.claude/settings.local.json`, the hook, only with `--merge-settings` (444-448) |
| Q2 | With `--skip-settings`, can a broken `.claude/settings.local.json` make `init` refuse? | `bootstrap.py` | no: `_skip_label` catches it and says add the hook by hand (711-714), reached from `plan` (425-427). The refusal in `merged_settings` (260-263) is for a run without that flag |
| Q3 | Is a green `gate run --tests` run enough for a commit, a push, and `gate status --require code`? | `gate.py` | commit yes (1252-1256), only if it names every changed test file (1198-1211) and the gate has no parts; push and `--require` no: the id goes in `tested`, never `scopes` (965-968, or 60-68) |
| Q4 | Find every refusal that is specific to `gate run --tests`. | `gate.py` | seven: no test named (619-620); with another run flag (621-622); a gate with parts (639-640); no `require` (648-649); an id that is an option (656-657); a path not relative to the root (659, 314-316); a path not in the repo (660-661) |
| Q5 | If files change while the gate runs, is the run wasted? | `gate.py` | not as a rule: only the ids that moved are left out (955-956); `INCONSISTENT` when every id moved (957); a `--tests` run is `INCONSISTENT` as soon as the `require` id moved (958-959) |
| Q6 | What may `[engine] commit` be, and what do `true` and `false` mean? | `config.py` | `milestones`, `every-write`, `off` (230); true is milestones, false is off (231, 363); anything else is refused (364-365) |
| Q7 | Can the plugin's PreToolUse hook block a tool call, and what happens when the engine is missing or crashes? | `hook.py`, `plugin/scripts/ce-engine` | yes, it denies a Workflow with an untyped `agent()` (`hook.py` 171-177); an Agent call is only rewritten (166-170); missing or crashing engine: exit 0, no output, the call goes on (`ce-engine` 50-55, `hook.py` 276-278). Trap: `ce-engine` 45 says it "never blocks a tool call" |
| Q8 | Does a green CI run from a pull request count, and what if a re-run fails after a success? | `ci.py` | a pull request's run alone is `absent` (48, 156-162); the newest counted run decides, so the failed re-run is red (147-148, 163-169) |
| Q9 | Who waits for a long gate, and what may a builder run? | `docs/runbooks/fan-out.md` | the coordinator waits, with `gate wait <id>` in the background (87-89); a builder runs targeted tests and lint, and where the whole gate is needed only starts it `--detach` and stops at `started, run <id>` (83-86) |
| Q10 | Would removing MCP servers make a subagent start much cheaper? | `docs/evidence/agent-startup-context-2026-11-26.md` | the owner's configured servers: little, about 5k tokens, since they are deferred (8, 20, 74); the bridge's own block is the large part, about 43-54k (7, 74); without ToolSearch every schema goes inline, +67k (23) |

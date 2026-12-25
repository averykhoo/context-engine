---
type: Task
id: CE-361
title: 'ask-files: a bare cheap model answers questions about files with checked line ranges, and a hook stops big whole-file reads'
brief: 'Provisional: kept only if the trial shows its answers are not misleading'
pri: NOW
state: closed
deps: []
goals: [G-6]
source: session 2026-12-22d
created: 2026-12-23
moved: 2026-12-25b
updated: 2026-12-25b
status: deprecated
closed: 2026-12-25b
---

The owner asked about Spotify's `shunt` plugin (https://github.com/spotify/portal-ai-plugins/blob/main/plugins/shunt/README.md, README read 2026-12-23, code not read). It blocks whole-file reads over 350 lines and sends the files and a question to a cheap model. It needs Spotify's Portal, so only the idea is taken. The owner's yes and their condition (not if the answer is misleading or wrong) are in the decision this task's Log names. Provisional: it stays on only if the trial below holds up.

Design as put to the owner:

- **`ask-files`**: a question and some paths go to one bare `claude -p` call, Haiku by default, Sonnet by a flag. No tools, no CLAUDE.md, no plugins, a one-line system prompt, the existing Claude Code login (no API key).
- **It is a locator, not an authority.** It returns line ranges, the exact quoted line and one sentence each. The script checks that each quote is at its line and marks or drops one that is not. The caller reads those lines before relying on them.
- **A hook** stops a whole-file read above a limit in the top-level session, and names the two ways on: read a section, or `ask-files`. Files that must be read in full (HANDOFF, the contract, owner words) are exempt. Whether subagents get it too is to be decided: the owner's words are about an agent reading a whole file in the middle of a task.
- Not taken: shunt's code-writing half.

Measured 2026-12-23, one question on `src/context_engine/bootstrap.py` (848 lines, 49 KB), Claude Code 2.1.335, flags `--model haiku --tools "" --strict-mcp-config --setting-sources "" --no-session-persistence --system-prompt ... --output-format json`: an empty call costs about 650 input tokens; the question 23,650 input and 2,393 output tokens (1,886 of them thinking), $0.0059 at list price, 15 seconds. An ordinary subagent starts at about 40k (CE-259). All five line ranges and quotes were right, but one conclusion was wrong: it said a single case changes an existing file, and missed the `.gitignore` and `.gitattributes` appends.

Done when:

- both parts exist, each with a by-hand fallback, and each can be switched off;
- a trial on about 10 real questions from past sessions compares total cost and correct answers for `ask-files` on Haiku, on Sonnet, a direct read and a reader subagent, and its table is in a tracked file;
- the owner has seen the result before it is on by default in other repos.

## Traps

- A correct quote does not make the conclusion right, and nothing in the output shows what was missed: "find every case" questions need grep or a full read.
- Not for verification, for editing, or for owner words.
- A file the agent will need in full anyway is paid for twice.
- Files sent are untrusted input to the bare call: keep it without tools.

## Read first

- `plugin/hooks/`; `docs/runbooks/fan-out.md`; CE-258 and CE-259 for the start costs

## Log

- 2026-12-22d (claude-code/opus-5.6): Filed from DEC-476 (owner). Provisional; not started: DEC-472 holds new work until the move to the other machine.
- 2026-12-25a (claude-code/opus-5.6): Survey of Spotify's shunt code (read, not run), to check this build against before it merges. Its hook passes offset 0 as a targeted read, checks only the first file, lets sed, awk, compound commands and anything with a pipe or redirect through, blocks head -100, and allows silently when jq is missing. Its worker is told to cite line numbers but is sent none. Its benchmarks measure size only, never correct answers or the worker's cost. Ideas to keep: stderr apart from the JSON, unparseable or empty output is a failure, the answer is dropped if the requested model was not the one used, a size ceiling, tests against a stubbed CLI.
- 2026-12-25a (claude-code/sonnet-5.6): Trial, corrected (docs/evidence/ask-files-trial-2026-12-25.md), as correct/wrong/misleading/missed: Haiku 8/1/3/8, Sonnet 16/2/2/0, direct read 9/1/0/0; the reader subagent's cost is estimated and its answers not measured. Neither model passes; the second score under DEC-503 changes no verdict. Recommendation: drop ask-files; the hook is not built. The tool and the raw replies are on branch lane/w4-ask at d54bedb3, not merged. Not checked: a real Read hook, a reader subagent. A kept tool would need the backtick and bare-file-name parser faults fixed and a new trial. Stays open for the owner's word.
- 2026-12-25b (claude-code/opus-5.6): Dropped on the owner's word (SAID-46, the answer to: can CE-361 be closed as dropped). Neither model passed the trial (docs/evidence/ask-files-trial-2026-12-25.md); no tool and no hook is on main. The tool and the 50 raw replies are on branch lane/w4-ask at d54bedb3, to try again with a better cheap model.
- 2026-12-25b (claude-code/opus-5.6): closed: dropped on the owner's word: neither cheap model passed the trial
  residual risk: none

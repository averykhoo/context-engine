# CE-392 plan: structured session close

FROZEN 2026-12-27 (session 2026-12-27d): CE-392 closed; below, the plan as it stood

ACTIVE-PLAN (CE-392), session 2026-12-27d, 2026-12-27. By an opus planner. The format is version 2: the entries before it are version 1 (SAID-54).

Checked on Claude Code 2.1.358, mcp SDK 2.4.1, Linux, 2026-12-27. "Measured" means run here; anything else says so.
The prototypes are not kept.

## 1. What was found first

| Question | Answer | How |
|---|---|---|
| Session id from the CLI | `CLAUDE_CODE_SESSION_ID` is in every Bash child, subagents' too (they get the parent's id). After `/clear` it is the new id | env here; probe with `/clear` |
| Session id from the MCP server | It has the variable, but **stale after `/clear`**: the server process survives and keeps the old id | probe: same pid, old id, while Bash printed the new one |
| A sound id over MCP | Each `tools/call` carries `_meta["claudecode/toolUseId"]`, and the call's line was already in the right transcript when the tool ran (2 of 2). The SDK gives it as `ctx.request_context.meta`; a `Context` parameter stays out of the tool's schema | probe; SDK server run |
| One id, two files | A nested `claude -p` run from a session reused the parent's id under another project folder | happened in the first probe |
| Claude Code version | `CLAUDE_CODE_VERSION` said 2.1.42, the transcript 2.1.358. Read the transcript's `version` | env against lines |
| Repeated usage | 498 message ids over 1203 lines; copies identical. Count each id once | measured |
| Workflow agents | Under `subagents/workflows/<run>/`, with no `finished` key and often `model: "opus"`. Take the model from the message lines | 170 of 209 metas |
| Owner messages | `user` lines with `origin.kind == "human"`, plus `attachment` lines `queued_command` of the same origin (sent mid-turn; none of the 4 was also a user line) | measured |
| Outside every window | 55 of 498 main calls, 11% of main tokens; no agent call | measured |

**Cost at close (measured).** All 110.8 MB, 210 files: 0.39 s. The longest real window (26 h, 14 agents): 0.25 s; a short one:
0.11 s. Two filters do it: skip an agent file whose mtime is before the window; parse only lines holding `"type":"assistant"`,
`"type":"user"`, `"compact_boundary"` or `"queued_command"`. No cache or index is needed. Not measured on Windows.

**Totals agree.** For 2026-12-25b the prototype and a separately written count over every line of every file gave the same
calls and the same four token counts for all three models (Opus: 290 calls, 39,959,139 cache-read tokens).

## 2. Schema

One new key, `close`, on the `session.close` op line, after `mechanical` (`Store._log`'s `extra`). `fields` stays `["kind"]`.

```json
"close": {
  "v": 2,
  "engine": "0.7.0.dev0", "claude": "2.1.358",
  "start": "<HEAD at session start>", "end": "<HEAD just before the close's own commit>",
  "tasks": {"new": ["CE-9"], "closed": ["CE-2"], "changed": ["CE-3"]},
  "gate": {"tier": "targeted", "passed": 1500, "id": "g1/code:...", "last_green": "g1/code:..."},
  "ci": [{"sha": "5c61449", "verdict": "green"}],
  "banner": "kept 2026-12-25a",
  "stats": {
    "main":   {"claude-opus-5-6": {"calls": 31, "input": 64, "cache_write": 101449, "cache_read": 6164073, "output": 34116}},
    "agents": {"claude-opus-5-6": {"calls": 29, "input": 60, "cache_write": 322730, "cache_read": 1369727, "output": 40985}},
    "context": {"start": 143700, "fresh": false, "peak": 245870, "compactions": 0},
    "fan_out": {"n": 7, "by": [["context-engine:verifier", "claude-opus-5-6", 1, 4]], "peak": 4, "unfinished": 0,
                "top": {"type": "context-engine:verifier", "model": "claude-opus-5-6", "calls": 9, "input": 20,
                        "cache_write": 102168, "cache_read": 573129, "output": 9807}},
    "errors": {"tool": 2, "refused": 0},
    "minutes": {"open": 18, "active": 18},
    "owner_messages": 0,
    "partial": false
  }
}
```
Real `stats` for four windows were 395 to 1198 bytes; the op log is 1.17 MB today.

- **Not measured is never 0.** A field that cannot be read is `null`. With no transcript at all, `stats` is
  `{"unmeasured": "<reason>"}`: `off`, `no-session-id`, `no-transcript`, `two-transcripts`, `unreadable`.
- `context.start`: input + cache write + cache read of the window's first main call. `fresh` is true only when no main call came
  before it in the transcript. Only a fresh start is G-1's number: a second engine session in one conversation starts with the
  first one's context (197,367 for 2026-12-27c).
- `context.peak`: the highest such sum, or a compaction's `preTokens` if higher.
- `fan_out.by`: rows of type, model, depth, count. `n` is the agents with any line in the window. `top` has the most tokens, all four kinds added.
- `unfinished`: no `finished: true`, no last reply ending `end_turn`, and not ending on the result of `StructuredOutput` or
  `SubagentHandback`. An agent still running at the close counts here. Not checked: what a killed non-workflow agent's meta says.
- `errors.tool`: tool results with `is_error`, main and agents. `refused`: those of them holding `refused: ... Remedy: `
  (`errors.py::Refusal`), not in `tool`.
- `minutes.active`: gaps between transcript lines, each capped at 5 minutes. A gate that runs 20 minutes counts as 5.
- `partial`: the earliest transcript line read is later than the session's start.
- **Privacy.** A type is kept only when it starts `context-engine:` or its meta says `isBuiltIn`, else `other`: a user's own agent
  name can say what they work on. A model is kept only as its `claude-...` part, else `other`: a gateway's name can hold an
  account id. The Claude session id, paths, descriptions and prompts are never written.
- **Not counted, and FRAMEWORK says so:** the close itself, chat outside the window, and calls Claude Code makes with no
  transcript line (a compaction's own call, for one).

## 3. Where the code lives

- **`src/context_engine/usage.py` (new, about 170 lines, stdlib).** `find(root, tool_use)` gives the main transcript or a reason;
  `measure(paths, start, end)` gives `stats`. One outer `try` turns any exception into `unreadable`: it never fails a close.
- `ledger.py`: `close_data(oplog_text)` gives `{key: close}`, parsing only lines that hold `"session.close"`; `KNOWN = 2`.
- `store.py::Store.log` gains `extra` and passes it to `_log`, which has it already.
- `config.py`: `Working.session_stats: bool = True`. `_PY` has no `bool`, so `WORKING_TYPES` raises `KeyError` on import until it is added.

**Finding the transcript.** `claude_home()/projects/*/<id>.jsonl`, then `<id>/subagents/**/agent-*.jsonl` beside it.
1. Over MCP: the transcript, changed in the last 10 minutes, that holds this call's tool-use id (the server's own id is tried
   first, as the likely file). None found: `no-session-id`, never the server's own id, which may be stale.
2. From the CLI: `CLAUDE_CODE_SESSION_ID`.
3. Two files for one id: the folder named after the repo root (each non-alphanumeric character as `-`); else `two-transcripts`.

`ops.Caller` gains `tool_use`; `mcp.py::make_tool` fills it for `session_start` and `session_close` only.

**Windows.** `start` is the `at` of the session's `session.start` op line, `end` the moment the close counts, before its first
write. Tokens go to the window their message's timestamp is in, so engine sessions sharing one Claude session never double count,
and an agent running across two is split by time (and is in both `n`s).

**`/clear`.** The contract says to keep the key, so one engine session can hold two Claude sessions. `session start` writes the
transcript's id to `<lockfile dir>/sessions/<key>` (gitignored, through `Store.private_dir`), and the close reads that one and its own.
Two `/clear`s in one session lose the middle one, unseen: stated, not solved.

**Compaction** keeps the id and the file (9 in this transcript). A **resume** keeps both too. A **lost container** loses them: `partial` or `no-transcript`.

**Worktrees.** A session started in one has its own project folder; the search is by id, so it is found. **Workflow agents** are found by
the `**`. Not run here: a session in a linked worktree, and an agent with worktree isolation.

## 4. Who reads today's entry, and how each keeps working

The entry stays markdown in the same shape, so old entries parse with the same code. Only `read` and `banner` leave it.

| Reader | Reads | After |
|---|---|---|
| `Engine.orient` (last close), `follows_lines`, `_gate_line` | rows, summary, Still owed, `guards` | unchanged |
| `ledger.py::code_closes`, `carried_green`, `tier` | `guards` | unchanged: `guards` stays in the entry |
| `Engine._ci_green_stop`, `ci_owed_lines`, `_push_recorded_by` | `ci`, `pushed` | unchanged: both stay |
| `hk stamp` | `asked` | unchanged |
| `hk close`, G-W9 (`closed_in_rows`) | `rows` with `(closed` | unchanged: generated rows use that form |
| foreign commits (`foreign_baseline`) | `start head` | unchanged: stays |
| thread, follows, pause resume, `_unsaid_tasks` | links, `tasks` | unchanged |
| **`_banner_kept`, `_banner_cut`, G-W1** | `banner:` | the entry's line if it has one (old, or by hand), else `close.banner` |
| **G-W6 in `lint_working`** | `guards`, `read`, `rows` | `read` is no longer asked for |

A line with no `close` is from before, or made by hand: everything falls back to the entry. A `v` above 2: known fields are read
and orient adds one line, `the close of <key> is format v3; this engine reads v2`. Nothing refuses.
**An older engine on a new entry fails G-W1 and G-W6**, so every machine on a repo moves together: a stamped upgrade step.

## 5. What the engine fills, and what the agent still passes

- `--summary` and `--owed`: as today.
- `--rows`: optional. Left out, it is generated from the session's op lines on board items, and every id on the stub's `tasks:`
  line: `CE-2 (closed); CE-9 (new); CE-3 (open)`. Given, the text is used as today.
- `--guards`: optional where `[gate] require` is set. The tier comes from `gate.py::tier_here`, the text from the covering run's log
  (`gate.py::_last_line`, `1500 passed in 63.3s`). It must still be given when that log is gone, for `red` and `partial` (their
  reason is a judgement), and where no `[gate] require` is set.
- `--ci`: optional where `[gate.ci]` is set. For the push orient lists as owed, the close asks `ci.py::verdict` once; green or red is
  recorded, anything else stays owed. Elsewhere the flag is as today.
- `--read`: accepted and ignored for one release, so an old runbook's command still closes.
- `--asked`, `--pushed`, the banner flags: unchanged.

The entry gains one line: `- **used:** main 6.3M tokens in 31 calls; 7 agents 2.1M in 37; context 144k to 246k`, or `not measured (<reason>)`.
It loses two, and the generated rows and guards are shorter.

## 6. Setting and notices

- `[working] session_stats = true` in the kit template, with a comment: counts only, committed with each close, public where the repo
  is. `false` turns off `stats` alone; tasks, gate and commits are still written. An older engine refuses the unknown key.
- `init`: one line in its output, always: `session closes commit token counts and fan-out counts (never text), public where this repo
  is; [working] session_stats = false turns that off`. In `bootstrap.py`, **which CE-388 is changing now**: do it after that lands.
- `upgrade --dry-run`: no code. It prints stamped release-note steps the pin lacks, and this gets one.

## 7. Text changes

- **FRAMEWORK**: §0's job 3 and §5.1 (the `read:` receipt becomes `context.start`), §6.1 step 6, §6.3 item 2 (what is
  generated, what is passed), §6.9 (init's notice), §7.1 (new: the close's data, its version rule, what is not counted), §8.0.2's
  session row, §8.0.3 (names the `read:` receipt), §8.4 G-W1 and G-W6. No ids of this repo.
- **Runbooks, kit copies byte-equal**: `session-close.md` (steps 2, 3 and 5, and by hand: leave `close` out and keep the
  `banner:` line), `write-oplog.md` (`close`), `lint-g-w.md`, `init.md`, `procedures.md` § Session start row 6 and § Clean close, the
  stitched `manual-mode.md`. `HANDOFF.md` line on `read:`; the kit's too if it has one. Kit README: a short section on what a close records.
- **Clean-close skill**: it quotes `guards` = the gate result verbatim; the gate checks that quote against the runbook.
- **Release note**: one bullet with one stamped step: move every machine's engine together; set `session_stats = false` first if the
  counts must not be public.
- **Criteria** (ids reserved by the coordinator): (a) a close writes `close` with `v: 2` and no agent input beyond summary and owed;
  (b) the counts equal a separate count on a fixture, each message once, only inside the window; (c) what cannot be measured is
  `null` or `unmeasured`, never 0, and never fails the close; (d) no private text or name reaches the line; (e) old entries,
  by-hand entries and a higher `v` still read; (f) the setting turns `stats` off, and init says it is on.

## 8. Slices, in build order

Each is one commit with its own tests green. Slices 1 and 2 are useful alone: counts start to collect.

**1. The counter.** `usage.py`, `tests/test_usage.py` with small invented transcripts (none copied from a real one).

| Sabotage | Test that goes red |
|---|---|
| count lines, not message ids | repeated usage |
| drop the window's end, then its start | a call after the close; a call before the start |
| glob only `subagents/*.jsonl` | a workflow agent |
| take the model from the meta | a meta saying `opus` |
| missing usage key read as 0 | `null` expected |
| let an exception out | a truncated and a reshaped transcript |
| write the raw agent type, then the raw model | `other` expected |
| count a refusal as a tool error | errors split |

**2. The op line.** `Store.log` extra, `session_close`, `session_start`'s private file, the setting, `Caller.tool_use`, `mcp.py`.
Tests in `test_working.py`, `test_mcp.py`, `test_config.py`; `conftest.py` already points `CLAUDE_CONFIG_DIR`
at a directory that does not exist, so no test reads real transcripts; it must also clear `CLAUDE_CODE_SESSION_ID`.

| Sabotage | Test that goes red |
|---|---|
| MCP uses the server's own id | a stale id beside a newer transcript with the call |
| take the first of two files | one id in two folders |
| ignore the private file | a window across a `/clear` |
| ignore the setting | `unmeasured: off` |
| write 0 with no transcript | `no-transcript` |
| measure after the first write | a refused close leaves the op log unchanged |

**3. The shorter entry.** Generated rows, guards and ci; `read` and `banner` leave; `used:` arrives; the two readers fall back; G-W6.
Tests in `test_working.py`, `test_close_tier.py`, `test_ci_verdict.py`, `test_guards.py`, `test_cli_help.py`, `test_housekeeping.py`.

| Sabotage | Test that goes red |
|---|---|
| G-W1 reads only the entry | a new close that kept the banner |
| G-W1 reads only the op line | an old entry; a by-hand entry |
| generated rows leave out a `tasks:` id | G-W6 on the generated entry |
| the tier is written without the run ledger | a targeted run written as `whole` |
| a running CI is written green | the owed line stays |
| refuse or ignore `v: 3` | known fields read, one line said |

A test also pins the new entry shorter than the old for the same close.

**4. Text and notices.** Section 7, `init`'s line, template, criteria, release note. After CE-388 lands. Sabotage: drop init's line;
change one byte of a kit copy; drop the template key.

**5. Proof.** A real close here, then a separate count of the same window; both numbers go in the task's log. A fresh verifier.

Tiers: slices 1, 2 and 4 sonnet from this plan; slice 3 opus (it touches the gate tier); verifier opus.

## Open calls

1. **Chat outside the windows** (11% of main tokens here). (a) Leave it out and say so. (b) Give the next engine session of the same
   conversation everything since the last close: totals add up, but `minutes.open` and the token window then differ, and the last
   chat is still lost. **Recommend (a)** for v2; (b) later changes a meaning, so it would be `v: 3`.
2. **Pauses.** The task says close. A paused session's tokens go unrecorded, since the resuming session has a new key. (a) Closes only.
   (b) The same object on `session.pause`: about five lines and one test. **Recommend (b)**, else totals are quietly short.
3. **Engine version.** `0.7.0.dev0` does not change between commits, so it cannot explain a moved number. (a) As it is. (b) Add the
   commit when pip's `direct_url.json` names one (`upgrade.py::installed` reads that file for a repo's env), else `null`.
   **Recommend (b).** An editable install, as here, gives `null`.
4. **CI looked up at close** adds one network call, only where `[gate.ci]` is set and a verdict is owed. (a) Do it. (b) Keep `--ci` by hand.
   **Recommend (a)**: the task lists CI as engine-filled, and an unreachable CI just stays owed.

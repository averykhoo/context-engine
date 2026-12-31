# The adoption kit

LIVING. How a repo gets the framework (FRAMEWORK.md §6.9, §10, §11). The kit is text: everything here
can be copied by hand, and `context-engine init` copies it for you. Nothing in it is a server or
a process the owner starts: Claude Code starts the engine's MCP server itself, per session.

| Kit file | Goes to | What it is |
|---|---|---|
| `context.toml.template` | `context.toml` | the config, and its schema: every key the engine reads |
| `bootloader.md` | appended to `CLAUDE.md` | the kit block: the `framework:` line and an `@`-import of the contract; then a `## Gate` stub for the repo's own test command |
| `contract.md` | `docs/framework/contract.md` | the framework's rules (its Environment, Gate, Procedures and Rules sections), imported by `CLAUDE.md`; the framework's file, replaced whole on upgrade |
| `HANDOFF.md` | `HANDOFF.md` | the orientation note, with no banner yet |
| `docs/charter.md` | `docs/charter.md` | the charter, goals with `GOAL-n` ids |
| `docs/criteria.md` | `docs/criteria.md` | the criteria table and how a test claims one |
| `docs/ledger/session-log.md` | `docs/ledger/session-log.md` | the empty session ledger |
| `docs/runbooks/procedures.md` | `docs/runbooks/procedures.md` | every procedure's steps in order, the engine command and the by-hand step side by side |
| `docs/runbooks/manual-mode.md` | `docs/runbooks/manual-mode.md` | every engine operation by hand, each step with its why |
| `docs/runbooks/manual-mode/` | `docs/runbooks/manual-mode/` | one file per engine operation (the source `manual-mode.md` is stitched from), each with its why |
| `docs/runbooks/gate.md` | `docs/runbooks/gate.md` | running the gate so its result is true, and the test baselines |
| `docs/runbooks/sabotage.md` | `docs/runbooks/sabotage.md` | seeing every new test, guard or refusal fail before believing it |
| `docs/runbooks/fan-out.md` | `docs/runbooks/fan-out.md` | delegating to agents, workflows, and the build rounds |
| `docs/runbooks/release.md` | `docs/runbooks/release.md` | tag, publish, confirm, and the fresh-user install trial |
| `agents/` | `.claude/agents/` | the plugin's worker and five role types, for a repo or session without the plugin |

`init` also writes the `SessionStart` hook (§ Hook) and creates `docs/decisions/`, `docs/stories/`, `docs/working/`, `docs/evidence/` and
`tasks/` (each with an empty `.gitkeep`), and `.context/` and `.scratch/`
(each carrying its own `.gitignore`, holding `*`). It appends `.context-engine/` (the engine's
environment, § 1) to the repo's own `.gitignore`, creating that file if it is absent, unless a
line there already ignores it. It appends the op log's `merge=union` line to the repo's own
`.gitattributes` the same way, so two branches' op lines merge without a conflict. The close's
housekeeping removes a `.gitkeep` once its directory holds another committed file.

**Agents post engine trouble in public.** The contract has them report it to the GitHub issues of the engine's
repo without asking each time: no personal data or secrets ever, code details only from a public repo, a generic
version from a private one (`docs/runbooks/procedures.md` § Housekeeping, Engine feedback). Tell the owner before
adopting. An owner who wants to be asked first, or wants no posts, says so in `CLAUDE.md`, outside the kit block. A
repo with no GitHub access keeps the text on its own board. A cloud session can post only if it was given the
engine's repo with write access.

## 1. Install and pin the engine

The engine runs from **its own environment** and is pointed at the repo. It is never installed
into the target repo's environment, and the target repo never imports it. **That environment is
`.context-engine/env/` in the repo's root**: a pinned, non-editable install of one engine
ref, kept inside the repo's folder and gitignored. Everything the repo runs lives in the repo, the
engine stays out of the repo's own environment, and a change to the engine's kit reaches the repo
only when its pin moves (§ 4). From the repo root:

```
<python3.12+> -m venv .context-engine/env     # or: conda create -y -p .context-engine/env python=3.12
<engine-python> -m pip install "context-engine @ git+https://github.com/averykhoo/context-engine@<tag-or-commit-sha>"
```

**`<engine-python>`**, the interpreter every step below names, is that environment's:
`.context-engine/env/bin/python` on Linux and macOS (venv or conda),
`.context-engine/env/Scripts/python.exe` for a venv on Windows, and
`.context-engine/env/python.exe` for a conda env on Windows. Tools that launch the engine (the
Claude Code plugin's `scripts/ce-engine`, § Claude Code plugin) first read
`.context-engine/engine-python`, a one-line file naming the interpreter of an engine env kept
elsewhere; it is machine-specific and sits under the gitignored `.context-engine/`, so it is never
committed. Without it they look in `.context-engine/env/` at `bin/python`, `python.exe`, then
`Scripts/python.exe`, in that order. Make it with a Python of the engine's
`requires-python` (3.12 or later), and never with `pip install -e`: an editable install follows
the engine repo's working tree, which is no pin.

**Ignore it:** `.context-engine/` must be in the repo's `.gitignore` before anything is committed,
or a commit can carry the whole environment. `init` (§ 2a) appends the line when nothing there
ignores it yet; by hand, add it yourself. The `.gitignore` is tracked, so every clone ignores the
environment too. **On a clone**, `.context-engine/env/` is absent: rebuild it with the two lines
above, at the ref the first ledger entry names (or the latest upgrade's ledger line, § 4). A
clone made under `core.autocrlf=true` (Git for Windows' default) stales the gate's ids: make it
with `git clone -c core.autocrlf=input <url>`, or fix it as § 2a says. A repo
may copy those two lines, with its ref and its machine's paths, into its own `CLAUDE.md`, outside
the kit markers; one worked on in cloud sessions must, since the plugin reads the ref there (§ Cloud sessions).

**The pin** is two things: the ref in that install line (a release tag once there are releases;
a full commit SHA until then), and the `framework: <major.minor>` line in `CLAUDE.md`, which
must match the engine's major.minor (`context-engine lint` checks, as G-D0, this line, the kit
block's marker version, the block's text and the imported contract). That line never carries `-beta`: whether the
version is a beta is line 3 of `docs/framework/contract.md`. Write the ref into the first ledger entry's summary, so the
repo records which engine it was bootstrapped with.

Register the MCP server as part of setup by installing the plugin (§ Claude Code plugin), which brings it:
restart Claude Code once after the install, and Claude Code starts the server in every session. The CLI is the fallback, and carries every
operation, so until the restart (or without the plugin) run `<engine-python> -m context_engine
<group> <verb>`, with `CE_ACTOR` and `CE_SESSION` set. Only where the plugin cannot be installed,
register the server by hand, once per machine, from the repo root:

```
claude mcp add --scope local context-engine -- <engine-python> -m context_engine.mcp
```

This lives in `~/.claude.json`, not in the repo, because the interpreter path is machine-specific;
restart Claude Code once after it. Do not run it beside the plugin. A repo that did both removes
the hand registration:
`claude mcp remove context-engine --scope local`.
The CLI carries every operation, and FRAMEWORK §11.1 keeps the server out of the framework's
minimum set until the §8.0.3 trial reports. Until a tool call reaches the engine, orient shows an
`MCP server not seen: the plugin is recommended` part; the first call writes `.context/mcp-seen` (in the
lockfile's directory, never tracked) and the part goes. Deleting that file brings it back.

Claude Code gives the server 30 seconds to connect, and under load (a gate running on the same
machine) it has taken 33 to 36 seconds to start (measured 2026-10-14, Claude Code 2.1.280, on
Windows 11), so its tools never appear. The remedy is
`MCP_TIMEOUT` (milliseconds) in the environment Claude Code is started from, for example
`MCP_TIMEOUT=180000`; restart Claude Code after setting it. This applies to the plugin's server
too.

## 2a. Bootstrap with the engine

From the repo root:

```
<engine-python> -m context_engine init --prefix task=<PREFIX> [--prefix kind=P ...] [--keep-transcripts month|year|forever] [--dry-run]
```

The task prefix is the owner's choice, 2 to 5 capitals naming the board (`CE`, `PRJ`): the kit
gives tasks none of their own, so on a repo with no `context.toml` init refuses without it, and
`init --dry-run` warns instead, so ask the owner first. Every other kind takes the standard prefix
(FRAMEWORK P3): `DEC`, `STORY`, `ASK`, `BATON`, `PAUSE`; criteria are `AC-n`. A prefix init takes
is 2 to 5 capitals, never a reserved one (`EXP`, `HAZ`) or another kind's standard one.

`--keep-transcripts` is the owner's answer to how long Claude Code keeps transcripts: ask them
first (§ Keep transcripts longer).

It writes every kit file the repo is missing and prints one line naming what it created and what
it skipped, and says that session closes commit counts (§ What a session close records). It never overwrites a file, and a file it creates is LF whatever the engine's
checkout. It appends `.context-engine/`
to the repo's `.gitignore` unless that already ignores it (§ 1), `worktrees/` (Claude Code's
worktrees) to `.claude/.gitignore`, creating it if absent, unless something ignores them already,
and `<op log> merge=union` (the op log
`context.toml` names) to its `.gitattributes` unless that already gives the op log `merge=union`,
keeping each file's line endings. It appends
the kit block (`bootloader.md`) to an existing `CLAUDE.md` only when no kit block is there (`<!-- context-engine kit <version> begin -->`); a
block from an older kit, or the inline block of a kit from before `bootloader.md` (a block that
holds the rules themselves), is left for the upgrade to replace (§4), never doubled. A `CLAUDE.md`
that already has its own Gate (a level 1 or 2 heading reading `Gate`) keeps it as the one gate:
init appends the kit block without the bootloader's Gate stub, and says so. An existing `context.toml` is
kept if it loads (init refuses one that does not, or one whose prefixes disagree with
`--prefix`), and init then writes only the files and directories that config points at, so it
can be re-run after the config is edited, with no `--prefix`. `--prefix` sets a kind's id series
(`--prefix task=PRJ`): pick prefixes no id already in the repo uses. On a repo with no
`context.toml`, init warns (it never refuses) for each prefix that already appears as an id
(`STORY-7`, `STORY7`) in the files git tracks, naming how often and where first.

**Line endings.** A checkout with CRLF line endings (Git for Windows' `core.autocrlf=true`) is
fine for lint and init, which compare the kit's text line endings aside, but not for the gate:
its content ids (`docs/runbooks/gate.md` § The scoped gate) hash bytes, so a checkout, a merge
or a second worktree that writes CRLF where the engine wrote LF stales a green run with no
change (a false red, never a false green). init, and orient at each session start once the gate is
set, warn where the repo's git config has `core.autocrlf=true` and `.gitattributes` does not pin
`context.toml` `eol=lf`. The fix is per clone: `git config core.autocrlf input`, then once, with `git status --porcelain` empty and no
other session working in the tree, rewrite the files as committed:
`git rm -r --cached -q . && git reset -q --hard`.
The config alone leaves the files CRLF, since git sees them as unchanged. A clone made with
`git clone -c core.autocrlf=input <url>` needs neither step. The owner may instead pin the
whole tree with `* text=auto eol=lf` in `.gitattributes`, committed after
`git add --renormalize .`, but init never writes that line: it renormalises the owner's whole
tree, so it is the owner's call. Never write `* text` without `=auto`: it calls every file text, so git rewrites the
CRLF byte pairs inside a PNG or any other binary and corrupts it. `context-engine commit` refuses such a file and names it.

Then:
1. Fill `docs/charter.md` with the owner (goals get `GOAL-n` ids; the next milestone and its exit
   criteria too).
2. Replace `<this repo's own test command>` in `CLAUDE.md` § Gate (below the kit block) with the
   real one (a `CLAUDE.md` with its own Gate got no stub: check that gate ends with
   `&& context-engine lint`), set `[gate] command` in `context.toml` to that command with a code
   scope (§ 5), so the code gate runs only when the code changed, and read every `provenance:`
   note in `context.toml`. Every number
   you add there (a cap, a budget, a window) needs one as a comment on the number's own line, in
   the form lint (G-D9) checks:
   `# provenance: MEASURED <date, method>` or `# provenance: JUDGEMENT <why>`, then the literal
   words `; wrong if <what would show it is wrong>` (`wrong as above` for a run of lines). A note
   without `wrong if`, or one that cites an example, is red.
3. `context-engine lint` is green. Commit the kit's files by path: the engine commits its
   writes at milestones (FRAMEWORK §5.5 rule 4), but only once `context.toml` is tracked. The
   template's `commit = "milestones"` needs this engine or later on every machine: an older one
   refuses it (write `true` instead until they are upgraded). Register the MCP server (§ 1)
   and ask the owner to restart Claude Code. Then `context-engine session start` opens the
   first session. From then on commit with `context-engine commit <paths>
   -m "<message>"`, which also takes the op log lines that name those paths; a plain `git commit`
   leaves them behind.
4. The first clean close (FRAMEWORK §6.3): `session close ... --banner-file <banner.md> --seen
   none` (`banner show` says `no banner yet`, hash `none`), which also writes the `## Banner
   (<key>)` heading, with the repo's durable lines only (FRAMEWORK §5.1) and no task, question,
   baton or pause ids (lint fails a line naming a closed one, G-W14): a close without a
   banner is refused until the first one exists, and later closes keep it unless a durable line
   changes. The close is a milestone, so the engine has committed it with every write before
   it; commit anything else the close changed with `context-engine commit <paths> -m
   "<message>"`, which takes any write still uncommitted with it.

## 2b. Bootstrap by hand

Copy each kit file to where the table above says, with `bootloader.md` appended to `CLAUDE.md`
(create it if absent) and `contract.md` copied to `docs/framework/contract.md`; add the hook
(§ Hook). Create the empty directories with a `.gitkeep`, and `.context/.gitignore`
and `.scratch/.gitignore` each holding the single line `*`, and add `.context-engine/` to the
repo's `.gitignore` (§ 1) if no line there ignores it, the owner's answer on transcripts to their
own settings (§ Keep transcripts longer), and `<op log> merge=union` to its
`.gitattributes` (created if absent) if no line there gives the op log that. To change an id prefix, edit `prefix`
in that kind's `[kinds.<name>]` table; no two kinds may share one. Then follow steps 1 to 4
above, in the order `docs/runbooks/procedures.md` gives, doing each operation by hand from
`docs/runbooks/manual-mode/` (one file per operation; both copied with the kit). Copy `agents/*.md` to
`.claude/agents/` too, skipping any that exist.

## Hook

A `SessionStart` hook runs `context-engine orient` and Claude Code puts its output in the
session's context at startup, resume, `/clear` and compaction, so the session-start read does not
rest on the agent remembering a rule. `init` writes it to `.claude/settings.local.json`, and
`.claude/.gitignore` (holding `settings.local.json`) beside it when that is absent, unless the
repo's own `.gitignore` already ignores the file; a merge into an existing file does the same, and
every later run that finds the hook with nothing ignoring it says so. With or without the hook,
it also makes that file ignore `worktrees/`, unless something ignores `.claude/worktrees/` already.
The command names this machine's engine interpreter and repo root, so the file is
machine-local, like the MCP registration: each clone runs `init` (or adds it by hand) once.
When the file already exists it holds the owner's permission grants (Claude Code writes them
there), so `init` changes it only with the owner's yes: without a flag it refuses, naming the one
entry it would append to `hooks.SessionStart` (`--dry-run` names it as a warning instead, beside
the rest of the plan); show the owner, then run `init --merge-settings`
(yes) or `init --skip-settings` (no). The merge parses the file strictly (it refuses, untouched,
a file that is not JSON, repeats a key, holds `NaN`, `Infinity` or a lone surrogate, sets
`disableAllHooks`, is hard-linked or read-only, or already runs orient with another command, such
as a moved repo's), keeps every other key and its order, re-reads the file right before an atomic
replace (a grant Claude Code writes in the instant between is lost: no lock is shared with it),
and is a no-op when the hook is there. By hand, add this entry, keeping every other key:

```json
{
  "hooks": {
    "SessionStart": [
      {"hooks": [{"type": "command", "command": "<engine-python>", "args": ["-m", "context_engine", "--root", "<repo root>", "orient"]}]}
    ]
  }
}
```

Both paths are absolute, with forward slashes. The hook runs with no shell (`args` is present: the
program in `command`, its arguments in `args`, nothing quoted), because Claude Code on Windows runs
a shell-form hook in Git Bash only when it finds it and otherwise in PowerShell, where a quoted
program line fails and `"shell": "bash"` is refused (probed 2026-12-10,
`docs/evidence/hook-shell-windows-2026-12-10.md` in the engine repo). An earlier init's one-line
hook (`"command": "\"<engine-python>\" -m context_engine ... orient"`) is that shell form: `init`
names it as running orient with another command; have the owner replace it with this entry. A failing `SessionStart` hook is silent (Claude
Code shows its error to the user only, and the session goes on), so the contract keeps the
by-hand fallback: no orient output in the context means run `orient` and tell the owner.

The Claude Code plugin (next section) carries the same hook with no machine paths in the repo:
with it, run `init --skip-settings`, which then writes no hook. A hook init wrote earlier stays in
charge: the plugin's stays quiet in a repo whose settings already run orient, so orient never runs
twice. It stays quiet only beside a hook that can run on this machine: one whose program (its `command`, with `args` or without) is a file
here (a bare name: on `PATH`) and whose `--root`, when it names one, is this repo; a program or
`--root` naming a variable (`$CLAUDE_PROJECT_DIR`) or starting with `~` is not judged, since the
hook's shell expands it. A stale one (another machine's path in a committed `.claude/settings.json`,
a moved repo or interpreter) would fail silently, so beside only stale ones the plugin runs orient,
its first line naming the settings file and why that hook cannot run: fix or remove that hook. On
Windows (the launcher asks `uname`) it also takes an earlier init's quoted shell-form line, with no
`shell` key, for stale, since PowerShell cannot parse it: orient may then appear twice where Claude
Code does find Git Bash, and the fix is the exec-form entry above.

## Keep transcripts longer

Claude Code deletes its local transcripts after 30 days by default, and with them the record of what
each session did and what it cost. Before `init`, ask the owner how long to keep them: a month, a
year or forever. Say beside the question:
- transcripts are plain text and can hold secrets: whatever a tool read or printed is in them;
- the setting covers every project on this machine, not only this repo;
- it also keeps file history, tool results, plans, debug files and orphaned worktrees as long, so
  they take more disk space.

In a cloud session skip the question: the machine is thrown away, and its transcripts with it.

Then pass the answer: `init --keep-transcripts month`, `year` or `forever` (30, 365 or 9999 days;
`month` is today's default, written down so a later default does not change it). No answer: leave
the flag out.

The flag sets `cleanupPeriodDays` in `~/.claude/settings.json` (in `CLAUDE_CONFIG_DIR` when that is
set), and it is the only thing `init` writes outside the repo. It never shortens a longer value and
changes nothing else in the file. It follows a symlink and names the file it wrote. Before writing
anything, it refuses a file it cannot read or edit safely: not UTF-8, not JSON, not an object, a
value that is no whole number of days of 1 or more, a link to nothing, a hard-linked or read-only file, or
another user's. Without the flag, outside a cloud session, `init` only says when the setting is
absent or the file cannot be read.

**A repo already set up:** `init --skip-settings --keep-transcripts year` (it also writes any kit
file the repo is missing), or by hand: add `"cleanupPeriodDays": 365` to that file. Shortening is by
hand. A value in a project's settings or in an organization's managed settings wins over this one,
and sessions of the Claude desktop app follow their own setting.

## What a session close records

Each session close, and each pause, writes a few hundred bytes of counts on its line of the op log
(`docs/ledger/ops.jsonl`): tokens by model, main session and subagents apart, how large the context grew,
how many subagents ran, tool errors, minutes and owner messages (FRAMEWORK §7.1). Counts only: never a
prompt, a file name, a title or the name of an agent of your own. They are committed with the close, so
**where the repo is public, the counts are public too**. `init` says so, and `session_stats = false` under
`[working]` in `context.toml` turns them off; a close then still records its tasks, gate and commits.

The counts come from Claude Code's local transcripts. Where there are none (another tool, a machine that
lost them) the close says `not measured`, never 0.

## Claude Code plugin

The engine repo is a Claude Code plugin marketplace (`.claude-plugin/marketplace.json`) holding one
plugin, `context-engine` (`plugin/` in the engine repo, its design in the engine repo's
`docs/evidence/plugin-design-2026-10-14.md`). It carries:
- **skills** for the procedures: `intake`, `clean-close`, `rerank`, `pause`, `rollback-and-close`, `resume`,
  `push-and-ci`, `reconcile-foreign-commits`, `housekeeping`, `bootstrap` and `adopt`. Each triggers when its
  procedure starts and points at its section of `docs/runbooks/procedures.md` (`adopt` and
  `bootstrap` at this README too), which stays the source and the by-hand fallback: each line a
  skill adds is quoted from those sections word for word, and the engine's gate fails when a
  quote stops matching. The contract is
  not a skill: it must hold in every session, so it stays in the `CLAUDE.md` import and the hook;
- **the `SessionStart` hook**, running `orient`;
- **three end-of-turn hooks** (`Stop`, `StopFailure` and `Interrupt`), which commit the owner words and
  decisions that wait (FRAMEWORK §5.5 rule 4), each session's under its own key. They say nothing when none
  waits, never block the end of a turn, and wait about 2 seconds at most for the engine lock. When some could not
  be committed, `Stop` tells you; Claude Code drops what the other two say, and orient names the words. An older client that
  does not know `Interrupt` ignores that one: the next turn's end commits the words;
- **the MCP server**, as `plugin:context-engine:engine`: its tools are
  `mcp__plugin_context-engine_engine__<group>_<verb>`;
- **the default subagent type**, `context-engine:worker`: every tool the session has but a Remote
  Control bridge's (`mcp__claude-code-remote`, `Artifact`, `ArtifactComments`, `ArtifactData`,
  `SendUserFile`; naming them is harmless where there is no bridge), with **a `PreToolUse` hook**
  (FRAMEWORK §6.6). An Agent call on `general-purpose`, `claude` or no type starts as
  `context-engine:worker`, at every depth; a workflow script with an `agent()` call naming no
  `agentType` is refused, its message giving the fix. It never grants a call, and does nothing where
  the engine cannot run, so an engine pinned before it leaves every call as it was;
- **five role types**, each a `tools` allowlist of what its role's real work used (FRAMEWORK §6.6):

  | type | tools | model | for |
  |---|---|---|---|
  | `context-engine:reader` | Bash, Read, Grep, Glob, Write, Edit, ToolSearch, TaskStop, WebFetch, WebSearch | sonnet | scout, auditor, planner, ranking agent, install trial, sweep auditor |
  | `context-engine:builder` | Bash, Read, Grep, Write, Edit, ToolSearch, Monitor, TaskStop | sonnet | builder, fixer |
  | `context-engine:verifier` | as the builder, and WebFetch, WebSearch; it commits nothing | opus | verifier, adversarial reviewer |
  | `context-engine:watcher` | Bash, Write, ToolSearch, Monitor, TaskStop | haiku | CI watcher |
  | `context-engine:lead` | Agent and the builder's | sonnet | a task owner that delegates, started through the Agent tool (a workflow agent gets no Agent tool) |

  The reader starts without any `CLAUDE.md`: the repo's with the contract, your own `~/.claude/CLAUDE.md` and
  `CLAUDE.local.md` (`omitClaudeMd`, Claude Code 2.1.271 or later). A rule of yours or the repo's that a reading task
  depends on goes in that task's prompt. For a plan, a ranking, a ruling, a review of a change or an audit against the
  rules it reads the repo's two files itself.

- **the housekeeping agent**, `context-engine:housekeeper` (haiku; FRAMEWORK §6.11): its only tools are the
  server's `hk_run` and `hk_comment`; start it with your session key.
- **the message screener**, `context-engine:quoter` (haiku; FRAMEWORK §6.2): its only tools are the server's
  `msg_list` and `msg_screen`; started with your session key for a long message, or several to
  record at once, it marks private details and tags quotes first. Otherwise the session screens what it records.

  Name a role type as an Agent call's `subagent_type` or a workflow `agent()`'s `agentType`; a caller's `model` wins
  over the type's. `context-engine:worker` stays the default the hook starts an untyped call as, and the
  fallback for a task that needs a tool no role type has (an MCP tool). ToolSearch is in every list so that Monitor,
  TaskStop and the web tools are loaded when a task needs them (`select:<name>`), their names alone costing a
  start about 3k less than their definitions. On Windows the role types
  have no PowerShell tool and run `powershell.exe` from Bash instead.

The hook and the server run **this repo's pinned engine**, never one shared across repos (a kit
change made for another repo would turn this one's lint red): the plugin's `scripts/ce-engine`,
started through `git` (which runs it with the `sh` git ships, so one entry works on every OS),
takes the interpreter named on the one line of
`.context-engine/engine-python` if that file exists (an engine env kept elsewhere), else the one in
`.context-engine/env/` (`bin/python`, `python.exe` or `Scripts/python.exe`). When neither is there,
the hook says so in the session's context and the server does not start. In a repo with no
`context.toml` the hook does nothing, except as a cloud session starts (§ Cloud sessions).

Commit this in `.claude/settings.json` to enable it for every local clone (a cloud session: § Cloud sessions). It enables the plugin and does not install
it: each clone must still install it (since Claude Code 2.1.349 an interactive session does not load an enabled
plugin nobody installed). Orient names a missing install when it can read Claude Code's install list, and
otherwise gives the command as a hint:

```json
{
  "extraKnownMarketplaces": {"context-engine": {"source": {"source": "github", "repo": "averykhoo/context-engine"}}},
  "enabledPlugins": {"context-engine@context-engine": true}
}
```

Then, in each clone, `claude plugin marketplace add averykhoo/context-engine` if the marketplace is not on the
machine, then `claude plugin install context-engine@context-engine --scope local`. Then run `init --skip-settings` (no second hook),
remove a local-scope registration of the server (`claude mcp remove --scope local
context-engine`: a plugin's server with another command is a second server, not a duplicate), and
keep `git` on the PATH.

**Without the plugin, by hand** (FRAMEWORK P16): copy the plugin's `skills/*` folders into the repo's
`.claude/skills/`, add the hook (§ Hook) and register the server (§ 1). The skills then answer to
`/intake` and so on instead of `/context-engine:intake`; nothing else changes. The housekeeping agent is
the plugin's `agents/housekeeper.md` and the message screener its `agents/quoter.md`: copy them into `.claude/agents/`,
and each name in a `tools` line loses `plugin_context-engine_engine` for `context-engine` (`mcp__context-engine__hk_run`). `init`
writes `agents/*.md` into `.claude/agents/` (a file that exists is kept); they are `worker`, `reader` and
so on, without `context-engine:`, and the lead falls back to those names itself. No end-of-turn hook commits
the owner words that wait, so end a turn that recorded some with `context-engine commit -m "<what>"`. There is no hook then, so
start every subagent as one by its bare name: an Agent call's `subagent_type`, a workflow `agent()`'s
`agentType`. A file just written may take a few minutes, or a restart, to be found; a repo that ignores
`.claude/` gets them per clone by running `init`.

### Cloud sessions

A Claude Code cloud session starts from a fresh clone, so three things a local clone keeps are missing there:
`.claude/settings.local.json` (the hook `init` writes), the gitignored `.context-engine/` (the engine and its
pointer), and any plugin installed on your own machine. Committing the settings above does not help: a session
hosted by Anthropic does not add a marketplace a repo declares. Set it up once, in two places:

1. **The plugin:** add it at claude.ai/customize/plugins; it then loads in each new cloud session.
2. **The engine:** nothing to do. When a session starts on a repo with a `context.toml`, the plugin installs the engine
   the repo pins, if the machine lacks it (10 to 15 seconds), and links the clone to it. Any environment whose
   network reaches github.com and PyPI works.

**The pin is read from the repo's `CLAUDE.md`**, so an upgrade (§ 4) changes nothing else. `CLAUDE.md` must hold the
install line of § 1 with its ref, a release tag or a commit id, or that line with `<pin>` for the ref and, elsewhere,
`` `<pin>` = `<the ref>` ``; and no second ref in either form. Each pin has one environment, `~/.venvs/context-engine-<ref>/`,
shared by every clone on that machine, and the clone gets only the one-line `.context-engine/engine-python` naming its
interpreter: use that one wherever a command here says `<engine-python>` (orient prints it). An upgrade in such a session (§ 4) needs
`upgrade --dry-run --from <old ref>`, and its step 1 is: change the ref in `CLAUDE.md`, then link the new engine at once,
before step 2, by running the plugin's script with the repo's folder: `bash "$(find ~/.claude/plugins -path
'*/scripts/cloud-setup' | head -n 1)" "$PWD"`, or a copy of the script below. By hand: run § 1's two lines with
`~/.venvs/context-engine-<new ref>` for `.context-engine/env`, and write that env's `bin/python`, as a full path, as the one line of
`.context-engine/engine-python`. The old environment stays, so changing the ref back and running it again is the way back. With no pin, two different ones, a branch as pin, or a failed install, orient says so in one line. An
install is stopped after 4 minutes; if it outlasts the time Claude Code gives the MCP server to start (§ 1), orient says to
reconnect the server or use the CLI. An engine the plugin did not link is left alone, and on your own machine none of this runs.

**Optional, to save that time:** give the environment this setup script, whole and unchanged; it is the plugin's own
`scripts/cloud-setup`. It does the same for every checkout in the folder it runs in. **Claude Code skips an
environment's setup script when it starts a session from a saved snapshot of an earlier one**, which is most sessions, so
the script alone is not enough: the plugin installs what is missing. `python3` there must be one the engine supports (§ 1).

```
#!/bin/bash
# Gives a repo that context-engine runs its engine in a Claude Code cloud session. With no argument it is the cloud
# environment's setup script: it sets up every checkout in this folder and exits 0, since a failure would stop the
# session. With a repo's folder (the plugin's scripts/ce-engine) it sets up that one, and exits 1 when it could not.
# Each pin has one env under ~/.venvs, stamped when complete; the repo gets only an ignored pointer to it.
say() { echo "context-engine setup: $*"; }
no() { say "$repo: not set up: $*"; exit 1; }

setup() {
  repo=$1 dir=$1/.context-engine ptr=$1/.context-engine/engine-python base=${HOME:-/root}/.venvs/context-engine
  local now pins pin env py why url=https://github.com/averykhoo/context-engine
  # A network that answers nothing is given up in seconds, not at the time limit.
  export PIP_RETRIES=1 PIP_TIMEOUT=15 GIT_HTTP_LOW_SPEED_LIMIT=1000 GIT_HTTP_LOW_SPEED_TIME=20
  linked() { now=$(head -n 1 "$ptr" 2>/dev/null); now=${now%$'\r'}; [ -f "$now" ] && [ -x "$now" ] || now=; }
  whole() { [ -x "$py" ] && [ -f "$env/engine-pin" ] && compgen -G "$env/lib/python3*/site-packages/context_engine/__init__.py" > /dev/null; }
  # An engine this script did not link is the repo's own affair: left as it is.
  linked
  [[ -z $now || $now == "$base"-* ]] || { say "$repo: ready, by its own pointer"; exit 0; }
  [ -f "$ptr" ] || [ ! -x "$dir/env/bin/python" ] || { say "$repo: ready, by its own env"; exit 0; }
  [ ! -d "$ptr" ] || no "its .context-engine/engine-python is a folder"
  # The engine's own repo, known by its origin (GitHub's, or a cloud session's proxy of it) and not by its layout, since
  # its script is run.
  local hosts='^(https://([^/@]+@)?github\.com/|(ssh://)?git@github\.com[:/]|http://([^/@]+@)?127\.0\.0\.1:[0-9]+/git/)'
  if [ "$(git -C "$repo" rev-parse --show-toplevel 2>/dev/null)" -ef "$repo" ] &&
    [[ $(git -C "$repo" remote get-url origin 2>/dev/null) =~ ${hosts}averykhoo/context-engine(\.git)?/?$ ]]
  then
    mkdir -p "${base%/*}" && exec 9> "$base.lock" && flock 9 || no "cannot lock $base"
    linked
    [ -n "$now" ] || why=$(bash "$repo/tools/cloud_setup.sh" 2>&1 9>&-) || no "tools/cloud_setup.sh failed: $(tail -n 1 <<<"$why")"
    linked
    [ -n "$now" ] || no "tools/cloud_setup.sh linked no engine"
    say "$repo: ready, from its own source"; exit 0
  fi
  # The pin is in the install line, or written `<pin>` = `<ref>` beside it. It is a repo's text, so only a release tag
  # or a hex commit id is ever handed to pip.
  pins=$(LC_ALL=C grep -aoE '(github\.com/averykhoo/context-engine(\.git)?@|<pin>`? *= *`?)[^][:space:]"'\''`<>()#]+' \
    "$repo/CLAUDE.md" 2>/dev/null | sed -E 's/^(<pin>`? *= *`?|[^@]*@)//; s/[.,;:|_*]*$//' | sort -u)
  [ -n "$pins" ] || no "its CLAUDE.md names no pin (context-engine@<tag or commit>)"
  [ "$(wc -l <<<"$pins")" -eq 1 ] || no "its CLAUDE.md names more than one pin"
  pin=$pins
  [[ $pin =~ ^(v?[0-9]+(\.[0-9]+)+([-.]?[a-z]+(\.?[0-9]+)*)?|[0-9a-f]{7,40})$ ]] ||
    no "the pin in its CLAUDE.md is neither a tag nor a commit id"
  env=$base-$pin py=$base-$pin/bin/python
  if [ "$now" != "$py" ] || ! whole; then
    [ ! -L "$dir" ] && [ ! -L "$ptr" ] && [ ! -L "$dir/.gitignore" ] || no "its .context-engine holds a symlink"
    [ -z "$(git -C "$repo" ls-files .context-engine 2>/dev/null)" ] || no "it tracks files in .context-engine"
    why=$(mkdir -p "${base%/*}" "$dir" 2>&1) || no "$why"
    exec 9> "$env.lock" && flock 9 || no "cannot lock $env"  # one builds, any other waits for it
    # -I: a module lying in this folder is never imported.
    if ! whole; then
      timeout -s KILL 10 git ls-remote "$url" HEAD > /dev/null 2>&1 9>&- || no "installing $pin failed: github.com does not answer"
      why=$({ python3 -I -m venv --clear "$env" && "$py" -I -m pip install --quiet --disable-pip-version-check \
        "context-engine @ git+$url@$pin" && echo "$pin" > "$env/engine-pin"; } 2>&1 9>&-) ||
        { rm -rf "$env"; no "installing $pin failed: $(tail -n 1 <<<"${why:-no reason given}")"; }
    fi
    why=$({ { [ -e "$dir/.gitignore" ] || echo '*' > "$dir/.gitignore"; } && now=$(mktemp "$ptr.XXXXXX") &&
      echo "$py" > "$now" && mv -f "$now" "$ptr"; } 2>&1) || no "$why"
  fi
  say "$repo: ready at $pin"
}

export -f say no setup
limit=${CE_SETUP_LIMIT:-240}  # seconds for one repo, all of it
# `timeout` leads a process group of its own, but not every version (Ubuntu 26.04's) kills all of it, so that is done
# here. A half-made env has no stamp, so the next run builds it again.
bounded() {
  timeout -s KILL "$limit" bash -c 'setup "$1"' setup "$1" < /dev/null &
  local group=$! code=0
  wait "$group" 2>/dev/null || code=$?
  case $code in 124|137) kill -KILL -- "-$group" 2>/dev/null; say "$1: not set up: stopped after $limit seconds" ;; esac
  return "$code"
}

if [ $# -gt 0 ]; then bounded "$1"; exit; fi
if [ -f context.toml ]; then bounded .; exit 0; fi  # this folder is itself the checkout
found=
for d in ./*/; do
  if [ -f "$d/context.toml" ]; then bounded "${d%/}" & found=1; fi
done
wait
[ -n "$found" ] || say "no checkout with a context.toml in $PWD"
exit 0
```

Start a new session after adding the plugin. The orient hook, the MCP server, the skills and the agent types are then there
from its start. Seen working 2026-12-24 in one cloud session, on the engine's own repo, set up from its clone by a setup script;
the install by the plugin was run by hand in a cloud container on 2026-12-25, not yet at a new session's start.

**A repo the engine does not run:** when a cloud session starts in a git checkout with no `context.toml`, the plugin's
hook tells the agent to ask you once whether to set it up. A yes goes to the bootstrap or adopt skill; on a no, or no
answer, the engine is not used, nothing is written for it, and it is not raised again in that session. The hook says nothing
on your own machine, on a resume, `/clear` or compaction, or in a folder that only holds checkouts.

**Without them, by hand:** with no plugin there is no orient hook, engine tool, skill or `context-engine:` agent
type. Run the two lines of § 1, then every operation through the CLI; run `orient` at the session's start and again
after every compaction, follow `docs/runbooks/procedures.md` for the skills, and use the agent types committed in
`.claude/agents/`, if the repo commits them.

## 3. An existing repo: map, don't move (FRAMEWORK §11.4)

Before `init`, show the owner the plan (`init --dry-run`), and ask before each step that rewrites
the repo's own files. The repo's own gate must be green where you work: data it needs may be
gitignored, so a fresh clone or worktree can be red before you start. Move the durable facts out
of the repo's old handoff note before the first `banner set` replaces it, and keep the banner
short, so `orient` still shows the batons and the board.

`init` writes only what is missing, so run it (or copy by hand), then edit `context.toml` in
place:
- each kind's `dir` points at the records the repo already has, and its `prefix` is the
  framework's form, not the repo's old one: the standard prefixes (`DEC` for decisions, `ASK`
  for questions: the kit's defaults), and a task prefix of the repo's own (`init --prefix
  task=<yours>`). The old ids
  move over in the first session (below);
- each `[[routes]]` `path` points at the existing file for that component;
- a skeleton `init` wrote for a component the repo keeps elsewhere is deleted, not routed;
- a `.md` the repo already keeps in a bundle directory (`[engine] bundles` and each kind's
  `dir`) that is not a record, a `tasks/README.md` say, gets frontmatter with a `type`
  (`type: Readme`): lint (G-D11) fails a `.md` there with none, since the engine tells records
  from other files by `type`, never by file name (FRAMEWORK §11). Only `index.md` and `log.md`
  are exempt;
- a runbook `init` skipped because the repo already had a file of that name (`skipped` in its
  output) is now the framework's runbook of that name: the contract points agents at it and its
  route's caps apply. Merge the kit's copy into it by hand, or move the repo's own file aside
  and run `init` again;
- each doc the repo already had under `[guards] liveness` or `history` (G-D4: `HANDOFF.md`,
  `docs/runbooks`, `docs/evidence`) gets its liveness line near its top (LIVING, ACTIVE-PLAN or
  FROZEN), or a `liveness_given` entry when the repo may not edit its opening lines; list the repo's other
  docs under `liveness` too.

`context-engine lint` then shows what still disagrees (dead routes, records that break the
schema, docs that declare no liveness). Back-filled stories are reconstructions, never the owner's words (§11.4): they are
recorded `unconfirmed`, and `record confirm` moves each on with the owner's words once they confirm it.

**The repo's existing ids** take the framework's form in the first session (every step needs
the session key), each keeping its number where it has one, and each old id stays in the
record's `aliases`, which `task show`, `decision show`, `why`, `decision find --links-to` and the
ids `decision link` and `decision supersede` take resolve, saying which record answered. History,
commit messages and code comments keep the old ids.
1. `decision import <log> --dry-run`: save everything under its "Save everything below" line as
   a FROZEN evidence doc (the id map). Under the prefix `DEC`, `D-27` becomes number 27 of that
   series with `aliases: [D-27]`; the rejected table's rows take new numbers and no alias.
2. Freeze the old log from now until the import is merged, then import without `--dry-run`, and
   review every entry it reports as set BUILT by default (`decision set <id> --set
   decision_status=<status>`).
3. Retire the old log (a line pointing at the records) and rewrite the repo's own instructions
   that say to append to it, then commit the import by path (`context-engine commit <paths> -m
   ...`): an import is not a milestone, so the engine does not commit it.
4. Board items and open questions: `task new` or `ask new`, with `--id` to keep a number (`Q8`
   as `--id ASK-8`), then `task set <id> --set aliases=[<old id>, ...]` (for a question too; a
   list may hold several, e.g. a rank and a slug, and the next `aliases=` replaces the whole list).
   A board with history (its own `moved`, `updated`, `closed` or `last_asked` values) goes through
   `task import <file> [--kind question]` instead, all or nothing: a JSON Lines file, one
   `{"id": ..., "fields": {...}, "body": "..."}` per line, every value kept and recorded on the
   import's op line, so G-W7 is clean on the result (manual-mode.md § context-engine task import).
   A value a session-key field cannot hold (a plain date) is refused: keep it in a key of the
   repo's own, e.g. `legacy_moved`. Commit the import by path, as step 3 says.
   An answered question stays history: its decision holds the answer. An open question's body
   (`--body-file`) states its context, two or more options and a recommendation with its why,
   which `ask new` checks (FRAMEWORK §5.3): fill in what the old record lacks first.

**One task list.** In the first session, every task the repo has recorded or remembered goes on
the board, and its source stops listing it (FRAMEWORK §11.4).
1. Look in every place a task can be:
   - the handoff note: open items, `Still owed` lines, next steps;
   - task files (`git ls-files | grep -iE 'todo|roadmap|backlog'`) and unticked boxes
     (`git grep -nE '^ *[-*] \[ \]'`);
   - other docs and notes, the old decision log's open points among them;
   - the agent harness's memory for this repo (Claude Code: the `memory/` directory in this repo's
     folder under `~/.claude/projects/`);
   - plans in `.scratch/`;
   - the issue tracker, if the repo uses one;
   - code: `git grep -nE '\b(TODO|FIXME|XXX)\b'`.
2. Save the list as a FROZEN evidence doc, one line per item: where it was, its words, and the id it
   got, or why it got none (done, a duplicate of `<id>`, or dropped with the owner's word). Look on
   the board first: one task is often in several places.
3. File each as step 4 above says, its old id kept as an alias, and commit the board before
   clearing anything. A kept engine feedback file (`docs/context-engine-feedback.md`) is not a list
   of this repo's tasks: its entries are not filed on the board, but go to the engine's issues (§ 4).
4. Clear each source: delete the line, or leave a pointer naming the id. Ask the owner before
   changing what git cannot restore: harness memory, `.scratch/`, an issue tracker. A frozen or
   append-only file is not edited: retire it (below).
5. A code comment may stay where it explains the code beside it, and names its task:
   `TODO(<id>): ...`.
6. Set `[guards] todos` in `context.toml` to the code directories and `HANDOFF.md`, and run lint:
   G-W15 lists each line that still names no open task, and keeps a second list from growing back.

**Files the adoption retires** (a task file, the old decision log, an old session log):
1. Find what still points at each: `git grep -nF '<file name>'`. Repoint every living doc, agent
   instruction, script and CI step that reads it or says to append to it. Leave history, commit
   messages and frozen docs as they are. A repo lint that looks for a receipt (an `asked:` line,
   say) in the old session log is pointed at the new ledger, or dropped.
2. An emptied task file is archived whole, not cleared line by line: `context-engine doc archive
   TODO.md --why "its items are on the board"`. The archive's redirect table answers the old path.
3. A file kept as history (an old session log) stays where it is: `context-engine doc freeze
   <file> --note "<what it was>"`, then a `[[routes]]` entry with its own `component`, its `path`,
   `mode = "FROZEN"` and no caps, and its path under `[guards] history`. A file whose opening lines
   may not be edited gets a `liveness_given` entry instead of the freeze. Nothing is imported from
   an old session log: the new ledger starts at adoption.
4. Run lint: a route or a checked link to a moved file is red (G-R1, G-D3).

## 4. Upgrade (FRAMEWORK §8.0)

**Before you start:** have the new engine say what the upgrade will ask. Clone the engine in full,
check out the ref to move to, and run the clone's engine on this repo with the repo's present
interpreter, so nothing is installed (Bash; in PowerShell set `$env:PYTHONPATH = '<dir>/src'`
first):

    git clone https://github.com/averykhoo/context-engine <dir>
    PYTHONPATH=<dir>/src <engine-python> -m context_engine --root <repo> upgrade --dry-run

It prints the release-note steps the pin lacks (by ancestry, not by a section's date), the kit
files step 2 replaces, the lint failures left once the new kit is in place (some guards run only
then, so a lint before the upgrade understates it), and the config the engine no longer reads. It
writes nothing in the repo. It reads the pin from `.context-engine/env/`; `--from <commit>` gives
it when the env does not. Run it BEFORE step 1 renames the env. It takes three lints, so allow
minutes in a large repo. It does not check the repo's gate, its own scripts or prose the upgrade
makes stale. By hand: `docs/runbooks/manual-mode/upgrade.md`.

1. In a cloud session whose engine the plugin linked, § Cloud sessions gives this step. Elsewhere:
   rebuild the engine's environment, `.context-engine/env/` (§ 1), at the new ref. First find
   every process running the engine from it, such as an MCP server another Claude Code
   conversation started (Windows: `Get-CimInstance Win32_Process | Where-Object {
   $_.ExecutablePath -like '*\<repo>\.context-engine\env\*' } | Select-Object ProcessId,
   ParentProcessId, CommandLine`; Linux and macOS: `ps -eo pid,ppid,args | grep
   '[.]context-engine/env/'`, which lists every repo's), and have the owner close the
   conversation behind each one (or stop the process, with the owner's consent), reopening it
   only once the new environment is built. Do this before the rename: the rename does not fail
   under a live interpreter, even on Windows (measured 2026-11-19), and after it the process still
   reports its old path under `env\`, so a search then takes it for the new environment's, while
   every module it has not imported yet loads from the new ref into the old engine. Then rename
   the environment to `.context-engine/env-<oldref>/` (the old pin's short ref) and run § 1's two
   lines with the new ref; the hook and the MCP registration name the same interpreter path, so
   neither changes. Delete the renamed one once lint and the gate are green at the new ref (step
   3): until then it is the way back, and deleting it is the owner's call (untracked files). A
   repo still on an environment elsewhere (from before this convention) moves it here now: build
   the new one, point the hook in `.claude/settings.local.json` (by hand, § Hook) and the MCP registration (§ 1) at
   its interpreter, and check `.gitignore` ignores `.context-engine/` (`init` adds the line).
   Delete the old environment only once nothing names it.
2. Copy the new kit's `contract.md` over `docs/framework/contract.md` (the framework's file: it is
   replaced whole, never merged; a beta's contract changes under the same version, so copy it at
   every upgrade). If the engine's major.minor moved, replace the text between the
   kit markers in `CLAUDE.md`, markers included, with the new kit's `bootloader.md` block. **From
   an inline block** (a kit from before `bootloader.md`, whose block holds the rules themselves):
   move its gate command to a `## Gate` section below the end marker first, then replace the
   block, then run `init`, which writes `docs/framework/contract.md` and the hook. Replace every
   runbook in `docs/runbooks/` with the new kit's copy, unless the repo edited its own (then merge
   by hand), and likewise each file of `.claude/agents/` the kit ships (`init` adds a missing one, and
   labels one that is not the kit's copy), and run `init` for any runbook the new kit adds (it writes every missing file of
   `docs/runbooks/manual-mode/`; `manual-mode.md` is generated from that directory, so a repo's own
   edit goes in the operation's file and the stitched file is made again with `<engine-python> -m
   context_engine.manual`). Copy every `[[routes]]` entry the
   new `context.toml.template` adds for a path of its own (a runbook's, a new component's) into
   `context.toml` too: lint cannot tell that one is missing (G-D0 counts a runbook covered by the
   `Runbooks` directory route, and G-R1 and G-D1 check only the routes there are). A route that
   only points readers at a path another route already holds (`Unverified hazards`, on `tasks`)
   is optional: nothing but `context-engine routes` reads it. `init` never overwrites a runbook,
   so an upgrade is the only time they move. `[engine] commit` is a
   policy now (`"milestones"`, `"every-write"` or `"off"`, FRAMEWORK §5.5 rule 4). An older
   `true` reads as `"milestones"`, so the engine stops committing every write and commits at
   milestones: write `"every-write"` to keep the old behaviour. `false` reads as `"off"`. Keep
   `true` or `false` until every machine runs this engine: an older one refuses the words.
   Add `ACCEPTED` to the decision kind's `decision_status` enum, after `BUILT`, as the new
   `context.toml.template` has it (framework 0.6: an owner's decision is born ACCEPTED; G-D0 names
   it while it is missing), then run `context-engine decision accept --owners` once: it marks
   every owner's decision still PROVISIONAL ACCEPTED, in one op line, and lists the ones it held
   back because their amendments hold hand-written text (an amendment's actor is who recorded it,
   so an agent's call there reads as owner words): read each one's amendments and `decision accept
   <ids>` those whose amendments are owner words or reviewed calls, leave the rest PROVISIONAL and
   raise them with the owner; a refusal saying `no owner's decision is PROVISIONAL` means none was
   left: a pass. An agent's calls stay PROVISIONAL until
   they are reviewed, by the arbiter under FRAMEWORK §6.5's list or, when it is unsure or context
   is missing, by the owner; then `decision accept <ids>` takes them, recording who accepted them (a
   caller that is not the owner adds `--covered-by <owner record>` or `--gap`; the owner's own accept
   takes no flag). G-D0 names the missing
   `ACCEPTED` only once the kit block is the new one, so a lint run before this step understates
   what it finds.
   Optionally, add `HOLD` to the task kind's `pri` enum, after SOMEDAY, as the new template has
   it: a held tier that is never ready and that the re-rank skips (FRAMEWORK §5.2).
3. `context-engine lint`; fix every failure (the config refuses keys it does not know, so a renamed
   key shows up here; G-D0 names a `framework:` line, kit block or contract the new engine does
   not match). A G-D3 red in a decision's or story's body (text the repo may not edit) is signed
   off with `context-engine record waive` (Steps by pin).
4. Write a ledger line naming the new ref (in the session's close summary): it is the ref a
   clone rebuilds `.context-engine/env/` at.
5. Bring the repo's own text up to date. `git grep -nF '<old short ref>'` finds other copies of
   the pin, such as the rebuild lines in `CLAUDE.md` (§ 1), which a cloud session's
   install reads (§ Cloud sessions), and the banner. Then search the docs and scripts for
   each file, command or key the release notes say has gone. Leave the ledger and frozen docs as
   they are.

**Steps by pin.** Each item names the engine commit it applies from and that commit's date. Your
pin is the ref your install line names (and the latest upgrade's ledger line, § 1). An item
applies when your pin lacks the commit (`git merge-base --is-ancestor <commit> <pin>` exits 1, in
a clone of the engine); the date only helps you scan. The engine's
`docs/framework/RELEASE-NOTES.md` marks each step `**Upgrade (at <commit>):**`, and every one is
listed here. A lint failure not listed names its own remedy (step 3).
- Whatever the pin, `[gate]`. The scoped gate is from `a687954` (2026-10-15) and its parts from
  `cb56879` (2026-11-08). If `[gate] command` in `context.toml` is empty, the engine has no test
  command to run or record. Give it the repo's own test interpreter and command, `require = "code"`, and a
  `[gate.scopes.code]` whose `exclude` lists the records and prose no test reads (§ 5); then
  `gate run` records the result against the scope's content id, and a close after a records-only
  change runs no code gate. This is recommended in every repo, so change a `require` that names a
  scope holding every file (`all`) too: under it a docs edit, a task or a close re-runs the repo's
  whole typecheck, linter or tests for nothing. A pin from that commit on has the capability,
  and a repo that never set it has no recorded code gate: hence "whatever the pin". A gate of several commands takes one
  `[gate.parts.<name>]` each (`docs/runbooks/gate.md`). Where the repo's tests cannot import the
  engine, the template's comment on `[gate]` gives the two ways (`PYTHONPATH`, or an empty
  `exclude`). Where this needs a design, file it as a task and finish the upgrade. A checkout under
  `core.autocrlf=true` stales the ids (§ 2a). A script of the repo's own that decides whether the
  last gate run still counts asks `context-engine gate status --require code` instead: that scope
  leaves the records out, so bookkeeping never stales it.
- Whatever the pin, keep the old environment renamed until lint and the gate are green (step 1).
- From `9f01cf3` (2026-12-02), OKF v0.3: `superseded_by = "path"` in the decision and story kinds'
  `types`; `context-engine record migrate superseded_by`, then `--apply`; a bundle-root index.md with
  `okf_version: "0.3"` in each bundle directory. From `366cc57` (2026-12-18, framework 0.7) lint
  (G-D14) is red on a list-valued `superseded_by`, in a record or in `types`: run the migration first.
- From `f4fac3b` (2026-12-11), G-D15 fails a C0 control byte or DEL in a routed doc or a record: run lint and
  remove each byte it names (TAB, LF, CR and UTF-8 pass; a stamped decision or story body is a notice, not a red).
- From `4ddf3b3` (2026-12-23, framework 0.7), `upgrade` adds the six agent types to `.claude/agents/`: commit them.
  Install the plugin once on each machine, even where `.claude/settings.json` enables it (§ Claude Code plugin).
- From `dc81735` (2026-12-24, framework 0.7), G-D3 fails ids run together (`PRJ-1PRJ-2`): run lint; sign off one in a stamped
  body with `record waive`, fix it in place anywhere else.
- From `841f2a0a` (2026-12-24, framework 0.7), G-D3 checks every `<id> § <section>` on a line, not only the first: run
  lint and fix in place what it fails in a task, a question or another editable record. Pin `469e1aaf` (2026-12-24) or later: before it,
  a correction beside a second citation that a stamped record already held can be refused.
- From `ab278d03` (2026-12-24, framework 0.7), G-T8 fails a `manual` criterion no open board item names: run lint, then
  file one task naming each.
- From `20b9c03` (2026-10-23), G-D3 reads record citations. From `fa4ba48` (2026-11-17) a bold
  numbered paragraph lead or a top-level ordered item is a section, so lint again first. From
  `319971a` (2026-11-17), `context-engine record waive <id> G-D3 "<exact text>" --reason "<why>"`
  signs off what stays red in a body the repo may not edit, one waiver per text (a record with two
  such formulas takes two); fix it in place in an editable record.
- From `10f8717` (2026-10-30), each open question's body states its context, two or more options
  and a recommendation with its reason (or `none` naming its exemption) before the first lint;
  raise the Fan-out route's `max_lines = 90` to 110.
- From `7a19c83` (2026-11-06), delete `[working] decision_index` and `git rm` the stored index
  (orient names both; lint is silent).
- From `2165e3d` (2026-11-06), the first close after the re-pin passes a banner cut to its durable
  lines (`session close ... --banner-file <banner.md> --seen <hash>`, or `banner set` first); the
  close refuses otherwise, and G-D8's "a stacked banner" in the orientation note clears with it.
  Every machine on the repo needs this engine or later. Orient has gained parts that share its
  cap (`orient_max_bytes`), so run `orient` after that close: where a part ends in
  `[cut at the orient cap`, shorten the banner.
- From `a54e7e4` (2026-11-07), `ACCEPTED` in the decision kind's enum, then `decision accept
  --owners` once (step 2; its "none left" refusal is a pass, but the refusal that every candidate is
  held back for hand amendments ("no owner's decision without amendments is PROVISIONAL; held ...") is
  not: raise the held ones to the owner; G-D0 shows the enum only after the kit
  block is replaced).
- From `60c0434` (2026-11-07), framework 0.6: the new contract and kit block (step 2).
- From `bd25ca2` (2026-11-08), G-I4 fails two current decisions with one title: `decision
  supersede <old> <new>`, or retitle one.
- From `261e538` (2026-11-08), a gate whose result line has no `N passed`, or a repo whose
  recorded closes say the gate was not run without the word `gate` (for example `pytest not run
  (no code change)`), sets `[working] gate_receipt` to a pattern its receipts match, or `''`;
  otherwise the newest close fails G-W6 and every later close of that form is refused. Check the
  newest close's `guards:` line in the ledger against the default pattern before the re-pin.
- From `baf3912` (2026-11-08), the MCP server is part of set-up: install the plugin, which brings it (§ 1).
- From `e9eab4b` (2026-11-16), an agent's `decision accept` needs `--covered-by <owner record>` or
  `--gap`; repo instructions that accept as an agent add one.
- From `d401ff1` (2026-12-06), an agent's call becomes BUILT only through `decision accept <ids>
  --built`; `decision set` and `record new` refuse it, and G-W4 fails a BUILT agent's call without
  `accepted_by` decided from 2026-12-06 on (not imported). A repo's old BUILT call it fails on:
  `decision set <id> --set decision_status=PROVISIONAL`, then `decision accept <id> --built`. From the
  same commit, `session close` refuses a summary without `<S> accepted silently` when a reviewer
  accepted calls unflagged (manual-mode § session close); repo instructions that close sessions add
  the line.
- From `d1d39a4` (2026-12-06), the kit's `fan-out.md` holds a Long gates section and its caps rose to
  150 lines and 12500 bytes: raise the `fan-out.md` route's `max_lines` and `max_bytes` in
  `context.toml` to the kit template's, or G-D1 fails on the upgraded copy. A check of the commit
  on CI's platform may be declared as `[gate.push.<name>]` (gate.md).
- From `1090a1b` (2026-12-12), lint fails a banner line naming a closed task, question,
  baton or pause (G-W14), and `banner set` and `session close` refuse one: `banner show`,
  drop each such line or cite the decision instead of the item, `banner set` (or the close's
  `--banner-file`).
- From `95fba9f` (2026-12-20), the by-hand runbook is a directory, one file per operation:
  run `init`, which writes every file of `docs/runbooks/manual-mode/` the repo lacks (lint's one G-D0
  red for the directory names them), replace `manual-mode.md` with the kit's (it is generated), and
  copy the kit template's `Manual-mode operation files` `[[routes]]` entry into `context.toml`. The
  per-operation files are the source: an edit of yours goes in the operation's file, never in the
  stitched `manual-mode.md`.
- From `1f63fb4` (2026-12-12), where `[gate] require` is set, a close's `guards:` receipt opens with its gate tier
  (`whole`, `targeted`, `red`, `partial` or `not run`): repo instructions that close sessions say so.
- From `879d033` (2026-12-20), the kit's `gate.md` and `fan-out.md` are longer: copy the template's `max_lines` and
  `max_bytes` for both routes into `context.toml`, or G-D1 fails the upgraded copies.
- From `46e8f6b` (2026-12-23), framework 0.7: the new contract and kit block (step 2), and the plugin (§ 1). A repo that also ran
  `claude mcp add` removes it (`claude mcp remove context-engine --scope local`). Drop from `CLAUDE.md` what only
  narrowed the 0.6 contract. `[gate.ci]` is opt-in: without it the whole gate stays local.
- From `699448ef` (2026-12-24, framework 0.7), engine feedback goes to the engine repo's GitHub issues: the new contract and
  `procedures.md` (step 2). A repo that kept a feedback file (`docs/context-engine-feedback.md`): take the entries the
  engine's repo has not taken yet (its release notes say where its last pick-up stopped) and post each as one issue, by
  `procedures.md` § Housekeeping, Engine feedback, under its privacy rules; an entry already fixed at the new ref is
  skipped. Then `context-engine doc freeze <file> --note "engine feedback now goes to
  https://github.com/averykhoo/context-engine/issues; entries from <first> on are issues <numbers>"`, which puts that
  line on top and keeps the file as history, and drop the line in `CLAUDE.md` that sends sessions to the file. With no
  GitHub access, the entries become one task on the repo's board instead, and the note names it.
- From `cb764696` (2026-12-24, framework 0.7), the contract labels the version `0.7-beta`: copy the new contract (step 2);
  `CLAUDE.md` does not change.
- From `c9a1f0e1` (2026-12-24), only a run started by a push or by hand counts as a commit's CI run: a `[gate.ci]` workflow
  that runs only on pull requests gets a push trigger for the branch the commit is pushed to.
- From `cda4d290` (2026-12-24), owner words and decisions wait for the next commit: copy the new contract and runbooks (step 2).
  Without the plugin, end a turn that recorded some with `context-engine commit -m "<what>"`.
- From `a137e4cc` (2026-12-24), the plugin commits them when a turn ends: update it and restart Claude Code, before or after the engine.
- From `adfe3892` (2026-12-24), an engine commit's subject says what changed: a script that looks for `engine:` in it reads the
  `Session:` trailer instead.
- From `2bf25045` (2026-12-27), a session close writes token and fan-out counts on its op line, public where the repo is: move the
  engine on every machine of the repo together (an older one fails lint on a new entry), then set `session_stats = false` under
  `[working]` before the first close if they must not be public, and copy the new runbooks (step 2).
- From `971356eb` (2026-12-31), where lint fails G-D10 on agents' amendments that an older engine allowed: set
  `[guards] agent_amend_from = "YYYY-MM-DD"` to the day the new engine takes over (a day before 2026-12-09 is refused;
  one after today is red in lint). An older engine refuses the key, so move every machine on the repo together.
- Optional, or no step: `5f38ddd` (2026-11-11, name the size floor in the repo's contract),
  `a7cd350` (2026-11-08, with G-D12 on and under 30 operations in §8.0.2, switch G-D12 off),
  `3787b49` (2026-11-08, `HOLD` in the `pri` enum), `cb56879` (2026-11-08, gate parts: none),
  `cb362ca` (2026-11-08, the `Unverified hazards` route, step 2), `cdc50a4` (2026-11-13,
  `reader_docs` once the README cites no id), `fc54000a` (2026-12-24, the § 3 sweep of every task list onto the board,
  once, then `[guards] todos`), `62a3987` (2026-10-23, orient's `Templates still unfilled`
  part: a notice, no step).

**Optional: the owner's words apart from the stories.** A repo may keep the owner's words in a kind of their own, which
its stories cite (FRAMEWORK §3.2). Nothing changes until `context.toml` does, and there is no upgrade step. In order:
1. Switch the config: declare the words kind (the commented `[kinds.words]` example in the template), make the stories
   kind `mode = "replaced"` with `words = "list"` in its `types`, and set `[guards] words` to the words kind.
2. If stories already hold owner words, lint is now red on them, so migrate at once with the engine repo's
   `tools/migrate_story_words.py` (it refuses until the config is switched; a dry run by default, `--apply` to write). A story's
   title becomes its statement unless the statements file you pass gives it another.
3. Run lint, then commit the config, the records and the op log together.

## 5. The gate

`<this repo's own test command> && context-engine lint`, from the repo root. Before every commit
that touches code or tests, run that change's own tests (`gate run --tests <its tests>`) or the
whole gate (the engine's own commits of its writes excepted; your own `context-engine commit` does
not run the gate, so run it before). The whole gate runs before every push: locally, unless the
repo declares `[gate.ci]`, which makes CI's green run on the pushed commit the whole gate; without
it a green CI run is a partial check. A commit of only records and prose needs `context-engine lint` and, where
the scope names readers, the readers: not the test command. A slow part (a fuzz or
property sweep) is keyed on a scope holding only the logic it exercises, so prose never stales it. Guards the engine does not
run yet are checked by hand (FRAMEWORK §11.1).

**The scoped gate.** `[gate] command` in `context.toml` is a list of words naming the repo's own
test interpreter and command (`{python}` is the engine's, not the repo's; where its path differs
per clone, write `{test-python}` and put the path on the one line of `.context-engine/test-python`,
gitignored), with `require = "code"` and a `[gate.scopes.code]` whose `exclude` lists the records
and prose no test reads, and `readers` the tests that do read them. **Every repo should have one**: a
docs edit, a task or a close then needs `context-engine lint` (and those readers) alone.
`context-engine gate run` records the result against the
scope's content id; `context-engine gate status --require code` says whether the code gate is
left, and `commit` refuses a code path until it is green. The details are in
`context.toml.template`'s comments and `docs/runbooks/gate.md` § The scoped gate (FRAMEWORK §8.5
G-V1).

**A CI that skips prose changes** (a `paths-ignore` of `**.md`, or a gate that treats `README`
files as code) misreads the engine's writes, which are all prose but not all `.md`: the op log
(`docs/ledger/ops.jsonl`) is JSON lines, `doc archive` writes the archive directory's redirect
table (`docs/archive/README.md`) and moves material that is not markdown into that directory
byte for byte, and `context.toml` is config. Name them as prose in the filter, beside `**.md`:
`context.toml`, `docs/ledger/**` and `docs/archive/**` (or wherever `[engine] oplog` and
`[working] archive` point). Otherwise every engine write runs the full CI.

## Runbooks

The kit ships the runbooks, and `init` copies them into the repo's `docs/runbooks/`, so a repo can
run the framework from its own tree with no engine (FRAMEWORK P16). The by-hand fallback:
- `procedures.md`: the order of every procedure (session start, intake, clean close, rerank, pause,
  rollback and close, resume, push and CI, bootstrap, reconciling foreign commits, housekeeping), each step with its engine command, its
  by-hand step and its why. It is the only place the order is written.
- `manual-mode.md`: every engine operation by hand, with its why; the reference for what the
  engine should have done when it errs. It is generated from `manual-mode/`, one file per operation
  plus `common.md`: read `common.md` and the one operation's file, and edit those files, not it.

The method runbooks (FRAMEWORK §7.5): `gate.md` (running the gate, and the test baselines),
`sabotage.md`, `fan-out.md` (delegation and the build rounds) and `release.md`. Each is routed on
its own in `context.toml`, with caps. None carries a repo value: the repo's test command, suites,
baselines outside the gate, models and release steps go in `CLAUDE.md`, which the runbooks point
at.

They are the repo's own copies from then on (see § 4 for upgrades).

## Skills, workflows and agents

The kit ships the plugin's worker and role types (`agents/`), which `init` writes into `.claude/agents/`, and no
`.claude/skills/` or `.claude/workflows/`: the procedures' skills, the default subagent type's hooks and the
`context-engine:` names, the housekeeping agent and the message screener come with the Claude Code plugin (§ Claude Code plugin), or are copied from it by hand. A repo adds its own when it needs them (FRAMEWORK §10, §11.2), and commits them.

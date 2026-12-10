# Which shell runs a SessionStart hook on Windows, and why init's hook is in exec form (CE-260, 2026-12-10)

FROZEN 2026-12-10 (session 2026-12-10b). An opus planner reproduced the failure on this machine (Claude Code 2.1.335, Windows 11) and a builder acted on it. Agent findings, not owner words. The raw runs were in `.scratch/board-2026-12-10b/CE-260/` (`hookcmd.txt`, `ps.out`, `ps-amp.out`, `bash.out`, `probe-settings.json`, `probe-debug-hooks.txt`), and that directory is not kept. It settles the shell half of INV-31 (`src/context_engine/REGISTER.md`); the earlier doc on hooks is `docs/evidence/claude-code-hooks-2026-10-13.md`.

## The command init wrote until CE-260, run directly

The one-line shell-form command, `"<python.exe>" -m context_engine --root "<root>" orient`:

| run | result |
|---|---|
| `bash -c "$CMD"` | exit 0, prints `# orient (no session)` |
| `powershell.exe -NoProfile -Command '<CMD>'` | exit 1, `Unexpected token '-m' in expression or statement.` |
| the same with `& ` in front | exit 0 |

## Through Claude Code

`claude -p ... --model haiku --settings probe-settings.json` from an empty temp dir (exit 0), with four SessionStart hooks that each wrote a marker file:

| hook form | marker written | the CLI's debug log |
|---|---|---|
| A: shell form, init's quoting | no | PowerShell `Unexpected token '-c'` (status 1) |
| B: exec form: `command` = absolute python.exe path, `args` = [...] | yes | none |
| C: shell form with `"shell": "bash"` | no | `Hook requires bash but Git Bash was not found. Install Git for Windows (https://git-scm.com/downloads/win), or put the program in "command" and its arguments in "args", or set "shell" to "powershell" on a command written for PowerShell.` |
| D: shell form with `& ` in front (PowerShell syntax) | yes | none |

So on this machine the CLI does not find Git Bash (it is installed) and runs a shell-form hook in PowerShell; `"shell": "bash"` is refused outright. Exec form needs no shell and works. Reading from Claude Code's own error text and its behaviour here: Git Bash is used when the CLI finds it, else PowerShell.

## Why the gate missed it

`tests/test_kit.py::test_the_hook_command_runs_orient_through_a_shell` (before CE-260) ran the string with `subprocess.run(..., shell=True)`, which is cmd.exe on Windows, never PowerShell. It is replaced by `test_the_hook_runs_orient_with_no_shell`, which runs `command` plus `args` with `shell=False`.

## What changed

`bootstrap.py::hook_settings` writes the exec-form entry; an earlier init's one-line hook is "stale" (init names it, never rewrites it, DEC-32); `plugin/scripts/ce-engine::orient_hooks` reads exec-form hooks, and on Windows judges a quoted shell-form line with no `shell` key stale, so the plugin runs orient beside it (DEC-124 narrowed; orient may appear twice where Claude Code finds Git Bash).

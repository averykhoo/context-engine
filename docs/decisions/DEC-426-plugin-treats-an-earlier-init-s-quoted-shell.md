---
type: Decision
id: DEC-426
title: plugin treats an earlier init's quoted shell-form settings hook as stale on Windows, so orient may run twice where Git Bash is found (narrows DEC-124)
tasks: [CE-260]
actor: claude-code/claude-sonnet-5-5
decision_status: ACCEPTED
decided: 2026-12-10
session: 2026-12-10b
body_sha: sha256:cf582fbc3e9141ccd6dc2577f318e32d092bc274ca1aa2184ff67879ef7a78ff
accepted_by: claude-code/opus-5.5
covered_by: DEC-434
---

Narrows DEC-124 ("orient never runs twice beside a settings hook that can run here"). On Windows (the launcher's `uname` says MINGW, MSYS or CYGWIN) the plugin's launcher takes as stale an earlier init's settings hook that is a shell-form line (no `args`), whose program is quoted, with no leading `& ` and no `shell` key, and so runs orient beside it and names it. Claude Code runs such a line in PowerShell when it cannot find Git Bash, where a quoted program is a parse error (docs/evidence/hook-shell-windows-2026-12-10.md): the hook fails silently, and the old judgement left no orient at all. Where Claude Code does find Git Bash, orient may now appear twice; the plugin's line says so and names the fix (replace the hook with init's exec-form entry). A hook with an explicit `shell` key is the owner's choice and is judged as before. Agent call (planner claude-opus-5-5, ruled by claude-fable-5-2 on 2026-12-10, CE-260), cheap to undo: one block in `plugin/scripts/ce-engine`. A doubled orient is loud and harmless; a missing one is silent.

Also ruled in CE-260: init keeps an earlier init's one-line hook "stale" (it refuses and names the exec-form entry; `--merge-settings` does not rewrite an existing hook, DEC-32); AC-57 and AC-145 are reworded through `criterion set`.

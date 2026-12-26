---
type: Decision
id: DEC-508
title: Agents' calls in keeping transcripts, the plugin check in CI, stopping what runs, and issues by REST
actor: claude-code/opus-5.6
decided: 2026-12-26
session: 2026-12-25b
decision_status: PROVISIONAL
body_sha: sha256:0c7a2f516a5c3a8ad3e3b02e611e7185705c402670c593c5edcc4410e613f48c
---

Calls made while building CE-382, CE-383, CE-385, CE-378, CE-379 and CE-274; all cheap to undo.

Keeping transcripts longer (CE-382):
- "Forever" is 9999 days. "Month" writes 30 although that is today's default, so the owner's answer holds if the default changes.
- A longer value already there is left and said; a shorter one is raised, naming it. A value that is not a whole number of 1 or more is never replaced.
- With the flag, a settings file that cannot be edited safely stops `init` before any write; without it, the file is only named. A cloud session says nothing without the flag.
- A linked settings file is followed and its target named.
- A repo already set up uses `init --skip-settings --keep-transcripts year`, so no second hook is written.

Commits and answers (CE-383, CE-385):
- The refusal of an answer that is only question ids stays for text typed as an argument, where it catches a slip; a file is taken as it is.
- A revert begun in the instant git starts, whose only conflict is in a file the commit carries, is not named: closing that would need a lock git does not offer.

CI checks the plugin (CE-378):
- `claude plugin validate --strict` fails on the version we leave out on purpose, so the job writes a placeholder into its own checkout and every other warning still fails. Not using --strict was rejected: it passes unknown fields and hook events.
- The gate now needs the npm registry; an outage there turns it red, never falsely green. The pinned version is moved by hand.

Stopping what is running (CE-379):
- A pause may leave one kind of thing running: a detached job that its resume step waits for, named with its process id and log.
- The step is in FRAMEWORK too, since every numbered step of a procedure cites an item there.

Issues (CE-274):
- One `gh api` form replaces the `gh issue` commands, rather than both side by side.

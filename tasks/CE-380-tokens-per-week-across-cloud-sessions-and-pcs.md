---
type: Task
id: CE-380
title: Tokens per week across cloud sessions and PCs, per repo
brief: 'Public repo: no session titles or private repo names in committed files'
pri: NEXT
state: open
deps: []
goals: [G-1]
source: session 2026-12-25a
created: 2026-12-25
moved: 2026-12-30b
updated: 2026-12-30b
---

The owner tuned the engine by tokens per week from one machine's logs. Work is now spread over cloud sessions and several PCs, and that signal is lost (SAID-42).

Found 2026-12-25: `get_session` on the claude-code-remote server returns running totals per session, archived ones included. Cloud sessions give input, output, cache read, cache write and a list-price cost; sessions on a PC through Remote Control gave the cost only. For one cloud session the totals were within about 5% of its deduplicated local transcripts, subagents included.

Done when: a weekly number per repo can be compared with the week before, covering cloud and PC sessions, and it says what it could not see.

## Traps

- Totals run over a session's whole life, so a week is the difference between two snapshots.
- A PC session never connected to Remote Control is not listed at all.
- Not checked: whether a PC session's cost restarts when it is resumed.
- Transcripts repeat one message's usage over several lines: count each message id once.
- This repo is public: no session titles or private repo names in a committed file.

## Read first

- `tools/count_context.py`; `docs/evidence/agent-startup-context-2026-11-26.md`

## Log

- 2026-12-25a (claude-code/opus-5.6): Official docs checked 2026-12-25: no built-in token view covers several machines for an individual subscriber; /usage reads this machine's local history only. OpenTelemetry covers PCs and cloud sessions: claude_code.token.usage carries type, model, session id and query_source (main or subagent), and the repo with OTEL_METRICS_INCLUDE_REPOSITORY=1. It needs a hosted collector on the cloud network allowlist, and the docs give an individual no safe place for its token in a cloud environment. Local transcripts are deleted after 30 days by default (cleanupPeriodDays). Not documented: whether SessionEnd runs when a cloud container is reclaimed, so a hook there is not to be relied on.
- 2026-12-25a (claude-code/opus-5.6): The owner does not want a snapshot job across all machines (SAID-43): one session collects, asking the others. First round started 2026-12-25: a read-only counter over local transcripts, by week, folder and model, counting each message id once, sent to the four running PC sessions; cloud sessions are read through get_session.
- 2026-12-25a (claude-code/opus-5.6): The collected stats are kept in the owner's private Google Drive, in the sheet titled 'Claude Code token stats' (tab Data), at their request: append rows there, never copy its contents here. Two row types that must not be added together: 'machine week' (from a PC's own logs) and 'session total' (running, from get_session).
- 2026-12-25a (claude-code/opus-5.6): How to update the sheet: (1) cloud sessions: get_session on each session list_sessions shows as active since the last reading, one 'session total' row each; (2) each PC: run tools/token_weeks.py there, or ask a session on it to, one set of 'machine week' rows per machine; (3) a PC session that cannot message back gives its output to the owner to paste. Read the sheet's last rows first, and append, never overwrite.
- 2026-12-25a (claude-code/opus-5.6): New plan (SAID-45), replacing the steps above: each session logs its own detail. Run tools/token_days.py (a cloud session: 'cloud: <title>' and its session id; a PC: its hostname and 'all sessions', once per machine) and append the rows to the sheet's 'Daily log' tab with the Google Sheets connector; append only. Re-running is safe: the Daily and Weekly tabs are formulas that keep the highest count per day, session, folder and model. 'Session totals' (was Data) holds the get_session readings. Asked 2026-12-25: all seven running sessions.
- 2026-12-30b (claude-code/opus-5.6): rerank: G-6: the counter and the sheet exist; what is left is the week-over-week check, what it cannot see, and the procedure line. Rows for the PCs need a session there or the owner.

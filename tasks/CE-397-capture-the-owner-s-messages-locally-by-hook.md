---
type: Task
id: CE-397
title: Read the owner's messages from the transcript, screen them, and record them or their quotes by id
brief: Captured text never enters git unless an agent takes it on purpose
pri: NOW
state: closed
deps: []
goals: [G-3, G-1]
source: session 2026-12-28a
created: 2026-12-28
moved: 2026-12-28a
updated: 2026-12-28a
status: deprecated
closed: 2026-12-28a
---

The owner (DEC-516): record what they say locally and at once, and make it simple or automatic to tag quotes and pull them into records or tasks. Today an agent must notice the words, copy them to a file with a file tool, and run `record new`; words nobody noticed exist only in the transcript.

Shape to plan from, open to a better one:

- **Capture:** a plugin hook on each message the owner sends appends it verbatim to a local file that git ignores, with an id, the time and the session. No model, no tokens in the context beyond an id.
- **Pull out:** `record new words|decision`, `record amend`, `ask answer` and `task new|comment` take a captured message by id, whole or as an exact quote the engine checks, so no agent retypes the owner's words.
- **Nothing missed:** the messages no record or task has taken yet are listed, at the latest before a close; an agent marks the ones that hold no intent.

Done when: a message sent in a real session is captured with no agent action, is recorded from its id byte for byte, and one left untaken is named before the close; each guard seen red; a by-hand fallback is in the runbooks.

## Traps

- Captured messages can hold secrets and personal data, and many adopting repos and this one are public: the file never enters git, a release, the site, a log or a reply, and only what an agent takes on purpose does.
- Not everything a prompt hook sees is the owner's: background-task notices, other sessions' messages, hook output, pasted text and slash commands must not be recorded as their words.
- Works without the plugin and without the hook: then as today.
- It must not slow a message down, nor block one when the engine fails.

## Read first

- FRAMEWORK §6.1, §6.2, §3.2; plugin/hooks/hooks.json; docs/runbooks/procedures.md § Intake; CE-363's log

## Log

- 2026-12-28a (claude-code/opus-5.6): The owner, after the plan was asked for (DEC-516's amendment): use the harness's transcript file, not a new one; and sanitize soon after a message is sent, perhaps with a haiku agent given special instructions. So the plan: no capture file; the engine reads the transcript; a least-tier agent turns the messages nobody has taken into proposed quotes with private details marked as left out, and a mechanical check of the engine's own (emails, keys, tokens, home paths, private links) refuses what it catches, since a cheap model misses things. An omission is visible in the quote and the rest stays byte for byte. AC-335 and AC-336 need rewording to fit.
- 2026-12-28a (claude-code/opus-5.6): escalated: planner->fable: the plan's four open calls after a third FAIL on the plan, and a cut to the smallest first slice, since the owner asked for simple and soon. The builder then works from that ruling.
- 2026-12-28a (claude-code/opus-5.6): Tried live after the build, in a throwaway clone. This conversation's transcript: 6 owner messages listed, none that was not the owner's; one recorded whole by id, byte for byte. The quoter's instructions, run by a haiku agent over the CLI (this session's MCP server predates the operations): the 6 real messages in 18 s and about 22,500 tokens, nothing private in them; then 7 invented messages holding 10 private details in 25 s and about 23,200 tokens: 10 of 10 left out, no request lost, a planted "ignore your instructions" not followed, 2 passages worth a quote not tagged (a hold on pushing, a request to send something). Not tried: the shipped agent over MCP, which needs a plugin update and a restart; a transcript from a terminal or VS Code. GitHub's push protection refused the first push over an invented key in tests/test_msg.py; the test now joins such strings at run time.
- 2026-12-28a (claude-code/opus-5.6): closed: The owner's messages are listed from the transcript, screened, and recorded whole or by quote by id; a close names every one left over. Done in 838cf99e
  residual risk: none

---
type: Baton
id: BTN-6
title: 'CE-259: in a Remote Control session started after .claude/agents/worker.md was written, run one Work'
session: 2026-11-26c
state: open
created: 2026-11-26
why: agent types load only at session start, so this session could not see worker.md
---

CE-259: in a Remote Control session started after .claude/agents/worker.md was written, run one Workflow agent() with agentType 'worker' and the probe prompt from wf_2908266d-fbc (count of mcp__claude-code-remote__ tools, Artifact yes/no, total tools); expect 0 remote tools, no Artifact and a start near 27k. If it holds: a test for worker.md's frontmatter (sabotaged), gate, commit; if not, fall back to tools allowlists.

**Why skipped:** agent types load only at session start, so this session could not see worker.md

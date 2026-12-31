---
type: Task
id: CE-412
title: 'A gate split by project: a commit or push needs only the parts whose own files changed'
brief: opt-in; a file no part's scope holds must be refused by lint, never left ungated
pri: LATER
state: open
deps: []
goals: [G-6]
source: session 2026-12-31c
created: 2026-12-31
moved: 2026-12-31c
updated: 2026-12-31c
---

Let a repo that holds several projects gate each one on its own files: a commit or push needs only the parts whose scope its paths touch (owner, 2026-12-31).

`[gate.parts]` gives each part its own command and scope, but `[gate] require` names one scope, and both `gate.py::stale_parts` and `gate.py::covered` ask every part to have passed on that scope's id. So in a repo with a frontend, a backend and docs, a backend edit moves the required scope's id and makes the frontend part stale as well. Read from the code on 2026-12-31, not run.

## Plan

- Let the commit refusal and `--stale` ask only the parts whose own scope holds a changed path, each on its own scope's id; the push asks every part to be fresh on its own scope, never re-run.
- Records and docs are such a part: lint and the tests that read them.
- A part for what crosses projects (a test reading both sides) has a scope holding both.
- Kit README, gate runbook and FRAMEWORK §8.5 say how to lay it out.

## Traps

- It fails open: a file in the required scope that no part's scope holds would need no gate. Lint must refuse that, and the scope guard must fail a test that reads outside its part's scope.
- It loosens a gate rule: a fable review (DEC-529), and opt-in, so no repo's gate changes on upgrade.

## Read first

- DEC-296, DEC-301, CE-181, CE-276

## Owner words

> I think when docs are edited there would be different tests? Think of a repo as a kind of monorepo with multiple projects, each runs its own gate, and the context engine is one of these projects? Or does the fact that stories and SAIDs are tied to features and decisions which are tied to tests principles code etc mean there's crossover that requires running all gates? I feel like there should be a way to split the gate for docs and code , esp since audio workspace itself has a frontend and backend already and those should have separate gates (idk if it does now but if not there should be a task for it)

## Log

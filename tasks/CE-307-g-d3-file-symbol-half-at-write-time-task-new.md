---
type: Task
id: CE-307
title: 'G-D3 file::symbol half at write time: task new, section and comment'
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-10b
created: 2026-12-11
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

Follow-up of CE-213 (fable's ruling, planner->fable): the `file::symbol` half of G-D3 at write time.

CE-213 builds the record-id twin only (`task new`, `task section`). The hole left, as verified: `tasks` is in `[guards] links`, and `guards.py::links` walks `prose(text)` over the whole item, the `## Log` included, so a bad backticked `file::symbol` in `task new`, `task section` or `task comment` still turns the next milestone's HEAD lint-red.

Options to weigh: refuse only a symbol whose file exists but lacks the word; a warning instead of a refusal; having `links` skip the Log as `guards.py::cite_problems` does. Measure and date the cost of the repo-wide `guards.py::Files` scan on every board write before choosing. A refusal on every planned symbol would get worked around by dropping the backticks, which loses the citation.

## Log

- 2026-12-10b (claude-code/sonnet-5.5): Trap, from verify-1: working.py::Engine.section uses guards.py::added_refs, which tracks failures by line number; on an item that already fails G-D3, a section write that shifts lines below the old failure reports it as new and refuses the write. Only reaches items already lint-red; the fix is to compare by cited text, not line.
- 2026-12-11b (claude-code/sonnet-5.5): feedback 2026-12-11b: CE-312 (id-shape refusal at write time, US-31) is the record-id side of the same guard; zanzibar's slip was a run-together id, not a bad file::symbol cite.
- 2026-12-24b (claude-code/sonnet-5.6): closed: task new and task section refuse a file::symbol lint would fail (4350e63c, DEC-500)
  residual risk: none

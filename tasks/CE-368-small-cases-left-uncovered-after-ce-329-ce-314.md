---
type: Task
id: CE-368
title: Small cases left uncovered after CE-329, CE-314 and CE-312
pri: LATER
state: closed
deps: []
goals: [G-6]
source: session 2026-12-24b
created: 2026-12-24
moved: 2026-12-24b
updated: 2026-12-24b
status: deprecated
closed: 2026-12-24b
---

Small uncovered cases and wording left over from CE-329, CE-314 and CE-312.

- No permanent test: `decision unlink` by alias; a backticked `claimed by` cell; `criterion new` with several claiming files; the "also claimed in" reply when the cell is kept (CE-314).
- A `decisions.py` import note says no operation removes a link; FRAMEWORK §5.5's uncommitted-write list lacks unlink.
- Unlinking the only closed task of an agent's BUILT call passes while another entry remains.
- decision-link.md has an awkward line break after "which takes a board item only:".
- `record new` does not check the other link fields (refs, creates, amends, retires).
- `tests/test_decisions.py::test_record_new_refuses_a_text_citing_an_id_no_record_has_before_anything_is_written` holds run-together cases with no AC-255 mark.

## Traps

- none yet

## Read first

- DEC-485, DEC-486, DEC-487

## Log

- 2026-12-24b (claude-code/sonnet-5.6): closed: record new checks its other id links, unlink keeps the last closed task, and the small cases have tests (e864602f, 4882732b, DEC-497)
  residual risk: none

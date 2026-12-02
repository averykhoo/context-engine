---
type: Task
id: CE-269
title: 'Follow OKF v0.3: superseded_by as a path, a version pin and defined-keys guard, okf_version index.md, migrate this repo'
brief: Engine and this repo only (DEC-372); read both superseded_by shapes for one release so downstream repos stay green
pri: NOW
state: closed
deps: []
goals: [G-2, G-5]
source: session 2026-12-02a
created: 2026-12-02
moved: 2026-12-02a
updated: 2026-12-02a
status: deprecated
closed: 2026-12-02a
---

Follow OKF v0.3 in the engine and this repo (DEC-372). The other repos come later, as their own task.

## Plan (Fable's opinion, .scratch/okf-v03/fable-opinion.md, adjusted by the downstream census)

1. **Version pin and guard.** Add `okf.SPEC_VERSION = "0.3"` and a static set of the keys OKF v0.3 defines (§4.1, §5, §8.1, §10.2). Add a lint guard that refuses a `context.toml` kind key, or an engine-written key, that OKF defines with another shape.
   - Its first red is free: `superseded_by = list`.
   - For one release, a list-valued `superseded_by` on a record only warns. The remedy names the migration command and the kit README step, so a re-pinned downstream repo stays green.
2. **`superseded_by` becomes one relative path** (`DEC-125-<slug>.md`, same directory, no leading `/`).
   - Add a `path` type in `context.toml`'s `[kinds.*].types` and the kit template.
   - The engine derives the id from the `<ID>-` filename prefix and refuses when the target's own `id` disagrees.
   - `supersedes` stays a list of ids (OKF does not define it).
   - Update every site in .scratch/okf-v03/census.md § A: decisions.py::LINK_FIELDS/BACKLINK, guards.py::MIRROR/RETIRE_KEYS, working.py, ops.py::record_retire, tests, criteria AC-39/72/73/112/187, tools/sabotage_ce49.py, tools/sabotage_ce5.py, tools/check_decision_import.py.
   - Read both shapes for one release.
3. **A narrow migration command** that rewrites a list-valued `superseded_by` to the path form.
   - It has a dry run by default, writes one op line per file, never touches `body_sha` or the text above `## Amendments`, and fixes only this key.
   - Run it here on DEC-88, DEC-91 and DEC-107.
   - Give it a by-hand step in manual-mode (DEC-20).
   - The general migration op stays deferred.
4. **Bundle-root `index.md`** with `okf_version: "0.3"` in each bundle dir, tied to the pin by the guard.
   - First prove that the board, the kind globs, G-D11 and `site build` skip it. A misread `index.md` in `tasks/` would break the board.
5. **Text.**
   - FRAMEWORK §9.3 and §9.3.1: v0.3, the new URL, the path form, the `index.md` keys, both link forms valid, unknown keys MUST be kept, the `stale_after` row as our own profile rule. Remove the false claim that records use bundle-relative links.
   - README's upstream URL.
   - "v0.2" in docs/runbooks/manual-mode.md and its kit copy, kept byte-equal.
   - guards.py's "OKF §5.5" wording.
   - An upgrade stamp in docs/framework/RELEASE-NOTES.md with its kit README "Steps by pin" line (tests/test_release_notes.py).

## Agent calls, PROVISIONAL (flag in the close)

- **Dual read for one release, and the narrow migration command.** The owner had not answered either when this task was filed.
- **`stale_after` stays offset-only, as a documented profile rule.** No record carries it. A bare date means 08:00 here (UTC+8). The owner leaned toward following the spec but did not choose. Matching the spec costs about 2 src sites, about 46 test lines and new wording for AC-150 and AC-190.
- **No key prefixing, no key-name map, no migration of extension dates.** Fable recommended this, the owner did not object, and DEC-372 records it.

## Traps

- Sabotage every new guard and refusal (DEC-11), with a fresh bytecode cache.
- The decisions' text above `## Amendments` is stamped, but frontmatter is not (okf.py::body_sha). Write through operations, never by hand.
- Kit copies must stay LF and byte-equal (CE-46).

## Read first

- .scratch/okf-v03/fable-opinion.md, census.md, downstream.md, SPEC-v0.3.md (verbatim)
- docs/framework/FRAMEWORK.md §9.3, §9.3.1

## Log

- 2026-12-02a (claude-code/claude-sonnet-5-5): escalated: planner->fable, 3 calls
- 2026-12-02a (claude-code/claude-sonnet-5-5): G-D14 built: lint holds the keys OKF v0.3 defines to their shapes, reads a list-valued superseded_by and notices it in orient until 0.7; SPEC_VERSION pinned 0.3 (step 1)
- 2026-12-02a (claude-code/claude-sonnet-5-5): closed: CE-269: OKF v0.3 followed; verifier PASS (39/39 sabotages red), gate 2380 passed, Linux gate green
  residual risk: INV-270

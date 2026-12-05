# CE-237 step 3 backlog batches

FROZEN 2026-12-05. A snapshot of the PROVISIONAL decisions grouped by task; rebuild, never edit.

Built from HEAD 7140b777fc342e815b491113fecd92b680d5a2d0 on 2026-12-05. Census at build: 164 ACCEPTED, 13 BUILT, 199 PROVISIONAL, 1 REJECTED, 3 SUPERSEDED decisions; 199 PROVISIONAL. Read-only; no record written.
Step 3 must re-run the census first and rebuild if the PROVISIONAL count or HEAD's decisions differ (plan Rulings 5).
Pre-flags are hints to the arbiter, not verdicts: A1 = refs/body names supersedes, relaxes, narrows or amends an owner record; F3 = a commit of the task touches a kit path; F4 = refs an owner record and no AC-; F7 = refs a decision in the same batch. The arbiter's brief must name docs/evidence/reviewer-accepts-fable-2026-11-13.md section 3 (thin-story list; DEC-378).


## CE-17 (2)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-375 | CE-17: AC-60 reworded to what is built; parallel gate parts deferred to CE-135 | claude-code/claude-sonnet-5-5 | CE-17 |  |
| DEC-376 | CE-17: G-V1 stays in FRAMEWORK 11.2 (add when the trigger fires), not the 11.1 minimum set | claude-code/claude-sonnet-5-5 | CE-17 |  |

## CE-18 (2)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-322 | CE-18 build-or-defer: rollback and close is designed (FRAMEWORK 6.13) and done by hand; the engine operation session rollback is deferred to CE-215 | claude-code/claude-opus-5-5 |  | F3 |
| DEC-323 | Rollback and close undoes records by their operations and files by path, never by revert, reset, stash or file restore; owner's word only; ends in a kind: close entry | claude-code/claude-opus-5-5 |  | F3 |

## CE-40 (5)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-317 | CE-40 deliverable shape: one evidence doc docs/evidence/global-claude-md-audit-<session>.md, ACTIVE-PLAN naming only CE-40, with the trimmed global text as one 4-backtick fenced block in its section 4; no separate raw file, no tracked test | claude-code/claude-opus-5-5 |  |  |
| DEC-318 | Trimmed global CLAUDE.md keeps machine and harness facts verbatim, adds a framework-repo pointer, re-homes framework-shaped rules the framework lacks, and offers an optional at-most-10-line baseline for non-framework repos (DEC-162) | claude-code/claude-opus-5-5 |  |  |
| DEC-319 | Global-vs-framework divergences (subagent model default, HANDOFF read in full, BROKEN repros and verification first-hand) are flagged in CE-40's doc, not resolved | claude-code/claude-opus-5-5 |  |  |
| DEC-320 | GAP rules (.scratch sweep four classes, auditor's own report dir, eager commit on a green gate, CI/CD config out of feature branches) are not moved into the kit inside CE-40; a LATER follow-up carries the kit change | claude-code/claude-opus-5-5 |  |  |
| DEC-321 | CE-40 closes once its doc is committed and verified (doc freeze, then task close), with the owner's paste of section 4 as a Still owed line | claude-code/claude-opus-5-5 |  |  |

## CE-56 (8)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-229 | Kit task prefix: the template holds the placeholder TASK; init on a repo with no context.toml refuses without --prefix task=, and its dry run warns instead | claude-code/claude-opus-5-5 |  | F3 |
| DEC-230 | Prefix form: init takes 2 to 5 capitals; config load refuses only a prefix that is not capital letters, so configs from the old kit (D, S, T) keep loading | claude-code/claude-opus-5-5 |  | F3 |
| DEC-231 | Lint G-D2 reds a task prefix equal to a standard (DEC, STORY, AC, ASK, RISK, GOAL, BATON, PAUSE) or reserved (EXP, HAZ) one; other kinds' prefixes are not checked | claude-code/claude-opus-5-5 |  | F3 |
| DEC-232 | Goal ids: GOAL-n, G-n and legacy Gn read as one goal by number; a new write must use the charter's spelling; no config key | claude-code/claude-opus-5-5 |  | F3 |
| DEC-233 | Register ids: the register's entries' prefix, else the last logged register.append id's, else RISK; mixed prefixes refuse filing; numbers continue across prefixes; no config key | claude-code/claude-opus-5-5 |  | F3 |
| DEC-234 | Prefix census: init on a new repo warns, never refuses, where a kind prefix already appears in tracked files (git ls-files; no git, no census) | claude-code/claude-opus-5-5 |  | F3 |
| DEC-235 | kit/contract.md keeps its D-4..9 example: changing contract text reds G-D0 in every adopted repo until it upgrades | claude-code/claude-opus-5-5 |  | F3 |
| DEC-236 | The standard and reserved prefix sets live once, in config.py::STANDARD_PREFIXES and config.py::RESERVED_PREFIXES | claude-code/claude-opus-5-5 |  | F3 |

## CE-93 (6)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-78 | FRAMEWORK.md's pre-rewrite archive is named FRAMEWORK-v0.5-2026-10-23.md | claude-code/claude-opus-5-5 |  | F3 |
| DEC-79 | Release notes and pointers for cut text live outside FRAMEWORK.md, since AC-33 keeps ids out of it | claude-code/claude-opus-5-5 |  | F3 |
| DEC-80 | Engine internals move from FRAMEWORK.md to docs/engine.md | claude-code/claude-opus-5-5 |  | F3 |
| DEC-81 | Build status leaves FRAMEWORK.md for the board: Not checked sentences and board items, no generated status table yet | claude-code/claude-opus-5-5 |  | F3 |
| DEC-82 | CE-93's rewrite changes no rule and no section number; DEC-50's trap-lifetime rule waits for CE-29 | claude-code/claude-opus-5-5 |  | F3 |
| DEC-83 | FRAMEWORK 5.5 rule 5 keeps the tree-hash lock standard; the per-repo lock is a deviation filed as CE-135 | claude-code/claude-opus-5-5 |  | F3 |

## CE-99 (1)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-68 | CE-99: the last-rerank line lives in the charter; task goals are a G-I1 check on open tasks | claude-code/claude-opus-5-5 |  | F3 |

## CE-113 (5)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-73 | A delegated ruling keeps the owner's words above a ## Ruling section and names who ruled in ruled_by | claude-code/claude-opus-5-5 |  | F3 |
| DEC-74 | A delegated ruling's actor is 'owner asked'; lint refuses only a lone owner or human actor | claude-code/claude-opus-5-5 |  | F3 |
| DEC-75 | G-I3 is a new guard for delegated rulings, not a clause of G-I2, and skips superseded decisions | claude-code/claude-opus-5-5 |  | F3 |
| DEC-76 | Where ruled_by shows: the question's answered mapping, the log line, the decision index, the kit contract and the schema | claude-code/claude-opus-5-5 |  | F3 |
| DEC-77 | Delegated-ruling provenance applies going forward; a frozen record is fixed by recording again and superseding | claude-code/claude-opus-5-5 |  | F3 |

## CE-126 (9)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-274 | CE-126: the op-line lane key is `lane` (DEC-84's word), set from CE_AGENT, the global --agent or the MCP `agent` parameter; it sits right after `session` and is absent when unset | claude-code/claude-opus-5-5 |  | F3 |
| DEC-275 | CE-126: a lane is any ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ token, not checked against the board (the task id is recommended); empty or whitespace means no lane; `*` is reserved as EVERY_LANE | claude-code/claude-opus-5-5 |  | F3 |
| DEC-276 | CE-126: every lane is taken by the session close, the session pause AND the pause record (DEC-84 named only the close; a pause ends the session's work the same way) | claude-code/claude-opus-5-5 |  | F3 |
| DEC-277 | CE-126: the coordinator-only ops refuse a lane: session start, close, pause and pause open | claude-code/claude-opus-5-5 |  | F3 |
| DEC-278 | CE-126: the MCP `agent` parameter is per call only: never remembered in the server state, and no CE_AGENT fallback in the shared server process | claude-code/claude-opus-5-5 |  | F3 |
| DEC-279 | CE-126: a commit or milestone with no lane takes only unlabelled lines; no new commit flag, and --sweep is unchanged | claude-code/claude-opus-5-5 |  | F3 |
| DEC-280 | CE-126: an unparseable op line's lane is read from its text, and the line stays with that lane (CE-128 extended) | claude-code/claude-opus-5-5 |  | F3 |
| DEC-281 | CE-126: G-W7 reds an op line whose `lane` value is malformed | claude-code/claude-opus-5-5 |  | F3 |
| DEC-282 | CE-126: no `Lane:` commit trailer | claude-code/claude-opus-5-5 |  | F3 |

## CE-136 (1)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-120 | OKF profile (FRAMEWORK §9.3): build the stale_after refusal and the charter_status read; cut the generated log.md and generated.by | agent (claude-opus-5-5) |  | F3 |

## CE-154 (5)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-224 | Pointer reds are a multiset: doc archive matches G-D3 failures before and after by doc and message with the leading `line N:` blanked, counting the doc and its archived copy as one doc (CE-154) | claude-code/claude-opus-5-5 |  | F3 |
| DEC-225 | A prune never changes the doc's own declaration: `doc archive --lines` refuses a cut after which G-D4 reads a different declaration in the doc itself, a word where there was none included, whatever `[guards] liveness_given` gives it | claude-code/claude-opus-5-5 |  | F3 |
| DEC-226 | Long frontmatter gets a FROZEN key: when the ARCHIVED line would fall past G-D4's window and the frontmatter has no `liveness:` key, the archived copy gets `liveness: FROZEN  # ARCHIVED <date>` as its first frontmatter key; a `liveness:` key outside the window refuses the archive | claude-code/claude-opus-5-5 |  | F3 |
| DEC-227 | Table and archive file: the redirect table and `<stem>-pruned.md` may carry uncommitted changes only where an uncommitted op line (any session's) names them; the doc being archived must be clean | claude-code/claude-opus-5-5 |  | F3 |
| DEC-228 | Re-read before writing: doc archive re-reads the doc, the archive file and the table before its first write, and refuses, writing nothing, if any changed since it read them | claude-code/claude-opus-5-5 |  | F3 |

## CE-155 (2)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-203 | CE-155: stale_after is refused at write time by record new, task set and decision set, as G-D4's twin: the three writers that take caller fields refuse an empty, non-instant or already-passed stale_after (guards.instant + Engine.now) before any byte; off with G-D4 like the G-I1/G-I2/G-I3 twins; criteria cells and register lines have no engine writer and stay lint's alone | claude-code/claude-opus-5-5 |  | F3 |
| DEC-204 | CE-155: the write-time stale_after stop ignores liveness and mirrors lint's boundary: it refuses on a closed item too (a bad or past value is never useful and goes red on reopen), and only now > stale_after counts as expired, exactly as guards.py::stale reads it (an instant equal to now is taken) | claude-code/claude-opus-5-5 |  | F3 |

## CE-158 (1)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-175 | Owner-question bodies are read by their part names and list nesting, and task section adds a section above the Log | claude-code/claude-opus-5-5 |  | F3 |

## CE-165 (4)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-288 | CE-165: a guards receipt's not run counts only when it opens the receipt or is said of the gate in the same clause (INV-86), not the literal whole-receipt reading | claude-code/claude-opus-5-5 |  | F3 |
| DEC-289 | CE-165: INV-86 is edited in place to the narrowed residual, not retired: the receipt check stays a presence check | claude-code/claude-opus-5-5 |  | F3 |
| DEC-290 | CE-165: AC-113's housekeeping Writes cell is pinned to only through hk_ operations with an optional each logged as mechanical, any other clause red | claude-code/claude-opus-5-5 |  | F3 |
| DEC-291 | CE-165: AC-160's lock pin asserts the OS lock is held at the read, write and op line, covers criterion_set, and leaves doc_freeze's identical gap | claude-code/claude-opus-5-5 |  | F3 |

## CE-171 (4)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-210 | decision import lists sub-headings apart: the dry run's `## Sub-headings kept inside entries` lists every `###` to `######` heading kept inside an entry, separate from the `#`/`## ` list, which stays the short, risky one | claude-code/claude-opus-5-5 |  | F3 |
| DEC-211 | an entry-less log's import refusal names its `###` headings: parse_log stays a pure reader, plan_import is the layer that refuses | claude-code/claude-opus-5-5 |  | F3 |
| DEC-212 | import line numbers are those of the file given: the dry-run doc names that file, and there is no mapping to a log as it was before normalising | claude-code/claude-opus-5-5 |  | F3 |
| DEC-213 | CE-171 part 4 (aliasing a bare unhyphenated id such as D17 at import) is split into its own task: no pinned design, and it needs a CLI/MCP knob and kit wording | claude-code/claude-opus-5-5 |  | F3 |

## CE-176 (3)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-237 | A push made while no session was open is recorded by a `pushed:` receipt on a later session close (--pushed), not by a new op: orient stops flagging it once any close's receipt names a prefix of its commit hash (CE-176) | claude-code/claude-opus-5-5 |  | F3 |
| DEC-238 | The `pushed` receipt's form is `<hash>[, <hash>...]: <note>`: 7 to 40 hex chars each, each resolving to a commit in this repo, and a non-empty note; session close refuses anything else before its first write (CE-176) | claude-code/claude-opus-5-5 |  | F3 |
| DEC-239 | The acknowledged Upstream line keeps the push state and names the close that recorded it: `- the last push to <up>: <sha>, at <t> (while no session was open; recorded in <key>'s close)` (CE-176) | claude-code/claude-opus-5-5 |  | F3 |

## CE-177 (6)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-258 | CE-177: orient detects no MCP server by a mark the server writes on its first tool call, not by reading Claude Code's config | claude-code/claude-opus-5-5 |  | F3 |
| DEC-259 | CE-177: the MCP mark is sticky: written once, never refreshed; deleting it brings the notice back | claude-code/claude-opus-5-5 |  | F3 |
| DEC-260 | CE-177: orient's MCP notice has no opt-out: rank 2, shown until a tool call writes the mark (DEC-155) | claude-code/claude-opus-5-5 |  | F3 |
| DEC-261 | CE-177: next_steps puts MCP registration after the kit commit and before session start, its command built from sys.executable | claude-code/claude-opus-5-5 |  | F3 |
| DEC-262 | CE-177: contract and FRAMEWORK 11.1 unchanged, no framework bump; 6.9 and 8.0.2 follow DEC-155 | claude-code/claude-opus-5-5 |  | F3 |
| DEC-263 | CE-177: the MCP mark is machine state in the gitignored lock dir: not op-logged, not committed, a write failure swallowed | claude-code/claude-opus-5-5 |  | F3 |

## CE-178 (6)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-264 | CE-178: legacy board history is kept on the import op line (as), not exempted from G-W7; a later hand edit stays red | claude-code/claude-opus-5-5 |  | F3 |
| DEC-265 | CE-178: the import path is a new op, task import <file> (JSON Lines of id, fields, body), not a Store helper or a markdown directory | claude-code/claude-opus-5-5 |  | F3 |
| DEC-266 | CE-178: as on an import line is opt-in (create_many keep_history), so task new --id and decision import cannot launder a chosen moved | claude-code/claude-opus-5-5 |  | F3 |
| DEC-267 | CE-178: a legacy value the schema does not take (a plain date in a session-key field) is refused naming line and id, never converted | claude-code/claude-opus-5-5 |  | F3 |
| DEC-268 | CE-178: task import invents nothing (no defaulted moved, updated, source or body) and runs no tier-cap, deps or goals check | claude-code/claude-opus-5-5 |  | F3 |
| DEC-269 | CE-178: task import has no --dry-run and is not a commit milestone, as decision import is not | claude-code/claude-opus-5-5 |  | F3 |

## CE-184 (4)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-270 | CE-184: init warns where the checkout converts line endings and writes no git config or eol attribute: DEC-94 stands; the remedy is the per-clone fix in the kit README, which the owner applies | claude-code/claude-opus-5-5 |  | F3 |
| DEC-271 | CE-184: the line-ending fix the kit names is core.autocrlf=input, not false: under input a CRLF working file hashes as its LF blob and a commit normalises it, while false shows phantom modifications and can commit CRLF | claude-code/claude-opus-5-5 |  | F3 |
| DEC-272 | CE-184: eol_warnings detects by the repo holding .git, core.autocrlf true/yes/on/1, and context.toml's text/eol attributes. Known gaps: core.eol=crlf with a text attribute, and pins that cover other paths but not context.toml | claude-code/claude-opus-5-5 |  | F3 |
| DEC-273 | CE-184: the gate's content id stays byte-exact (no CRLF normalisation in gate.py::_fingerprint): a false red is preferred over a false green, and a new id algorithm would stale every recorded row | claude-code/claude-opus-5-5 |  | F3 |

## CE-187 (1)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-174 | Owner decisions recorded PROVISIONAL before CE-187 are migrated by decision accept --owners | claude-code/claude-opus-5-5 |  | F3 |

## CE-188 (3)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-244 | CE-188: HOLD is a fifth pri tier, last after SOMEDAY, on the task kind only, keyed on the literal name with no config key: rejected [working] hold key, SOMEDAY-as-hold or rename, a held flag/label, HOLD on the question kind (refs DEC-162) | claude-code/claude-opus-5-5 | DEC-162 | F3 F4 |
| DEC-245 | CE-188: held means never ready: G-W5's NOW rule, the task close / session close empty-NOW warnings and orient's rerank due count only items not at HOLD; orient flags a NOW/NEXT item whose dep is held; promote into or out of HOLD is unrestricted: rejected owner-only release refusal, hiding HOLD rows from task list, a lint nag when the enum lacks HOLD (refs DEC-162) | claude-code/claude-opus-5-5 | DEC-162 | F3 F4 |
| DEC-246 | CE-188: the rerank skips HOLD by procedure (step 1 reads no HOLD item, step 2 checks no move touches one); an item enters HOLD with a task comment naming what releases it: rejected an engine-side rerank list, there is no rerank op to make it mechanical (refs DEC-162) | claude-code/claude-opus-5-5 | DEC-162 | F3 F4 |

## CE-189 (4)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-214 | Duplicate live decision titles are a new intent guard G-I4: not a clause of G-I3 (delegated rulings) or G-W4 (status agreement), so `[guards] off` can drop it alone | claude-code/claude-opus-5-5 |  | F3 |
| DEC-215 | G-I4 current means not `status: deprecated` (REJECTED and DEFERRED count, as G-I3 reads current); titles compare case-folded with runs of whitespace collapsed, nothing else normalised (DEC-162: mechanical only) | claude-code/claude-opus-5-5 |  | F3 |
| DEC-216 | G-I4 is lint-only: no write (record new, ask answer, decision set title=) refuses a duplicate title, since a replacement is recorded with the old title before `decision supersede` runs (DEC-92 own birth) | claude-code/claude-opus-5-5 |  | F3 |
| DEC-217 | DEC-162 relates/narrows link kind is met by the existing `refs` and `relaxes`/`narrowed_by` links (CE-5); no new link field or `--rel` alias; `_link_rel` remedy and manual-mode decision link now name `--rel refs` | claude-code/claude-opus-5-5 |  | F3 |

## CE-190 (4)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-247 | CE-190 grant shape: --grant on `ask answer` and `ask new --answered`; the words verbatim in the question's `## Grant` section, hashed into `answered: {on, session, grant}` with no `decision` key; G-W4 checks the hash, `task section` refuses Grant (refs DEC-162) | claude-code/claude-opus-5-5 | DEC-162 | F3 F4 |
| DEC-248 | CE-190 ledger half: a grant writes a `granted:` stub bullet, carried as a close receipt; `session close` refuses a summary that does not quote each grant's words (whitespace-collapsed); the engine writes no summary line (DEC-178's reasons); a grant then a pause or abandon is Not checked | claude-code/claude-opus-5-5 | DEC-162, DEC-178 | F3 F4 |
| DEC-249 | CE-190 grant refusals, before any write: a decision title, a ruling or ruled_by, empty words, a `## ` heading line in the words, an unset [working] ledger, a session with no open stub | claude-code/claude-opus-5-5 | DEC-162 | F3 F4 |
| DEC-250 | CE-190: `ask answer` without --grant has its empty title refused by the engine; the CLI drops required=True on --title and the op's title defaults to \"\ | claude-code/claude-opus-5-5 | DEC-162 | F3 F4 |

## CE-191 (1)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-178 | CE-191: session close warns of an empty NOW on its reply's first line, from the board it leaves | agent (claude-opus-5-5) |  | F3 |

## CE-192 (6)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-218 | Engine default is a named constant: config.py::GATE_RECEIPT holds the kit pattern; Working.gate_receipt defaults to it and AC-32's test pins it equal to context.toml.template's value | claude-code/claude-opus-5-5 |  | F3 |
| DEC-219 | Explicit '' stays the off switch: gate_receipt = '' turns the check off and an absent key means the default; no separate None sentinel | claude-code/claude-opus-5-5 |  | F3 |
| DEC-220 | Test fixtures given matching receipts: fixture ledgers and receipts() quote a pass count rather than opting out of the default, so the suite runs under the shipped default | claude-code/claude-opus-5-5 |  | F3 |
| DEC-221 | Remedies name the way out for gates with no pass count: the session close refusal and the lint G-W6 remedies say to fit [working] gate_receipt to the gate's result line or set it to  | claude-code/claude-opus-5-5 |  | F3 |
| DEC-222 | INV-86 left alone: the default keeps the kit's loose 'not run' match; tightening it is CE-165's job | claude-code/claude-opus-5-5 | INV-86 | F3 |
| DEC-223 | gate_receipt is on by default in the engine; '' turns it off | claude-code/claude-opus-5-5 | DEC-162 | A1 F3 F4 |

## CE-193 (1)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-316 | CE-193 pick-up 2026-11-08: entry 3 done, no task; 5 and 10 one task; 11 a bug; CE-193 stays open | claude-code/claude-opus-5-5 |  | F3 |

## CE-196 (7)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-251 | CE-196: register retire keeps the entry: heading `(retired <session>: <why>)` plus a last `retired:` line (INV-97's hand form); never deleted, never undone | claude-code/claude-opus-5-5 |  | F3 |
| DEC-252 | CE-196: Entry.risk is the bare risk with the retired marker parsed off and Entry.head the heading as written, so G-W13 and re-close idempotency key on the risk, retired or not | claude-code/claude-opus-5-5 |  | F3 |
| DEC-253 | CE-196: register retire --into merges: why becomes `merged into <id>[, <why>]`; the live target gains, or extends, one `merged:` line | claude-code/claude-opus-5-5 |  | F3 |
| DEC-254 | CE-196: register retire's why is one line without brackets (the heading marker is parsed by brackets); empty only with --into | claude-code/claude-opus-5-5 |  | F3 |
| DEC-255 | CE-196: register show counts retired entries in N, adds `, M retired`, prints the merged and retired lines and the heading as written | claude-code/claude-opus-5-5 |  | F3 |
| DEC-256 | CE-196: G-W13 fails a register entry whose heading marker and `retired:` line disagree | claude-code/claude-opus-5-5 |  | F3 |
| DEC-257 | CE-196: register retire is not a milestone: it rides along, DEC-36's list unchanged | claude-code/claude-opus-5-5 |  | F3 |

## CE-197 (1)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-171 | Co-Authored-By on every engine commit: from --co-author, --model, CE_CO_AUTHOR, then the actor's model; none for a person | claude-code/claude-opus-5-5 |  | F3 |

## CE-237 (3)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-378 | CE-237: this repo's thin-story list is evidence reviewer-accepts-fable section 3, via DEC-342 | claude-code/claude-sonnet-5-5 | DEC-342 | F3 F4 |
| DEC-379 | CE-237: the NEEDS CONTEXT shape in ask_problems was in scope (DEC-343) | claude-code/claude-sonnet-5-5 | DEC-343 | F3 F4 |
| DEC-380 | CE-237: a NEEDS CONTEXT ask closes with ask answer after the story amendment | claude-code/claude-sonnet-5-5 | DEC-343 | A1 F3 F4 |

## CE-239 (1)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-347 | A lint failure inside an append-only body exits through a per-record waiver, not grandfathering | claude-code/claude-opus-5-5 |  | F3 |

## CE-251 (1)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-377 | decision accept --owners holds back owner decisions whose amendments hold hand-written text, and lists them | claude-code/claude-sonnet-5-5 | DEC-162, DEC-342, DEC-347 | A1 F3 F4 |

## CE-264 (1)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-362 | The plugin ships five role types with a tools allowlist beside the worker (CE-264's ship calls) | agent (claude-opus-5-5) | DEC-361, DEC-358, DEC-359, DEC-360 | A1 F3 F4 |

## CE-269 (1)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-373 | CE-269's calls: dual read for one release, a narrow migrate command, offset-only stale_after, no key prefixing, index.md by hand, warning in orient, window ends at 0.7 | agent (claude-opus-5-5; calls 5-7 ruled by claude-fable-5-1) | DEC-372 | A1 F3 F4 |

## OWNER-ASKED (hold pending CE-251) (4)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-162 | Adopt fable's 2026-11-06b advice on the owner review queue | owner asked | DEC-97, DEC-110, DEC-120, DEC-88, DEC-125, DEC-126, DEC-112 |  |
| DEC-344 | CE-40: regenerate the trim proposal; fable's verdict APPLY WITH CHANGES, four made; the paste waits on the owner | owner asked |  |  |
| DEC-346 | CE-182: move the locked DLL names to a trash folder that a logon RunOnce deletes | owner asked |  |  |
| DEC-364 | Role types load Monitor, TaskStop and the web tools on demand through ToolSearch; no engine MCP wildcard | owner asked |  |  |

## untasked (86)

| id | title | actor | refs | pre-flags |
|---|---|---|---|---|
| DEC-6 | First trial repo: adhoc-microphone-array; intervals second | agent (claude-opus-5-5) |  |  |
| DEC-27 | INV-n is the id prefix for residual-risk register entries | claude-code/claude-opus-5-5 |  |  |
| DEC-97 | The kit ships the agent roster as FRAMEWORK §6.6 text, not as .claude/agents/*.md named agents | agent (claude-opus-5-5) |  |  |
| DEC-110 | task close refuses --residual none when the design review lists a residual, and its Log names every INV id the close files | agent (claude-opus-5-5) |  |  |
| DEC-136 | Tier-0 housekeeping: the session runs hk run start/close; the hook only shows orient's owed line; the gate only checks | agent (claude-opus-5-5) |  |  |
| DEC-137 | hk comment is tier 0 for Session-trailered commits whose title leads with ids; the rest stays tier 1 | agent (claude-opus-5-5) |  |  |
| DEC-138 | CE-6 close-out scope: split hk.ratchet (CE-168) and ledger rotation (CE-169), drop adopt-and-close, build session touch and G-W11 | agent (claude-opus-5-5) |  |  |
| DEC-139 | session touch on a stub that is not open names a remedy per stub kind, not one --follows remedy | agent (claude-opus-5-5) |  |  |
| DEC-140 | G-W11 skips only when git says the clone is shallow; a repo without git is still checked | agent (claude-opus-5-5) |  |  |
| DEC-141 | hk comment's no-key case is a caller key with no ledger entry, refused with the remedy --since <rev> | agent (claude-opus-5-5) |  |  |
| DEC-142 | Single-item hk comment needs no Session: line; the scan lists untrailered id-led commits as foreign and skips closed ids silently | agent (claude-opus-5-5) |  |  |
| DEC-143 | hk run is not a milestone itself; it commits once at its end only when one of its writes is a milestone | agent (claude-opus-5-5) |  |  |
| DEC-144 | An hk run phase skips hk stamp when no question kind is configured; its commit takes the batch's title | agent (claude-opus-5-5) |  |  |
| DEC-145 | G-W10 counts operations as writes, with the op log lines beside them; the count line ends the reply | agent (claude-opus-5-5) |  |  |
| DEC-146 | CE-6 close: coverage reading G-W10 as built goes to CE-164; the close clause is narrowed | agent (claude-opus-5-5) |  |  |
| DEC-164 | A close that leaves the banner records banner: kept <key>, and G-W1 accepts it (CE-195) | claude-code/claude-opus-5-5 | DEC-163, US-21 | F4 |
| DEC-165 | session close runs hk run close, the entry and an optional banner in one batch and one commit (CE-195) | claude-code/claude-opus-5-5 | DEC-163, US-21 | F4 |
| DEC-166 | session start --continues is a link of its own, beside --follows, and orient reads the thread (CE-195) | claude-code/claude-opus-5-5 | DEC-163, US-21, DEC-105 | F4 |
| DEC-167 | orient generates the last close and the last push; no review queue until CE-187 (CE-195) | claude-code/claude-opus-5-5 | DEC-163, US-21 | F4 |
| DEC-168 | Orient serves Last close after the banner, and drops it whole when the banner would be cut | claude-code/claude-opus-5-5 |  |  |
| DEC-169 | A banner is kept only once a close has written it under CE-195 | claude-code/claude-opus-5-5 |  |  |
| DEC-172 | context-engine commit adds its trailers to a last paragraph only when it holds a closing trailer; Sabotage lines stay body | claude-code/claude-opus-5-5 |  |  |
| DEC-176 | A record that does not parse is a lint failure naming it, never a crash (CE-161) | claude-code/claude-opus-5-5 |  |  |
| DEC-179 | task new --body-file: an empty file gives the default body | claude-code/claude-sonnet-5-5 |  |  |
| DEC-180 | task new: --body and --body-file are mutually exclusive | claude-code/claude-sonnet-5-5 |  |  |
| DEC-181 | task new --body-file: no runbook, kit or MCP change | claude-code/claude-sonnet-5-5 |  |  |
| DEC-182 | Orient parts pinned in manual-mode from source | claude-code/claude-opus-5-5 |  |  |
| DEC-183 | Conditional orient parts as continuations | claude-code/claude-opus-5-5 |  |  |
| DEC-184 | Orient part ranks unpinned | claude-code/claude-opus-5-5 |  |  |
| DEC-185 | AC-110 row dated | claude-code/claude-opus-5-5 |  |  |
| DEC-186 | Derive OKF status in the Store, not an Engine op (CE-179) | claude-code/claude-sonnet-5-5 |  |  |
| DEC-187 | A board item whose status contradicts its state is refused at create, never overwritten (CE-179) | claude-code/claude-sonnet-5-5 |  |  |
| DEC-188 | Scope of the status derivation: literal state closed on board kinds only (CE-179) | claude-code/claude-sonnet-5-5 |  |  |
| DEC-189 | Criterion id allocation counts a superset of lint's rows: every id-led row of any table outside fenced code | claude-code/claude-sonnet-5-5 |  |  |
| DEC-190 | decision link's refusal of a non-criterion id names the first criteria_rows problem when lint cannot read part of the file | claude-code/claude-sonnet-5-5 |  |  |
| DEC-191 | store.py::Store._criterion_prefixes keeps its own raw regex for now (store.py imports nothing from guards.py) | claude-code/claude-sonnet-5-5 |  |  |
| DEC-192 | tools/sabotage_ce5.py is already stale at HEAD in 5 rows CE-150 does not touch; CE-150 runs its own tools/sabotage_ce150.py | claude-code/claude-sonnet-5-5 |  |  |
| DEC-193 | Pause resume names, never re-applies, the paused session's tasks (CE-152) | agent (claude-sonnet-5-5) |  |  |
| DEC-194 | The pause resume hint lists only tasks still open and not yet named by the resuming session (CE-152) | agent (claude-sonnet-5-5) |  |  |
| DEC-195 | ask raised refuses a question id ID_RE cannot read back, before any last_asked stamp (CE-152) | agent (claude-sonnet-5-5) |  |  |
| DEC-196 | test_ci full-history check requires the integer 0: type(depth) is int and depth == 0; a string "0" or bool false in gate.yml is refused | claude-code/claude-opus-5-5 |  |  |
| DEC-197 | hk comment on a record that is not a board kind is refused as '<id> is a <kind>, not a task', via membership in [working] board, not [working] task | claude-code/claude-opus-5-5 |  |  |
| DEC-198 | CE-170 bullet 3 (test the dry branch of Engine._hk_reindex) dropped: the method was removed by CE-185 (7a19c83) | claude-code/claude-opus-5-5 |  |  |
| DEC-199 | The shallow-clone wording fix also covers Engine._stale_stub_failures and the FRAMEWORK G-W11 bullet, which carried the same stale (CI's checkout) phrase | claude-code/claude-opus-5-5 |  |  |
| DEC-200 | doc freeze writes the FROZEN line when a doc declares no liveness: by default, with no flag, since the refusal protected nothing and three adopters wrote the line by hand (CE-43, CE-11, CE-167) | claude-code/claude-opus-5-5 |  |  |
| DEC-201 | Freeze placement in a doc with no declaration: after its H1 (past the blank line that follows it), else first after its frontmatter, else line 1; never a new frontmatter key | claude-code/claude-opus-5-5 |  |  |
| DEC-202 | doc freeze re-reads its result with G-D4's reading (guards.declared) and refuses, writing nothing, unless the inserted line is now the doc's FROZEN declaration inside the window | claude-code/claude-opus-5-5 |  |  |
| DEC-205 | Write-time G-D3 twin for append-only text (CE-183): record new, ask answer/ask new --answered, record amend, confirm, retire and correct refuse, before any write, a citation lint G-D3 would fail at rest; not import; behind G-D3's [guards] off switch | claude-code/claude-opus-5-5 |  |  |
| DEC-206 | Reserved ids pass the write-time twin only when this session holds them (CE-183): another session's reserved id is refused, since this session cannot make it be written | claude-code/claude-opus-5-5 |  |  |
| DEC-207 | Backticks are the foreign-id form; no repo-qualified id notation (CE-183): rejected because backticks already exempt an id at rest and were the zanzibar workaround, and a notation would not stop a writer unaware of it | claude-code/claude-opus-5-5 |  |  |
| DEC-208 | Backticking a foreign id inside an owner's verbatim quote is markup, not a change of the owner's words (CE-183): the remedy offers it; a blockquote is the alternative | claude-code/claude-opus-5-5 |  |  |
| DEC-209 | The check runs before the write, not as lint before the milestone commit (CE-183): a refused commit would still leave a stamped red record | claude-code/claude-opus-5-5 |  |  |
| DEC-240 | CE-186 drops only sabotage_ce55's reindex row; its nine other stale rows are filed | claude-code/claude-sonnet-5-5 |  |  |
| DEC-241 | CE-170's _hk_reindex nit is settled by CE-170's own close; its body is not edited | claude-code/claude-sonnet-5-5 |  |  |
| DEC-242 | AC-181's text gains the enum-order and escaped-record-text clauses | claude-code/claude-sonnet-5-5 |  |  |
| DEC-243 | CE-186's sabotage rows go in tools/sabotage_ce185.py, not a new script | claude-code/claude-sonnet-5-5 |  |  |
| DEC-283 | coverage: section 8.0.2's operations become G-D12's fourth class: backticked noun.verb names, file names excluded, floor 30 (38 counted 2026-11-08); an entry-point class, a whole-spec scan and an hk-only regex were rejected | claude-code/claude-opus-5-5 |  |  |
| DEC-284 | coverage: an operation registered in ops.OPS is owned for G-D12 and built for coverage; only unregistered ones (hk.ratchet) need a map row or a board item | claude-code/claude-opus-5-5 |  |  |
| DEC-285 | coverage: a G-id with no lint guard reads built when the guards.py::ENFORCED table names the operation that enforces it and its tested criterion (G-W8 session_close AC-11, G-W10 hk_run AC-177); a test pins that every home resolves | claude-code/claude-opus-5-5 |  |  |
| DEC-286 | coverage: an open board item does not outrank the map's DEFERRED or PROSE-ONLY (G-T4 is only mentioned in passing by CE-34; CE-168 is where G-V2's deferral is kept); a stale row is cleared by built outranking the map, or by a new dated map | claude-code/claude-opus-5-5 |  |  |
| DEC-287 | coverage map: a new dated map supersedes the 2026-10-12 map, with G-W10 EXISTING CE-6 (built), section 6.11's home refreshed, section 6.12 DEFERRED (US-12, CE-90), and an Operations table holding hk.ratchet DEFERRED with G-V2 (CE-168) | claude-code/claude-opus-5-5 |  |  |
| DEC-292 | CE-175 banner-only commit: a banner.set commit carries HEAD's orientation note with the working banner grafted in; hand edits outside the banner stay uncommitted for their author to commit by path | claude-code/claude-opus-5-5 |  |  |
| DEC-293 | CE-175 given path goes whole: a path given to `context-engine commit` is always committed as the whole working file | claude-code/claude-opus-5-5 |  |  |
| DEC-294 | CE-175 graft scope: the graft applies only when every uncommitted op line naming the note is banner.set, HEAD has the note and the working note has a banner; otherwise the whole file, as before | claude-code/claude-opus-5-5 |  |  |
| DEC-295 | CE-175 consequence: a session's own hand edit to HANDOFF.md no longer rides its close's banner commit; the reply says so and the session commits HANDOFF.md by path | claude-code/claude-opus-5-5 |  |  |
| DEC-296 | Gate parts schema: [gate.parts.<name>] = command + required scope, run in declared order; exclusive with top-level `command` and with any scope's `readers`; part names `all` and `readers` reserved | claude-code/claude-opus-5-5 |  |  |
| DEC-297 | Part coverage: every part row records every scope's id; a scope is covered when every part's newest row on its id passed with its current command; a part is fresh when it passed on its own scope's id; check_commit checks the require scope only, never freshness (as with readers) | claude-code/claude-opus-5-5 |  |  |
| DEC-298 | gate run with parts runs every part and continues past a failure, one row per part appended as each ends; --part NAME and --stale select parts; --stale or --part without parts is refused; new status key <scope>+parts = covered and every part fresh | claude-code/claude-opus-5-5 |  |  |
| DEC-299 | CE-181 (b) is fixed by parts plus the close procedure (gate run --stale, then gate status --require <scope>+parts), not by a close receipt naming a later run (circular, unverifiable) nor by excluding HANDOFF.md automatically (fail-open) | claude-code/claude-opus-5-5 |  |  |
| DEC-300 | gate status, not orient, reports stale parts (hashing the tree at every SessionStart costs every session); FRAMEWORK §8.5 G-V1 amended to say so | claude-code/claude-opus-5-5 |  |  |
| DEC-301 | With gate parts, the scope guard keys on the running part's scope (CE_GATE_PART), not on [gate] require | claude-code/claude-opus-5-5 |  |  |
| DEC-302 | Housekeeper agent tools: only hk_run and hk_comment, model haiku; the test pins only existing hk_ ops, hk_comment among them | claude-code/claude-opus-5-5 |  |  |
| DEC-303 | hk comment --scan lists tier-1 title mentions: a Session commit whose title names an open task other than in its leading ids gets a tier 1 skip line | claude-code/claude-opus-5-5 |  |  |
| DEC-304 | A tier-1 text comment carries its sha: hk comment --text logs <short sha>: <text> unless the text already cites the hash | claude-code/claude-opus-5-5 |  |  |
| DEC-305 | Tier-1 token count: the harness's figure for the agent run, put by the session in its close summary; the session persists the agent's reply on receipt | claude-code/claude-opus-5-5 |  |  |
| DEC-306 | The housekeeper agent belongs to this repo only (.claude/agents/), not the kit's or the plugin's (DEC-97) | claude-code/claude-opus-5-5 |  |  |
| DEC-307 | P19 is a new numbered principle at the end of FRAMEWORK §1, pointed at from P7, §3.3 and §7.4, not an insert that renumbers P8..P18 nor a P7 clause (US-20, P3) | claude-code/claude-opus-5-5 |  |  |
| DEC-308 | A hand-run check is verification, not a P17 control: P19 sends it to the board as an item to automate, never to the register as a residual (US-20) | claude-code/claude-opus-5-5 |  |  |
| DEC-309 | P19 is enforced by a lint plus a write-time refusal that every manual criterion is named by an open board item, filed as CE-206; the residual half stays a design-review judgement | claude-code/claude-opus-5-5 |  |  |
| DEC-310 | No kit contract text in CE-194: P19's contract line waits for the next contract version bump (CE-207), since editing kit/contract.md now turns G-D0 red downstream | claude-code/claude-opus-5-5 |  |  |
| DEC-311 | Hazard home is a board row: an unverified hazard is a board task labelled `hazard`, not a record kind; HAZ stays reserved and FRAMEWORK P3 is unchanged | claude-code/claude-opus-5-5 |  |  |
| DEC-312 | Hazard close refusal: task close refuses a `hazard`-labelled row whose close states no resolution (--residual risk line or none, or design-review residuals), mechanical/hk closes included | claude-code/claude-opus-5-5 |  |  |
| DEC-313 | Hazard label match: case-insensitive and stripped for the refusal; task list --label stays exact-case | claude-code/claude-opus-5-5 |  |  |
| DEC-314 | Hazard route: a new 'Unverified hazards' [[routes]] entry on tasks in context.toml and kit/context.toml.template; no orient line and no task new --labels flag | claude-code/claude-opus-5-5 |  |  |
| DEC-315 | CE-29 memory split: the memory half is filed as its own task (or CE-29 kept open) so coverage does not report component 23 Memory as done | claude-code/claude-opus-5-5 |  |  |
| DEC-359 | The worker type starts every default subagent through a PreToolUse hook in the engine, not a rule (CE-261's design calls) | claude-code/claude-opus-5-5 |  |  |

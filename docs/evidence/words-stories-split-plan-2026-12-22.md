# Plan: split owner words from user stories, and migrate (CE-349)

FROZEN 2026-12-24 (session 2026-12-22d): CE-349, CE-348, ASK-76 closed; below, the plan as it stood

ACTIVE-PLAN while CE-349 is open; freeze it when CE-349 closes.

Written by an opus planner on 2026-12-22 (session 2026-12-22b) for CE-348, with a fable second opinion on its open calls.

## Rulings on this plan (coordinator, 2026-12-22): these override the text below

1. **Existing stories migrate here, all in one mechanical commit** (open call 1a). The other repos (slice 7) need the owner's word.
2. **How much of a message is recorded:** open, ASK-76. §1 below argues for passages only; the second opinion and the coordinator recommend the whole message with marked cuts.
3. **New statements go live**, with a one-page list for the owner (3a).
4. **The cutover retires and merges nothing** (4b). US-26 and US-33 migrate like the rest, each with a written statement: 37 kept, 21 T and 16 W. Retiring or merging them is asked separately afterwards.
5. **A story proves owner intent only through the words it cites** (5a), and an illustration never does.
6. **Framework 0.8, not 0.7** (6a), until a release is cut.
7. **An illustration may cite no words.** It must state its `idea:`. This replaces §2.4's and G-I5's requirement: an invented story may have no quotable source, and forcing one invites loose citations.
8. **A fable the owner writes is owner words:** it is filed as a `SAID-n`, and a story marked `illustration` may cite it.
9. **The op-line id mapping in slice 4 waits for slice 7.** No story here has an entry that needs it.
10. **A migrated record that holds several remarks keeps them together under one date,** because splitting it would break the hash proof. A new message gets its own record, so only new stories show separate dates by record.

## The plan as written


Design only; nothing built. Source: DEC-462 (answers ASK-75, option A). Written 2026-12-22, session 2026-12-22b.
`[inferred]` marks what was reasoned, not checked. Everything else was read or run on 2026-12-22.
Names marked `(new)` do not exist yet. All other `file::symbol` names were found by grep.

### 0. The recommendation

1. A new append-only, hashed kind, `words` (`SAID-n`), holds what a human typed.
2. A story becomes a short, editable statement written by an agent. It cites one or more records that hold
   owner words, in `words: [SAID-3, SAID-9, DEC-462]`. A story may be marked an illustration.
3. Owner decisions stay as they are, for good. A story may cite an owner decision directly, so nothing is copied.
4. Every existing story changes form in one scripted commit per repo. The old body moves whole into a words
   record and keeps its `body_sha`, so a script can prove nothing was lost. Only the wording of the new
   statements is improved over time.
5. The engine code lands switched off (old config behaves as before). This repo switches first, then the kit
   default changes at framework 0.8, then the other repos.

Where this differs from ASK-75 option A as worded:
- **Existing stories move too.** "New intake only" would leave two forms in every repo permanently (§4).
- **Smaller in one place:** decisions, answers and grants never move, because a citation reaches them where they are.
- **One extra rule:** an agent-written story may no longer count as owner authority by itself (§2.6).

### 1. The words kind

| Item | Choice | Why |
|---|---|---|
| Kind, OKF type | `words`, `Words` | what it holds, with several humans too |
| Prefix | `SAID` | fits P3 (2 to 5 capitals). `git grep` for `SAID-<n>`, `OW-<n>`, `WORDS-<n>`, `QUOTE-<n>` and `UTT-<n>` finds none in this repo, adhoc, audio-workspace, intervals, zanzibar or python-peass |
| Directory | `docs/words/` (new) | a bundle, a route, and excluded from the `code` gate scope like `docs/stories/**` |
| Mode | `append-only` | reuses `store.py::Store.body_problem` (G-D10), `okf.py::body_sha`, `record correct`, `record waive` |
| Required | `title`, `actor`, `date` | old stories have no session key, so `session` cannot be required |
| Optional | `session` (engine-filled on a new record), `via`, `migrated_from` | |
| Actor | `owner` or `human:<id>` only | an agent never speaks here |
| Not present | goals, status, links to stories | words never change or expire; citers are derived |

`title` is an agent's label for finding the record. The spec says so, and `site.py` prints it as a label.

**One record is one message.** It is not one remark: cutting a message into remarks is interpretation, and one
message often feeds several records. Audio-workspace S-29 is one message with about eight feature requests. A later
message is a new record, so `record amend` refuses a words record and says so (`correct` and `waive` still work).

**Body, built by the engine from separate inputs** so an agent cannot blur them:

```
> the owner's text, blockquoted, as typed          (--file)

### Pasted
> text the owner pasted from elsewhere, with its source   (--pasted-file, optional)

### Context
AGENT: what the owner was answering                 (--context-file, optional)
```

- All of it is above `## Amendments`, so all of it is hashed.
- Context matters: "Yes go for it" (US-15) and "Okay to 37d and 38a and adopt 45" (US-24) mean nothing without it.
- US-14 is the paste case: the F.A.M.E. text is the regulator's, not the owner's.
- Blockquoting also stops G-D3 reading ids of other repos inside the quote (DEC-208 states this alternative).

**This repo is public, and its records are also published as a site.** Git keeps a committed message forever, and an
append-only hashed record cannot be trimmed afterwards. So for a new record:
- record the passages that carry intent, each verbatim and in order, with `[...]` where something was left out;
- leave out secrets, personal details, other people's names and unrelated chat, and say in Context that a cut was made;
- summarise a long third-party paste by its source, quoting only the lines relied on;
- reread as a stranger would before the write. This is a runbook step; no guard can judge it.

Migration publishes nothing new: every old body is already public here. Audio-workspace is hosted on GitLab and is
private [inferred from its host]; the same rule still suits it.

### 2. What a story becomes

```yaml
type: Story
id: US-25
title: Close before push
actor: agent (claude-code/opus-5.6)     # who wrote the statement
date: 2026-11-30
story_status: live
story_form: statement                   # statement | illustration
words: [SAID-25]                        # records holding owner words
goals: [G-3, G-7]
```
The body is the statement in a few sentences, then an optional `## Notes`, then a `## Log` of revisions.

**2.1 Editable, by an agent, through one operation.** `record revise <id> --file <text> --why "<reason>"
[--words SAID-n]` `(new)` replaces the statement, adds words to the list, and appends a dated `## Log` line and an op
line. Its reply prints the cited words and lists the criteria that come from the story, for a recheck. The owner asked
for that link in US-27: "if the story changed presumably the test should too".
A hand edit stays legal (G-5). Git records it; lint does not notice it in the first version.

**2.2 Citing words.** `words:` is on the story and points to the evidence. The reverse is derived, never stored:
`why SAID-n` lists the stories, decisions and tasks that cite it, and the site page shows the same. A valid target is a
words record, or an owner's own decision (`decisions.py::owners_own`) that is not superseded. Decisions are included
because choices, and answers to questions, already hold the words there.

**2.3 Aggregated.** More than one id in `words:` means aggregated. No extra field.

**2.4 Invented.** `story_form: illustration` needs an `idea:` line in the frontmatter: the point it illustrates. Its
`words:` cite where the owner expressed that idea. The site and every engine print of a story open with one line:
"Written by an agent; the owner's words are SAID-n", or "Invented illustration of: <idea>; ...".

**2.5 Stopping drift.** Mechanical, by new guard **G-I5** `(new)`, with write-time twins:
- every id in `words:` resolves to a record that holds owner words;
- a story that is not `unconfirmed` cites at least one;
- a blockquote inside a story is found verbatim in a record it cites, so an invented quote cannot pass as the owner's
  (dialogue in an illustration uses ordinary quotation marks);
- an illustration has an `idea:`;
- a story still carrying `body_sha` in a switched repo is red, so a half-done migration cannot pass.

By rule: the words win where they disagree with the statement, and the intake digest shows the owner each new or revised
statement on one line. **Not checked:** whether the statement means what the words mean. Only a reader can tell.

**2.6 Owner authority (the least obvious consequence).** Today `working.py::Engine._owner_record` treats any story with
`story_status: live` as an owner record. An agent may cite one to accept its own call (`decision accept --covered-by`) or
to answer an owner question (`ask decide --from`). Once agents write stories, an agent could write a statement and then
cite it as the owner's authority. So:
- a words record and an owner's decision count;
- a story counts only through the words it cites, and the sentence quoted for coverage (FRAMEWORK §6.5) must come from
  those words;
- an illustration does not count. The refusal names its words records instead.

**2.7 Statuses.**

| | Today | After |
|---|---|---|
| `live` | in force | the same; cites words |
| `unspecified` | no criterion yet, a board item names it | the same |
| `unconfirmed` | an agent reconstructed the text | no owner words stand behind the statement yet |
| `record confirm` | appends the owner's words as an amendment | files them as a words record (or takes `--words SAID-n`), adds it to `words:`, sets `live`. One batched answer becomes one record cited by many stories |
| `record retire --by owner` | the words go in an amendment | the words go in a words record; the story gets the status and a Log line. Still final |
| `record retire --by agent` | only for a replacement with the same words (`working.py::_same_words`) | only for a replacement whose `words:` include all of the old story's |

Retiring a statement no longer risks losing owner words. Withdrawing intent is still only the owner's call.

**2.8 A request for work is not a story.** Intake files the words, then a task whose `source:` names the `SAID-n`.
A story is written only when the words describe lasting behaviour.

### 3. Decisions, answers, comments, grants: never move

This repo has 176 decisions with `actor: owner`; 78 decisions carry `answers:`.
- The reason for the split does not apply. A story mixes frozen words with a statement that should improve. An owner's
  decision is frozen on both counts, and the choice is the words.
- A ruling made by someone else is already kept apart (`## Ruling`, `ruled_by`, G-I3, DEC-73).
- Moving them would touch criteria sources, supersede links and G-D10's amendment checks, for no reader benefit.
- `ask answer`, `ask comment` and `ask answer --grant` keep writing where they do now.

If one message holds both a behaviour and a choice, the decision keeps its own passage and the story may cite the
decision. A `words:` link on decisions can be added later without migration. I do not propose it now.

### 4. Existing stories here

### 4.1 Approaches compared

| | All at once, per repo | Lazily, when touched | Leave as a legacy form |
|---|---|---|---|
| One-time cost | one operation, one commit, about 14 statements to write | the same operation, run up to 37 times | none |
| Forms inside one repo | one | two, until the last story is touched (perhaps never) | two, permanently |
| Lasting cost | the old form supported only until all repos switch | every guard, operation, site page and runbook branches per record | the same, permanently |
| Can loss be proved | yes, 37 hashes at once | one at a time | not applicable |
| Main risk | one large commit | partial state; readers never know which form they have | the frozen titles stay the only usable statements |

**Choose all at once for the form, lazily for the wording.**

### 4.2 How the change stays legal

`record split --all [--dry-run]` `(new)`, all or nothing. For a story with `actor: owner` or `human:<id>`:
1. Create a words record whose body is the old story's body, unchanged: everything above `## Amendments`, and the
   amendments below it. Copy `actor`, `date` and `via`, and set `migrated_from: US-n`.
2. Its `body_sha` must equal the old story's, or the operation refuses. I checked the premise in memory:
   `okf.py::typed_sha` matches the stored stamp on 37 of 37 stories, and `okf.py::body_sha` of the moved body is unchanged.
3. The story keeps its id, file name, date, goals and status. It loses `body_sha` and gains `words:` and `story_form`.
   Its `actor` becomes the agent running the split. Its body starts as the title, which an agent already wrote.
4. One op line per story records both ids and the hash. Lint keeps comparing the words record against that line.

Consequences:
- No id is reused or renumbered. Criteria, the charter's goal table and every `US-n` citation still resolve.
- No frozen text is rewritten: it moves to a different record under the same hash. The rule changes from "a story's text
  is frozen" to "the owner's words are frozen". FRAMEWORK §3.2 must say so before the cutover.
- Old agent notes (`AGENT:` lines) travel inside the moved body. Cutting them out would break the hash, so
  `migrated_from` marks such a record as mixed, and the site says so.
- Amendments move as they are. No story here has a `corrected:`, `waived:` or `owner's words (by ...)` entry (grep). Those
  entries are matched to op lines by record id (`guards.py::spoken_entries`, `::waiver_entries`, `::see_entries`), so the
  split's op line must map the new id to the old. Other repos may need this.

For a story **an agent reconstructed** (13 in audio-workspace, none here) the body is not the owner's. It stays as the
statement and loses its `body_sha`; git keeps the frozen version. The owner's confirming words under `## Amendments` move
into a words record, and identical confirmations given together share one. These have no old hash to compare, so the dry
run prints them for a reader.

### 4.3 Table

All 37 go through the split. **T**: the title already serves as the statement. **W**: write one, because the title is
incomplete, names its origin instead of the behaviour, or joins several remarks. "Remarks" counts separate owner messages
in the record, by my reading.

| Story | Treatment | Statement | Remarks | Note |
|---|---|---|---|---|
| US-1 | split | T | 1 | |
| US-2 | split | T | 1 | cited by most criteria; the id stays |
| US-3 | split | T | 1 | |
| US-4 | split | T | 1 | asked as a question |
| US-5 | split | T | 2 | its second remark is inside the hashed body; moves whole |
| US-6 | split | T | 1 | close to US-7; not worth a merge, since criteria cite both |
| US-7 | split | T | 1 | |
| US-8 | split | T | 1 | |
| US-9 | split | W | 1 | anti-goal, version policy and end goal in one message, also behind DEC-10 |
| US-10 | split | T | 1 | |
| US-11 | split | T | 2 | |
| US-12 | split | W | 2 | first note, then "it can just be a task" |
| US-13 | split | T | 1 | |
| US-14 | split | W | 2 | includes pasted third-party text |
| US-15 | split | T | 2 | second is "Yes go for it" |
| US-16 | split | T | 2 | |
| US-17 | split | W | 1 | two wants: the bootloader, and defined roles |
| US-18 | split | T | 1 | request plus a lasting rule |
| US-19 | split | T | 5 | some lines are only task requests |
| US-20 | split | W | 3 | title names a feedback item; two quotes are from audio-workspace |
| US-21 | split | W | 1 | a musing; the title offers two alternatives |
| US-22 | split, stays `unspecified` | T | 1 | CE-199 is open |
| US-23 | split | W | 2 | an experiment request; AC-200 and AC-201 are planned and CE-204 is open, so it stays |
| US-24 | split | W | 3 | three dates, two repos |
| US-25 | split | W | 5 | agent proposal between remarks |
| US-26 | split, then **retire** | none | 1 | purely "file a task ... and get fable's opinion". CE-270 carries it. AC-226 retires with it |
| US-27 | split | T | 2 | |
| US-28 | split | T | 1 | |
| US-29 | split | W | 2 | most of the first message answers other questions; gains US-33's words |
| US-30 | split | W | 1 | drop the origin from the title |
| US-31 | split | W | 2 | same |
| US-32 | split | W | 1 | same |
| US-33 | split, then **merge into US-29** | none | 1 | one line about a time limit. AC-257 moves its `from` to US-29 |
| US-34 | split | T | 1 | |
| US-35 | split | T | 1 | |
| US-36 | split | W | 2 | includes the cost-measurement condition |
| US-37 | split | T | 2 | |

**Counts:** 35 split and kept, 1 merged, 1 retired, 0 left in the old form. Of the 35: 21 T, 14 W. No existing story is
an invented illustration. The merge and the retirement are the owner's call, in the owner's words (Open call 4). If the
owner says no, both are simply kept and get a W statement.

### 5. What changes

**Engine** (`src/context_engine/`)

| Where | Change |
|---|---|
| `config.py::Kind`, `::LINT_IDS`, `::STANDARD_PREFIXES` | `[guards] words` `(new)`; `G-I5`; `SAID`. **The switch is the story kind's `mode`:** `append-only` is the old form, `replaced` the new one |
| `working.py::Engine.record_new`, `::Engine._story_checks` | accepts a story in the new form; words actor check; builds the words body |
| `working.py::Engine.retire`, `::Engine.confirm`, `::_same_words`, `::confirmation_words` | §2.7. The last two serve only the old form and are deleted at the end |
| `working.py::Engine._owner_record` | §2.6 |
| `working.py::Engine.why`, `::Engine._links_to` | also reads `words:` on stories, and `source:` on tasks |
| `working.py::Engine.amend` | refuses a words record |
| `store.py::Store.update`, `::Store.amend` | both refuse amendments on a kind that is not append-only, so retire and confirm need the Log path |
| `ops.py` | `record_revise`, `record_split` `(new)`. `record new words` reuses `ops.py::record_new` with optional context and paste inputs. MCP tools follow from `ops.py::OPS` |
| `guards.py::story_problems`, `::story_fields`, `::retire_problems`, `::confirm_problems` | G-I2 by form; `STORY_ACTOR_RE` allows an agent author in the new form |
| `guards.py::intent` | adds G-I5 |
| `guards.py::spoken_ops`, `::waiver_ops`, `::see_ops` | follow a split's id mapping |
| `site.py::Site`, `::Site.stories_page`, `::Site.record_page` | a Words listing, the authorship line, words beside the statement. `stories_page` now says "the owner's words, verbatim", which becomes false |
| `cli.py` | arguments and help text that call stories verbatim |

**Unchanged:** `guards.py::goals` (G-I1), `::specified` (G-T1), `::sources` (G-T6), and the criterion operations, which
read ids, status and goals only. G-D10 as such is unchanged. `working.py::Engine.orient` needs no new part.

**Spec** (`docs/framework/FRAMEWORK.md`): §0.1, §2 (component table), §3.2 (rewritten; "the agent never rewrites the
owner's prose" now applies to words), §3.4 (chain starts at words), §6.2, §6.5 (owner record, coverage quote), §6.10,
§6.13, §8.0.1, §8.0.2, §8.1 (G-I2, G-I5), §9.2, §9.3, §10, §11.1, §11.4. §3.3 and §5.3 need only wording. G-D12 needs the
new guard id owned by a board item.

**Runbooks,** each with its byte-equal kit copy: `procedures.md` § Intake, § Bootstrap, § Rollback and close,
§ Reconciling foreign commits; in `manual-mode/`: `record-new`, `record-retire`, `record-confirm`, `record-kinds`,
`record-correct`, `record-waive`, `record-stamp`, `lint-g-i`, `lint-g-t`, `ask-decide`, `decision-accept`, `site-build`,
`why`, plus new `record-revise` and `record-split`. By hand, a split is: copy the file, change its frontmatter, compare
hashes with `hashes.md`, rewrite the story, add the op lines. `manual-mode.md` is regenerated with
`tools/stitch_manual_mode.py`.

**Kit:** `context.toml.template` (kind, bundle, route, guard, commented gate scope), `README.md` (upgrade step),
`bootstrap.py::KEEP` (`docs/words` (new)), `contract.md` (one phrase). **Plugin:** `plugin/skills/intake/SKILL.md` description
and quoted lines (`tests/test_plugin.py` checks the quotes).

**This repo:** `context.toml`; `CLAUDE.md` (id prefixes, where things live, intake values, the never-hand-edit rule);
`docs/charter.md`, which says words are "verbatim in US-9" and needs owner sign-off; `docs/framework/contract-why.md`.

**Tests:** `test_intent`, `test_retire`, `test_confirm`, `test_accept`, `test_commit` (its `MILESTONES` list), `test_mcp`,
`test_site`, `test_runbook`, `test_okf_pin`, `test_kit`, `test_config`, `test_plugin`. New file `test_words.py` (new). New
criteria come from DEC-462.

### 6. Adopting repos (read-only counts, 2026-12-22)

| Repo | Prefix | Stories | Form | Owner decisions | Work |
|---|---|---|---|---|---|
| adhoc-microphone-array | `S` | 3 | owner, no amendments | 199 | config, split |
| audio-workspace | `S` | 29 | 16 owner; 13 agent-reconstructed, each with an amendment (12 live, S-6 retired) | 259 | config, split, a reader for the 13; S-14, S-28 and S-29 each hold many wants |
| intervals | `S` | 1 | owner | 57 | config, split. The story is mostly a work request |
| graph-reachability-zanzibar-index | `US` | 0 | none | 33 | config only |
| python-peass (not in the task's list, but on framework 0.6) | `STORY` | 0 | none | 1 | config only |

- The split must read the prefix from config and never assume `US`.
- Adhoc had uncommitted records when read, so it needs a quiet moment.
- **Not a schema break on upgrade:** an unchanged `context.toml` keeps the old behaviour. It is a break when a repo
  switches, and the older engine then refuses the config because of the unknown `[guards] words` key. Undoing a switch
  therefore means reverting its commit, not only moving the engine pin.
- **Version: 0.8.** 0.7 (CE-330) is on HOLD with a frozen plan and unanswered wording calls, and this repo should run the
  new form before others inherit it. The only 0.7 request is to phrase the hand-edit rule neutrally ("the text above
  `## Amendments` in an append-only record"), true of both forms.
- Order: adhoc, intervals, zanzibar and python-peass, then audio-workspace. Drop the old form once all have switched.

### 7. Build slices

Sizes are rough line counts [inferred], as source / tests / docs. Each slice ends on a green whole gate.

| # | Slice | Size | Sabotage: break this, see its test go red | Rollback |
|---|---|---|---|---|
| 1 | **Words kind:** config, body builder, actor check, amend refusal, site listing, words count as an owner record, runbook and kit copy | 180 / 200 / 120 | allow `actor: agent`; drop the amend refusal; drop the paste label; change a byte of a stored body | revert the code; keep the kind in config if a record exists |
| 2 | **New story form, switched off:** `record new`, G-I2 by form, G-I5, `_owner_record`, `why` | 250 / 350 / 150 | one per G-I5 clause: dead id, empty `words:`, altered blockquote, missing `idea:`, leftover `body_sha`; restore the bare `live` test in `_owner_record` and see an illustration cover a call | revert; no repo uses it |
| 3 | **`record revise`, retire and confirm in the new form** | 200 / 300 / 120 | revise without `--why`; agent retire with one words id missing; confirm that files no words record | revert; no repo uses it |
| 4 | **`record split`** with dry run and id mapping | 200 / 300 / 80 | drop the hash comparison; drop one amendment while copying; fail halfway and expect no files; drop the id mapping | revert; no repo uses it |
| 5 | **Cutover here:** config, split of 37, 14 statements, US-26 and US-33 if agreed, charter and `CLAUDE.md`. A second agent compares each statement with its words | records only | alter one moved body, lint red; restore one `body_sha`, lint red | one commit; `git revert`. Later new-form records must be handled first, so decide within a few sessions |
| 6 | **Release as 0.8:** kit default, contract phrase, plugin skill, release notes and upgrade step | 20 / 60 / 200 | kit template without the kind; skill quoting a missing line | revert before the release; after it, a patch release |
| 7 | **Other repos,** one commit each | records only | as slice 5 | revert that commit |
| 8 | **Remove the old form** | about -250 / -300 / -80 | old-form config must be refused with the upgrade step named | revert |

Slices 2 to 4 edit `working.py` and `guards.py`, so they run in sequence under one owner. The new form's spec text lands
with slice 2, marked as applying where the story kind is `replaced`. It becomes the only form in slice 8.

### 8. Risks, and the simplest useful version

| Risk | Answer |
|---|---|
| A paraphrase replaces the owner's meaning | words win; quotes checked; statement shown at intake. Meaning itself is unchecked |
| An agent writes its own authority | §2.6, in slice 2, before any agent-written story exists |
| Private text frozen in a public repo | passages, not whole messages; a reread step. Not guarded |
| Intake costs one more write per message | accepted. A pure work request becomes words plus a task, with no story and no invented criterion |
| Words recorded and then acted on by nothing | `why SAID-n` shows no citer. A lint notice can follow if it happens |
| Two forms last too long because repos upgrade slowly | the switch is per repo, never per record, and slice 8 is on the board from the start |
| Moved bodies mix words with agent notes | labelled by `migrated_from`; true of the old records already |
| `record split` on audio-workspace mislabels a reconstruction as owner words | branches on `actor`; dry run read by a second agent |

**Smallest version worth shipping:** slices 1, 2, 4 and 5 without `record revise`; statements are then edited by hand and
git is the trace. Retire and confirm would be unavailable in the new form until slice 3, so I would ship 1 to 5 together.
Slice 1 alone is safe but gives no benefit.

**Left out on purpose:** a hash on the statement, a stored owner approval of each wording, a lint notice for uncited
words, moving decisions, cutting old bodies into single remarks.

**Agent calls to record as PROVISIONAL, cheap to undo before slice 5:** the names (`words`, `SAID`, `docs/words/` (new),
`story_form`, `idea`, `G-I5`, `record revise`, `record split`), one record per message, and seeding statements from titles.

### Open calls

1. **Do existing stories migrate, or only new intake?**
   (a) All, in one commit per repo: one form per repo; costs slices 4, 5 and 7.
   (b) New intake only, as ASK-75 said: saves those slices; two forms in each repo for good.
   Recommend (a).
2. **How much of a message goes into a public repo?**
   (a) The passages that carry intent, with cuts marked: safer; the agent chooses what to cut.
   (b) The whole message: nothing is lost; personal or unrelated text is public for good.
   Recommend (a).
3. **Does the owner read the new statements before they go live?**
   (a) No: they go live, and the owner gets a one-page list of old title beside new statement.
   (b) Yes: slice 5 waits for the owner to read about 35 short statements.
   Recommend (a). It is the existing "inform and proceed" rule, and the words stay beside each statement.
4. **May US-26 be retired and US-33 merged into US-29?**
   (a) Yes: removes one pure task request and one single-line duplicate; both keep their words.
   (b) Keep both: two weak stories remain, at no other cost.
   Recommend (a). It needs the owner's own words.
5. **May an agent still use a story as proof that the owner wants something?**
   (a) Only through a sentence in the words it cites: closes the self-authorising gap; some calls will come back to the owner.
   (b) As now: fewer questions; an agent-written statement can justify an agent's decision.
   Recommend (a). It changes FRAMEWORK §6.5, which reserves such changes for the owner.
6. **Which framework version carries this?**
   (a) 0.8, after this repo has used it: other repos upgrade twice.
   (b) Fold it into 0.7: one upgrade, but 0.7 waits for slices 1 to 5.
   Recommend (a).

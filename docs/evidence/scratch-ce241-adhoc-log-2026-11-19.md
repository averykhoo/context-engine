FROZEN: copied from .scratch/ce241-adhoc/log.md on 2026-12-24, cut for a public repo.

# CE-241 rehearsal: adhoc-microphone-array 9f0e8ca (0.5) -> 5e38301 (0.6)

Agent: claude-code/claude-opus-5-5, 2026-11-19. Persisted as I go.

## Pre-reading

- Pin 9f0e8ca = 2026-10-22 10:31 +0800. `git merge-base --is-ancestor <c> 9f0e8ca` for every Steps-by-pin commit:
  a687954 in pin (rc 0); every other listed commit (cb56879 20b9c03 fa4ba48 319971a 10f8717 7a19c83 2165e3d a54e7e4
  60c0434 bd25ca2 261e538 baf3912 e9eab4b 5f38ddd a7cd350 3787b49 cb362ca cdc50a4) NOT in pin (rc 1): all apply.
- adhoc HEAD at start: 477290a "engine: session.close 2026-11-17b", tree clean.

## Steps
1. Old-engine orient (read-only, no session): other open sessions none; last close 2026-11-17b. Saved orient-pre.txt.
   - Found a live MCP server from adhoc's OLD env: `.context-engine/env/python.exe -m context_engine.mcp`,
     parent claude.exe (a bridge session [left out: session id and process ids], started 2026-11-13). Kit README § 4
     step 1 says rename "with no session or MCP server running the engine from it". Not mine to kill. The rename
     (`mv env env-9f0e8ca`) still succeeded rc 0 on Windows; that server keeps running 0.5 code from env-9f0e8ca until
     its Claude Code restarts. CHECKLIST GAP: § 4 gives no way to find/handle a server held by another conversation;
     it assumes the rename fails ("a running interpreter holds its files open") -- here it did NOT fail, so the
     stale server silently survives. Owner: restart that Claude Code conversation before using adhoc's MCP tools.
2. `conda.exe create -y -p .context-engine/env python=3.12` rc 0;
   `.context-engine/env/python.exe -m pip install "context-engine @ git+https://github.com/averykhoo/context-engine@5e38301cf30eb6032fb66291328045ca6ea108b5"`
   rc 0; context-engine-0.6.0.dev0; direct_url.json = github URL, commit_id 5e38301cf30e... (same form as intervals).
   NOTE: the old env's direct_url was `file:///C:/Users/user/PycharmProjects/context-engine` (a local clone, not GitHub),
   and adhoc CLAUDE.md's rebuild line says `pip install git+https://...@<sha>` (no `context-engine @` prefix); both work.
3. `session start --continues 2026-11-17b` -> key 2026-11-19a, rc 0. Warning: the op log signs this agent as
   `claude-code/opus-5.5`/`claude-code/opus`/`claude-code/opus-5-5`, not `claude-code/claude-opus-5-5`; kept the actor
   the caller named. New-engine orient: Contract section (2 G-D0 lines), other open sessions none, Deprecated config
   (decision_index), "MCP server not seen" (false-ish: a server IS registered, but `.context/mcp-seen` is new in this
   engine and the only running server is the old 0.5 one), and NEW "Templates still unfilled" (docs/charter.md and
   docs/criteria.md still the kit's templates; not part of the upgrade; owner's to fill).
   `hk run start`: 0 writes; one tier-1 row (b0f2b5d names AD-124 not leading) -> `hk comment AD-124 --commit b0f2b5d` rc 0.
4. Lint before any edit (new engine): 6 reds = G-W6 (2026-11-17b receipt), G-D0 x2, G-D3 x3 (DEC-17 L19, DEC-93 L16, L21).
   No ACCEPTED-enum G-D0 line yet (F40, as expected).
5. Kit replacement (script replace_kit.py): kit contract.md over docs/framework/contract.md; all 6 kit runbooks over
   docs/runbooks/ (adhoc's were byte-equal to the 9f0e8ca kit, so no local edits to merge; release.md unchanged);
   CLAUDE.md kit 0.5 block -> 0.6 block (markers included; NOT the bootloader.md's trailing `## Gate` stub).
   - TRAP: adhoc has core.autocrlf=true, working copy CRLF. Writing the block with LF left CLAUDE.md mixed; normalised
     CLAUDE.md to CRLF (git stores LF either way). context.toml is CRLF in the working tree, so string-matching edits on
     `\n` silently miss -> my first edit script asserted 0 matches. CHECKLIST GAP (minor): § 4 says nothing on EOL.
   - Heredoc trap seen first-hand: a Python edit script written through a Bash heredoc lost `\` and mangled `§`;
     rewrote it with the Write tool.
6. context.toml (script edit_toml.py): ACCEPTED after BUILT in decision enum; `[working] decision_index` line deleted;
   `gate_receipt` added (kit default + [left out: private repo config];
   tested on all 55 ledger receipts: default 47/55, new 53/55, the 2 misses state no gate result:
   [left out: private repo ledger text]); Fan-out route max_lines 90 -> 110; `Unverified hazards` route copied from template.
   Not done (optional): HOLD pri; new [working] archive, [housekeeping], [guards] paths/reader_docs/task_goals (defaults).
   `git rm docs/decisions/index.md` (nothing else in the tree names it).
   Lint after: 3 reds (G-D3 only). G-D0 and G-W6 cleared.
7. `decision accept --owners` rc 0: "accepted 27: DEC-69, DEC-74, DEC-76..78, DEC-80..82, DEC-88..89, DEC-92,
   DEC-95..96, DEC-101, DEC-103, DEC-114..115, DEC-118..122, DEC-126..128, DEC-134, DEC-136 (one `accept` op line)".
8. Waivers (`record waive <id> G-D3 "<text>" --reason "<r>"`), reason: a formula, not a story citation ([left out: private repo decision content]);
   the body above Amendments may not be edited:
   DEC-17 (formula 1) rc 0 (G-D3 left 0); DEC-93 (formula 1) rc 0 (left 1); DEC-93 (formula 2) rc 0 (left 0).
   Lint after: `lint: clean`, rc 0.
   - NOTE for CE-241: the brief said "one exact text per record", but DEC-93 needs TWO waives (two different
     formulas): 3 waives over 2 records.
9. F24: appended `worktrees/` to `.claude/.gitignore` (CRLF, as the file is). adhoc CLAUDE.md § Python environment:
   the rebuild line said "pinned commit from the first ledger entry", wrong after any upgrade; now points at the newest
   ledger entry naming an engine pin. CHECKLIST GAP: § 4 never tells a repo to fix its own CLAUDE.md copy of § 1's
   rebuild lines, which § 1 invites it to make.
10. Full gate launched in background ([left out: private repo gate script]; each rc to its own file).
11. `[gate]` ("whatever the pin" item, F21) NOT applied: for adhoc it is a design change (3-step gate, needs parts,
    an exclude needs a sabotaged scope guard, and scope_guard needs context_engine importable in the repo's test env,
    which DEC-41 forbids installing). Filed AD-125 (LATER). CHECKLIST GAP: § 4 states it as a step "whatever the pin"
    but it is not mechanical; it should say "file it if the repo's gate is not one command / tests can't import the
    engine", or name the PYTHONPATH route the template comment mentions.
12. `task comment AD-113` progress line rc 0.
13. Banner cut drafted (.scratch/ce241-adhoc/banner.md): session-framed paragraphs rewritten as standing facts; dropped
    the "Push" line (orient's Upstream carries it) and "DEC-159/160 BUILT"; "Owner calls open" kept as an owner hold
    (still in force); added an Engine pin line. Passed at the close with --banner-file --seen (2165e3d step).
14. Gate (18:38-19:03 2026-11-19, tree = HEAD 477290a + upgrade edits): every step rc 0
    ([left out: private repo test output]); lint rc 0 'lint: clean'.
15. Commits: 87a22ee (plain `git commit -o`, kit/config files no op line names; Session trailer by hand);
    06ca306 (`context-engine commit -F`, 35 paths: session.start, accept x27, waive x3, AD-125, comments);
    d1685d6 AD-112 close (--residual none); f983bbd AD-113 close (--residual none);
    4d25743 session.close 2026-11-19a + banner.set (banner cut passed, --seen sha256:b1ddd1f9a8ae9436).
    - NOTE: `context-engine commit` takes ALL this session's uncommitted op lines, so "one commit per logical step"
      is only possible for files no op line names (plain commit) vs the op-line records (one engine commit).
16. Close output: "orient cuts this banner at its cap (6000 bytes, after the must-act parts)". New orient parts
    (Continues/Last close, Templates still unfilled, MCP server not seen) eat the cap; the Last close part is cut.
    CHECKLIST GAP: § 4 / 2165e3d step says cut the banner to durable lines but not that 0.6 orient's new parts
    shrink the room left for it; adhoc needs a further trim (owner's call).
17. Final: adhoc HEAD 4d25743, tree clean, lint clean; 5 local commits + 4 earlier = unpushed (owner pushes).

## Checklist misses (kit README § 4 Steps by pin, from 9f0e8ca) -- summary
- Step 1 assumes a running engine server blocks the rename; on Windows it did NOT: the rename succeeded while a
  0.5 MCP server (another conversation) kept running from the renamed env. Needs: "find processes running the env
  (`Get-CimInstance Win32_Process` by ExecutablePath) and restart their Claude Code after the rename".
- `[gate]` "whatever the pin" is not mechanical for a multi-step gate whose tests cannot import the engine (DEC-41):
  filed AD-125 instead.
- 2165e3d banner cut: no word that 0.6 orient's added parts (Last close, Templates unfilled, MCP not seen) push a
  previously-fitting banner over orient_max_bytes.
- Step 2 calls copying every new template route required ("lint cannot tell"), while Steps by pin calls cb362ca's
  `Unverified hazards` route optional: contradictory (copied it).
- No step for a repo's own CLAUDE.md copy of § 1's rebuild line ("pinned commit from the first ledger entry"), stale
  after any upgrade (fixed in adhoc).
- No EOL note: with core.autocrlf=true the working copy is CRLF; scripted edits matching `\n` miss, and an LF block
  pasted into a CRLF CLAUDE.md leaves it mixed.
- New orient part "Templates still unfilled" (charter/criteria) surfaces only after the re-pin; not in the notes.
- `.context/mcp-seen` (baf3912): orient says "MCP server not seen: register it" although the server IS registered;
  only a tool call from the NEW engine clears it. The step says "register once per machine" (done long ago).
- The brief's "one exact text per record" for waivers: DEC-93 needed two waives (two different formulas).
- The kit README's order says ACCEPTED enum then `decision accept --owners` "once": it accepted 27, no refusal.
## Engine bugs/refusals
- None refused. Warning on `session start`: actor `claude-code/claude-opus-5-5` differs from the op log's
  `claude-code/opus-5.5` etc. (kept the caller's actor).

## Follow-up (coordinator, after verify.md item 5): adhoc session 2026-11-19b (--follows 2026-11-19a)
- Orient: no other open sessions; `hk run start` 0 writes.
- context.toml gate_receipt narrowed to [left out: private repo config]; provenance comment rewritten.
  Ledger-wide: 49/56 receipts match; the 7 misses are older closes with no gate result
  ([left out: private repo ledger text]). My earlier "53/55" claim reflected the too-broad pattern.
- Sabotage via the engine's own check (Engine._gate_receipt_problem on the loaded config):
  narrowed -> three receipts that state no gate result REJECTED ([left out: private repo ledger text]); accepted the
  2026-11-19a and 2026-11-17b receipts. HEAD's broad pattern put back -> all three probes accepted. Restored narrowed.
- lint rc 0 'lint: clean'. Code gate not run: no test/script in adhoc reads context.toml or context_engine.
- AD-113 Log comment: corrects "Gate on 87a22ee's tree" -> gated tree was 477290a + all upgrade edits.
- Commit 4c1923d "AD-113: narrow gate_receipt ..." ([left out: private repo config]) (context-engine commit, 4 paths,
  Sabotage: line in body). Close da4ebf9 (banner kept). adhoc HEAD da4ebf9, tree clean, lint clean. Not pushed.

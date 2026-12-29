"""The command line: one subcommand per operation in ``ops.OPS`` (FRAMEWORK §8.0.2, AC-18).

``context-engine [--root DIR] [--session KEY] [--actor ACTOR] [--agent LANE] <group> <op> ...``. The session key and the
actor may also come from ``CE_SESSION`` and ``CE_ACTOR``, and a subagent's lane (CE-126) from ``CE_AGENT``. A refusal prints its remedy to stderr
and exits 2; lint exits 1 when anything fails.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import ops
from .errors import Refusal


def _fields(pairs: list[str], flag: str = "--set") -> dict[str, str]:
    out = {}
    for p in pairs or []:
        if "=" not in p:
            raise Refusal(f"{flag} {p!r} has no `=`", "write it as key=value")
        k, v = p.split("=", 1)
        out[k.strip()] = v
    return out


def _read(path: Path) -> str:
    """A file argument's text: UTF-8, with any BOM dropped (PowerShell 5.1 writes one), which is
    no part of the words."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        raise Refusal(f"there is no file {path}", "check the path") from None
    except UnicodeDecodeError:
        raise Refusal(f"{path} is not UTF-8", "save it as UTF-8 (PowerShell 5.1: `Out-File -Encoding utf8` or `Set-Content -Encoding utf8`)") from None


def _ids(text: str | None) -> list[str]:
    return [x.strip() for x in (text or "").replace(",", " ").split() if x.strip()]


def _sub(subs: argparse._SubParsersAction, name: str, help: str, **kw) -> argparse.ArgumentParser:
    """A subcommand whose one line in its group's list (`help`) is also its own `--help`
    description, so `context-engine <group> <op> --help` says what the operation does (CE-72)."""
    return subs.add_parser(name, help=help, description=help, **kw)


def build() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="context-engine", description="context-engine: records and working state for agent-built repos")
    ap.add_argument("--root", default=".", help="the repo root (default: the current directory)")
    ap.add_argument("--session", default=os.environ.get("CE_SESSION"), help="the session key (or CE_SESSION)")
    ap.add_argument("--actor", default=os.environ.get("CE_ACTOR"), help="the OKF actor, e.g. claude-code/<model> (or CE_ACTOR)")
    ap.add_argument("--agent", default=os.environ.get("CE_AGENT"),
                    help="a subagent's lane: the task id it works on (or CE_AGENT); its op lines carry it and its commits take only them; unset for the coordinator")
    groups = ap.add_subparsers(dest="group", required=True)

    ini = _sub(groups, "init", "write the adoption kit's missing files into the repo (FRAMEWORK §6.9) gitignore .context-engine/ and merge the op log by union; never overwrites")
    ini.add_argument("--prefix", action="append", default=[], metavar="KIND=PREFIX", help="a kind's id prefix, 2 to 5 capitals, e.g. task=PRJ; repeat for each; a new repo needs task=")
    ini.add_argument("--dry-run", action="store_true", help="say what would be written, write nothing")
    ini.add_argument("--merge-settings", action="store_true", help="the owner said yes: add the SessionStart hook to an existing .claude/settings.local.json")
    ini.add_argument("--skip-settings", action="store_true", help="the owner said no: leave an existing .claude/settings.local.json alone; with none, write no hook (the Claude Code plugin runs orient)")
    ini.add_argument("--keep-transcripts", default="", metavar="month|year|forever", help="the owner's answer: keep Claude Code's transcripts 30, 365 or 9999 days, in the user's own ~/.claude/settings.json, for every project on this machine; never shortens")

    up = _sub(groups, "upgrade", "what moving this repo's engine pin to the running engine will ask (FRAMEWORK §8.0); run it from a clone of the new engine")
    up.add_argument("--dry-run", action="store_true", help="required: say what the upgrade asks, write nothing; the upgrade itself is by hand (kit README § 4)")
    up.add_argument("--from", dest="pin", default="", metavar="COMMIT", help="the engine commit this repo is pinned to; default: the one .context-engine/env/ was installed from")

    s = _sub(groups, "session", "open, close or pause a framework session (FRAMEWORK §6.1, §6.3, §6.4)").add_subparsers(dest="op", required=True)
    ss = _sub(s, "start", "open a session: mint its key and write the ledger stub; run it first, every session")
    link = ss.add_mutually_exclusive_group()
    link.add_argument("--continues", default="", metavar="KEY", help="the key of the closed session of this same conversation (the owner replied after its close): the ledger and orient read the two as one thread")
    link.add_argument("--follows", default="", metavar="KEY", help="the key of a closed session this one follows up (work found wanting after its close); never reopens it")
    c = _sub(s, "close", "clean close in one call: close housekeeping, this session's ledger entry over its stub, and the banner only when given; one commit")
    c.add_argument("--rows", default="", help="the items this session touched and how each ended, e.g. `CE-2 (closed); AC-10 (tested)`; default: written from this session's op lines and the tasks the owner asked for")
    c.add_argument("--summary", action="append", required=True, help="one line of the owner digest; repeat for each, 1 to 7 lines")
    c.add_argument("--guards", default="", help="receipt: left out where [gate] require is set, the engine writes the tier the run ledger bears out with the run's own result line, and refuses where that takes a judgement (a red gate, or code no run covers); given, where [gate] require is set it opens with the gate tier (`whole:`, `targeted:`, `red:`, `partial:` or `not run`), which the engine checks against the run ledger, and the engine appends the last whole-green id; then the gate and lint results, verbatim (they must match [working] gate_receipt: by default the gate's pass count, e.g. `1112 passed`, or `not run`; '' turns that off)")
    c.add_argument("--read", default="", help="ignored, and gone in a later release: the close counts the context the session started with instead")
    c.add_argument("--asked", default="", help="receipt: the owner questions raised in chat, their ids first (`ASK-5, ASK-6 raised in chat`; `none ...` names none); must name each one at NOW or NEXT (default: those `ask raised` recorded)")
    c.add_argument("--pushed", default="", help="receipt: a push orient flagged as made while no session was open, `<sha>: what was pushed, and whether the gate ran first`; clears that flag")
    c.add_argument("--ci", default="", help="receipt: the CI verdict on a pushed commit orient lists as owed, `<sha>: green|red, <run>`; clears that line (default, with [gate.ci]: the engine asks CI once, a few seconds at most, and records a green or red run)")
    c.add_argument("--owed", action="append", default=[], help="one thing still owed (an answer, a check, a push); repeat for each (default: nothing)")
    cb = c.add_mutually_exclusive_group()
    cb.add_argument("--banner", dest="banner", default="", metavar="TEXT", help="replace the banner after the entry (only when one of its durable lines changed); needs --seen")
    cb.add_argument("--banner-file", dest="banner_file", type=Path, help="as --banner, read from a file")
    c.add_argument("--seen", default="", help="with --banner: the hash `banner show` printed (`none` for the first banner)")
    c.add_argument("--no-housekeeping", dest="housekeeping", action="store_false", help="skip the close's own `hk run close`: its cap refused it and the owner has not said go on (say so in --owed)")
    c.add_argument("--settled", default="", metavar="ID,ID", help="the ids (`msg list`) of the owner's messages that hold nothing more to record; the close is refused while one since the last close is neither recorded whole nor named here")
    st = _sub(s, "tasks", "intake: name the board items the owner asked this session for; with no ids, say which are still open")
    st.add_argument("ids", nargs="*", help="the task ids, comma- or space-separated (file a task first for a request with none)")
    ab = _sub(s, "abandon", "mark another session's stale open stub abandoned, with a baton for what it left in flight (housekeeping: --stale)")
    ab.add_argument("key", nargs="?", default="", help="the stub's session key, as orient lists it")
    ab.add_argument("--stale", action="store_true", help="every other stub with 3 or more closes or pauses since its last activity")
    ab.add_argument("--force", action="store_true", help="abandon a stub short of that window, on the owner's word")
    _sub(s, "touch", "a live session that only reads says it is alive: one op line, no file, so its stub is not stale (DEC-29)")
    p = _sub(s, "pause", "pause: write a pause entry over this session's stub instead of a clean close")
    p.add_argument("--rows", required=True, help="the items this session touched")
    p.add_argument("--deferred", required=True, help="the steps skipped (the gate, the commit, ...)")

    hk = _sub(groups, "hk", "housekeeping that carries out recorded intent and forms none (FRAMEWORK §6.11); also `baton expire`").add_subparsers(dest="op", required=True)
    hc = _sub(hk, "close", "close an open item only on recorded evidence, mechanically, citing it (G-W9)")
    hc.add_argument("id", nargs="?", default="", help="the item's id (none with --scan)")
    hc.add_argument("--commit", default="", help="a commit in HEAD's history whose `Closes:` trailer names the item; git checks it")
    hc.add_argument("--ledger", default="", metavar="KEY", help="a session whose finished ledger entry's rows name the item closed")
    hc.add_argument("--scan", action="store_true", help="every open task a commit's `Closes:` trailer names; lists each it cannot close, with why")
    _sub(hk, "stamp", "stamp each open question's last_asked from the newest `asked` receipt in the ledger that opens with its id")
    hf = _sub(hk, "reconcile", "write the `kind: foreign` ledger entry for the foreign commits orient lists")
    hf.add_argument("commits", nargs="*", help="their hashes, 7 to 40 hex (default: every one owed)")
    hf.add_argument("--text", default="", help="with one commit: what it changed, in place of its subject")
    hr = _sub(hk, "run", "tier-0 housekeeping in one call: `start` after session start, `close` before session close; lists every operation")
    hr.add_argument("phase", choices=("start", "close"), help="start: stale stubs, asked stamps, commit comments; close: batons, Closes: trailers")
    hr.add_argument("--check", action="store_true", help="list the plan, one line per operation; write nothing")
    hr.add_argument("--anyway", action="store_true", help="run a plan bigger than `[housekeeping] max_writes`, on the owner's word (G-W10)")
    hm = _sub(hk, "comment", "a commit becomes a dated mechanical comment on the open task its title leads with")
    hm.add_argument("id", nargs="?", default="", help="the task's id (none with --scan)")
    hm.add_argument("--commit", default="", help="a commit in HEAD's history whose title leads with the id")
    hm.add_argument("--text", default="", help="the comment, when it is not `<short sha>: <subject>` (a judgement: tier 1); it is logged as `<short sha>: <text>` unless it already cites the hash")
    hm.add_argument("--scan", action="store_true", help="every commit with a `Session:` line in this session's range; lists what it skipped")
    hm.add_argument("--since", default="", metavar="REV", help="with --scan: read REV..HEAD instead of this session's range")

    _sub(groups, "orient", "the session-start read in one capped response: banner, batons and pauses, the board's NOW and NEXT, questions to raise, the top item")
    _sub(groups, "routes", "where each framework component lives ([[routes]] in context.toml)")
    _sub(groups, "coverage", "FRAMEWORK's components, procedures, guards and operations with their build status, generated from G-D12's spec and coverage map, the board, lint and the engine's operations")
    lint = _sub(groups, "lint", "run the guards: failures only, each with its remedy; exits 1 when any fails")
    lint.add_argument("--working", action="store_true", help="working-state guards only")
    lint.add_argument("--headroom", action="store_true", help="also print G-D1 headroom warnings (a routed doc at or over 95 percent of its line or byte cap); none while [guards] off names G-D1; a warning never fails lint")
    pl = _sub(groups, "plan", "check a planner's design before its build (FRAMEWORK §6.6, the build ladder)").add_subparsers(dest="op", required=True)
    pc = _sub(pl, "check", "every backticked repo path and file::symbol the plan cites outside fenced code exists (G-D3's resolution); exits 1 when any does not, or when it cites none")
    pc.add_argument("path", help="the plan file, from the repo root or absolute; put ` (new)` after the span of each path or file::symbol the plan creates")

    ms = _sub(groups, "msg", "the owner's messages in this session's conversation, read from Claude Code's transcript (FRAMEWORK §6.2)").add_subparsers(dest="op", required=True)
    ml = _sub(ms, "list", "the owner's messages since the last close that are not recorded or settled, with their ids, flags and tagged quotes")
    ml.add_argument("id", nargs="?", default="", help="show this one whole (or `<id>#<n>`, a quote), as a record would hold it")
    ml.add_argument("--unscreened", action="store_true", help="the messages nobody has screened, whole, as many as fit one capped reply")
    mr = _sub(ms, "screen", "say what to leave out of a message before it is recorded, and tag its quotes; with neither, that nothing in it is private")
    mr.add_argument("ids", nargs="+", help="the message's id; several only without --omit and --quote")
    mr.add_argument("--omit", action="append", default=[], metavar="LABEL: TEXT", help="a private detail, exactly as it stands there: `name: ...`, or contact, key, link, path, other; repeat for each")
    mr.add_argument("--quote", action="append", default=[], metavar="TEXT", help="a passage worth recording alone, exactly as it stands there; repeat for each")

    t = _sub(groups, "task", "the board: file, move, comment on, close and read board items (FRAMEWORK §5.2)").add_subparsers(dest="op", required=True)
    n = _sub(t, "new", "file a board item with the next free id (or --id)")
    n.add_argument("title", help="the item's title")
    n.add_argument("--kind", default="task", help="a board kind from context.toml (default: task)")
    n.add_argument("--pri", default="LATER", help="its tier, e.g. NOW, NEXT, LATER (default: LATER); NOW holds exactly one, NEXT at most five, owner questions counted apart from the rest")
    n.add_argument("--brief", default="", help="a constraint, not a summary; at most 120 characters")
    n.add_argument("--label", action="append", default=[], help="a label, one word, stored lowercase; repeat for each. `bug`: what exists does something wrong; `hazard`: a suspected danger, resolved at its close")
    n.add_argument("--deps", default="", help="the ids it depends on, comma- or space-separated")
    nb = n.add_mutually_exclusive_group()
    nb.add_argument("--body", default="", help="the item's body (default: the title, then empty ## Traps, ## Read first and ## Log)")
    nb.add_argument("--body-file", type=Path, help="read --body from a file (a long or multi-line body: a command line cannot carry one)")
    n.add_argument("--id", default="", help="an id this session reserved (`id reserve`), or keep an imported number: a never-used id of the kind's series (default: the next free one)")
    n.add_argument("--goals", default="", help="the charter goals it serves, as the charter spells them, e.g. GOAL-2,GOAL-7; required where [guards] task_goals names the kind")
    n.add_argument("--msg", default="", metavar="ID", help="copy a screened message of the owner's, by the id `msg list` gives it, or a quote of it as `<id>#<n>`, under ## Owner words")
    n.add_argument("--not-dup", default="", help="ids of near-duplicates you read and found to be other tasks, comma- or space-separated: every one the refusal names; the item's ## Log records them")
    ti = _sub(t, "import", "write a legacy board's records from a JSON Lines file, all or nothing: each id kept, and the moved/updated/closed/last_asked values kept on the import's op line (G-W7)")
    ti.add_argument("path", help='the JSON Lines file, one {"id": ..., "fields": {...}, "body": "..."} object per line')
    ti.add_argument("--kind", default="task", help="the board kind the records are (default: task)")
    st = _sub(t, "set", "set or unset frontmatter fields no operation owns (e.g. brief, labels, aliases)")
    st.add_argument("id", help="the item's id")
    st.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="a field to set; repeat for each")
    st.add_argument("--unset", action="append", default=[], metavar="KEY", help="a field to remove; repeat for each")
    st.add_argument("--mechanical", action="store_true", help="log the write as mechanical (housekeeping), not progress")
    pr = _sub(t, "promote", "move an item to another tier; NOW holds exactly one, NEXT at most five, owner questions counted apart from the rest")
    pr.add_argument("id", help="the item's id")
    pr.add_argument("pri", help="the new tier, e.g. NOW, NEXT, LATER")
    d = _sub(t, "dep", "add or remove an item's dependencies")
    d.add_argument("id", help="the item's id")
    d.add_argument("--add", default="", help="ids to depend on, comma- or space-separated")
    d.add_argument("--remove", default="", help="ids to stop depending on, comma- or space-separated")
    cm = _sub(t, "comment", "append one dated line to the item's ## Log")
    cm.add_argument("id", help="the item's id")
    cm.add_argument("text", help="the line to append")
    cm.add_argument("--mechanical", action="store_true", help="log the write as mechanical (housekeeping), not progress")
    to = _sub(t, "touch", "mark the item as moved this session, changing nothing else")
    to.add_argument("id", help="the item's id")
    to.add_argument("--mechanical", action="store_true", help="bump only `updated`, not `moved`: housekeeping is not progress")
    for name, what in (("close", "close an item; the engine commits it with `Closes: <id>`"), ("reopen", "reopen a closed item")):
        x = _sub(t, name, what)
        x.add_argument("id", help="the item's id")
        x.add_argument("-m", "--msg", default="", help="what finished it (required)" if name == "close" else "why it reopens")
        if name == "close":
            cb = x.add_mutually_exclusive_group()
            cb.add_argument("--body", default="", help="the close commit's message body: the Sabotage: and receipt lines")
            cb.add_argument("--body-file", type=Path, help="read --body from a file")
            x.add_argument("--paths", nargs="+", metavar="PATH", help="the work's files, not yet committed: one commit of them and the close, titled `<id>: <msg>`, checked before anything is written")
            x.add_argument("--residual", action="append", help="did this work leave a residual risk? `none`, or one `<risk> | rung: <rung> | why: <why> | control: <control> | affects: <who>` per risk (repeat it), each filed in the register as its next id; required on an item labelled `hazard`")
            x.add_argument("--verdict", default="", help="`KILL|PASS|VOID: <evidence>` against the item's pre-registered `## Kill bar` (written with `task section` before the run); required when it has one")
    se = _sub(t, "section", "replace one named ## section of an item's body (not ## Log: use `task comment`)")
    se.add_argument("id", help="the item's id")
    se.add_argument("name", help="the section's heading, without ##")
    se.add_argument("text", help="the section's new text")
    ls = _sub(t, "list", "the board, one line per item, by tier then id")
    ls.add_argument("--state", default="open", help="open, closed, or all")
    ls.add_argument("--pri", help="only items in this tier")
    ls.add_argument("--label", help="only items carrying this label")
    fd = _sub(t, "find", "the board items most like a text, best first, by shared wording: look before `task new`")
    fd.add_argument("text", help="the words to compare, e.g. the title you mean to file")
    fd.add_argument("--head", type=int, default=10, help="how many of the closest items to show (0: all; default: 10)")
    sh = _sub(t, "show", "one item: its head line, then its body or one section")
    sh.add_argument("id", help="the item's id, or an alias (an earlier id)")
    sh.add_argument("--section", help="show only this ## section")
    sh.add_argument("--head", type=int, default=5, help="how many of the newest ## Log entries to show (0: all; default: 5)")

    ir = _sub(groups, "id", "ids reserved before a batch of records that cite each other is written (G-D2, CE-105)").add_subparsers(dest="op", required=True)
    irr = _sub(ir, "reserve", "hold the next ids of a kind's series for this session: cite them, then write each record with --id")
    irr.add_argument("kind", help="a board or append-only kind from context.toml, e.g. task or decision")
    irr.add_argument("--count", type=int, default=1, help="how many ids, from 1 to 20 (default: 1)")

    a = _sub(groups, "ask", "owner questions, ASK-n (FRAMEWORK §5.3)").add_subparsers(dest="op", required=True)
    an = _sub(a, "new", "file an owner question; raise it in chat this session")
    an.add_argument("title", help="the question, in one line")
    an.add_argument("--pri", default="NEXT", help="its tier (default: NEXT)")
    an.add_argument("--brief", default="", help="a constraint, not a summary; at most 120 characters")
    an.add_argument("--blocks", default="", help="the ids it blocks, comma- or space-separated")
    anb = an.add_mutually_exclusive_group()
    anb.add_argument("--body", default="", help="the question's body: a Context part, two or more Options (one list item or `###` heading each, or one bold-led line each where it has neither) and a Recommendation with its why (FRAMEWORK §5.3); required unless --answered")
    anb.add_argument("--body-file", type=Path, help="read --body from a file")
    an.add_argument("--id", default="", help="an id this session reserved (`id reserve`), or keep an imported number, e.g. ASK-8 for Q8 (default: the next free one)")
    aw = an.add_mutually_exclusive_group()
    aw.add_argument("--answered", default="", help="the owner already answered it in chat (no ask record behind it): their words, verbatim; files the question closed and records the words as a decision, as `ask answer` does")
    aw.add_argument("--answered-file", type=Path, help="read --answered from a file (the owner's words keep their line breaks)")
    an.add_argument("--decision-title", default="", help="with --answered: the decision's title, as `ask answer --title`; none with --grant")
    an.add_argument("--grant", action="store_true", help="with --answered: the words were a one-off permission, recorded as `ask answer --grant` records them, minting no decision")
    an.add_argument("--ruled-by", default="", help="with --answered, when the owner delegated the ruling: who made it; needs --ruling, as `ask answer --ruled-by`")
    anr = an.add_mutually_exclusive_group()
    anr.add_argument("--ruling", default="", help="with --answered: the ruling made on the owner's delegation (needs --ruled-by), as `ask answer --ruling`")
    anr.add_argument("--ruling-file", type=Path, help="read --ruling from a file")
    ar = _sub(a, "raised", "record that these questions were raised in chat this session")
    ar.add_argument("ids", nargs="+", help="the question ids, comma- or space-separated")
    al = _sub(a, "later", "the owner deferred the question: stop it counting as overdue for now")
    al.add_argument("id", help="the question's id")
    ac = _sub(a, "comment", "the owner spoke on the question without answering it: record their words verbatim under its ## Owner words, and leave it open")
    ac.add_argument("id", help="the question's id")
    ac.add_argument("words", nargs="?", help="the owner's words, verbatim (or --file)")
    ac.add_argument("--file", type=Path, help="read the owner's words from a file (they keep their line breaks)")
    aa = _sub(a, "answer", "record the owner's answer, verbatim, as a decision titled --title (or, with --grant, as a one-off permission that mints no decision), and close the question")
    aa.add_argument("id", help="the question's id, or several with commas and no spaces: ASK-1,ASK-2")
    aa.add_argument("words", nargs="?", help="the owner's words, verbatim (or --file)")
    aa.add_argument("--file", type=Path, help="read the owner's words from a file (they keep their line breaks)")
    aa.add_argument("--msg", default="", metavar="ID", help="in place of the words: a screened message of the owner's, by the id `msg list` gives it, or a quote of it as `<id>#<n>`")
    aa.add_argument("--title", action="append", default=[], help="the decision's title; required unless --grant; one per id, in order")
    aa.add_argument("--accepts-recommendation", action="store_true", help="the owner said yes to the recommendation: copy each question's into its decision, outside the owner's words")
    aa.add_argument("--grant", action="store_true", help="the words are a one-off permission (yes to one thing, no choice to keep): no decision is minted; they go verbatim under the question's ## Grant, and the session close's summary must quote them")
    aa.add_argument("--ruled-by", default="", help="the owner delegated the ruling: who made it (an agent's actor, never owner); needs --ruling, and the words are then the owner's delegating words")
    ru = aa.add_mutually_exclusive_group()
    ru.add_argument("--ruling", default="", help="the ruling made on the owner's delegation (needs --ruled-by); recorded under ## Ruling, apart from the owner's words")
    ru.add_argument("--ruling-file", type=Path, help="read --ruling from a file")
    ad = _sub(a, "decide", "close an open owner question as a PROVISIONAL agent decision derived from owner sources, with the arbiter's opinion verbatim")
    ad.add_argument("id", help="the question's id")
    ad.add_argument("why", nargs="?", help="the reasoning: the call, the options and what it follows from (or --file)")
    ad.add_argument("--file", type=Path, help="read the reasoning from a file")
    ad.add_argument("--title", default="", help="the decision's title")
    ad.add_argument("--from", dest="sources", default="", help="the ids it is derived from, comma- or space-separated; at least one a live story, an owner decision that stands, or a charter goal")
    ao = ad.add_mutually_exclusive_group()
    ao.add_argument("--opinion", default="", help="the arbiter's second opinion, verbatim")
    ao.add_argument("--opinion-file", type=Path, help="read --opinion from a file")
    ad.add_argument("--opinion-by", default="", help="who gave the opinion: its model id")

    b = _sub(groups, "baton", "batons: skipped steps handed to the next session (FRAMEWORK §5.4)").add_subparsers(dest="op", required=True)
    ba = _sub(b, "add", "hand a skipped step to the next session")
    ba.add_argument("step", help="the step, as the next session should do it")
    ba.add_argument("--why", default="", help="why it was skipped")
    bd = _sub(b, "done", "close a baton (any session may)")
    bd.add_argument("id", help="the baton's id")
    bd.add_argument("evidence", help="how it was done")
    _sub(b, "list", "the open batons and pause records, yours first")
    _sub(b, "expire", "housekeeping: turn expired batons and pauses into tasks")

    pz = _sub(groups, "pause", "pause records: work left in flight, with its exact resume step (FRAMEWORK §5.4)").add_subparsers(dest="op", required=True)
    po = _sub(pz, "open", "write a pause record (branch and uncommitted paths from git) and commit it")
    po.add_argument("--in-flight", required=True, help="what was in flight; its first line is the record's title")
    po.add_argument("--resume", required=True, help="the exact step that picks the work back up")
    po.add_argument("--evidence", default="", help="where the evidence so far is (default: none)")
    po.add_argument("--deferred", action="append", default=[], help="one step deferred; repeat for each")
    pres = _sub(pz, "resume", "pick a pause back up and mark it done")
    pres.add_argument("id", help="the pause record's id")

    r = _sub(groups, "record", "append-only records: decisions and stories (and the owner's words, where they are kept apart)").add_subparsers(dest="op", required=True)
    rn = _sub(r, "new", "a new decision or story, stamped when it is created; owner words verbatim, with --set actor=owner")
    rn.add_argument("kind", help="an append-only kind, e.g. decision or story; where the owner's words are kept apart, their words kind, and story makes an agent's statement (unhashed)")
    rn.add_argument("title", help="the record's title")
    rn.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="a frontmatter field, e.g. actor=owner; repeat for each")
    rn.add_argument("--id", default="", help="an id this session reserved (`id reserve`), cited before the record was written (default: the next free one)")
    body = rn.add_mutually_exclusive_group(required=True)
    body.add_argument("--body", help="the record's text (owner words verbatim)")
    body.add_argument("--file", type=Path, help="read the body from a file (owner words keep their line breaks)")
    body.add_argument("--msg", default="", metavar="ID", help="a screened message of the owner's, by the id `msg list` gives it, or a quote of it as `<id>#<n>` (no quote for a words record); with --set actor=owner")
    rs = _sub(r, "stamp", "stamp body_sha on unstamped append-only records; all or nothing")
    rs.add_argument("ids", nargs="+", help="the record ids, comma- or space-separated")
    ra = _sub(r, "amend", "append a dated entry under ## Amendments: the only change an append-only body takes")
    ra.add_argument("id", help="the record's id")
    ra.add_argument("text", nargs="?", help="the amendment; owner words verbatim (or --file)")
    ra.add_argument("--file", type=Path, help="read the amendment from a file (owner words keep their line breaks)")
    ra.add_argument("--msg", default="", metavar="ID", help="in place of the text, with --speaker: a screened message of the owner's, by the id `msg list` gives it, or a quote of it as `<id>#<n>`")
    ra.add_argument("--speaker", default="", help="owner or human:<id>: the text is their words, verbatim; the entry gets the lead `owner's words (by owner): `, keeps you as its recorder, and the close digest quotes it (CE-278)")
    ra.add_argument("--see", default="", help="DEC-m: write the engine's fixed pointer entry to a decision whose refs name this one, no text; how an agent points an owner's decision at its own call (CE-286)")
    rc = _sub(r, "correct", "insert [text] after one unique anchor in a stamped record (DEC-13)")
    rc.add_argument("id", help="the record's id")
    rc.add_argument("--after", required=True, help="the words the insertion goes right after; must occur once")
    rc.add_argument("--text", required=True, help="the text to insert; it is written as [text]")
    rw = _sub(r, "waive", "sign off one exact text a guard fails in one stamped record: lint skips it there only (DEC-347)")
    rw.add_argument("id", help="the record's id")
    rw.add_argument("guard", help="the guard that fails it: G-D3")
    rw.add_argument("text", help="the exact text, one line, copied from the record (lint prints `<id> § <n>` with a space; the record may have none)")
    rw.add_argument("--reason", required=True, help="why it stands: one line, kept in the entry")
    rr = _sub(r, "retire", "retire a story: who retired it and why, recorded with it; never undone")
    rr.add_argument("id", help="the story's id")
    rr.add_argument("--by", required=True, help="owner or human:<id> (then --why holds their words verbatim), or agent (only with --superseded-by)")
    rr.add_argument("--superseded-by", default="", help="the replacement story (a new record with the same words)")
    why = rr.add_mutually_exclusive_group(required=True)
    why.add_argument("--why", help="the owner's words verbatim, or what was wrong with the story; where the owner's words are kept apart, open with the id of the record holding their words and a colon (`SAID-n: ...`; an id after the colon is not taken)")
    why.add_argument("--file", type=Path, help="read `why` from a file (owner words keep their line breaks)")
    rf = _sub(r, "confirm", "confirm a story an agent reconstructed: unconfirmed to live, with the owner's words")
    rf.add_argument("id", help="the story's id")
    rf.add_argument("words", nargs="?", help="the owner's words confirming it, verbatim (or --file)")
    rf.add_argument("--file", type=Path, help="read the words from a file (owner words keep their line breaks)")
    rf.add_argument("--by", default="owner", help="whose words: owner (the default) or human:<id>; never an agent")
    rf.add_argument("--status", default="live", help="live (the default), or unspecified while no criterion comes from the story")

    rm = _sub(r, "migrate", "rewrite a key whose OKF v0.3 shape changed (only `superseded_by`: ids to the replacement's file name); a dry run unless --apply")
    rm.add_argument("key", help="superseded_by")
    rm.add_argument("--apply", action="store_true", help="write the changes (one write, one `migrate` op line per record); without it, say what would change")

    dc = _sub(groups, "decision", 'decision records (FRAMEWORK §6.5); write a new one with "record new decision"').add_subparsers(dest="op", required=True)
    ds = _sub(dc, "supersede", "NEW replaces OLD: link them both ways and mark OLD SUPERSEDED")
    ds.add_argument("old", help="the decision being replaced, or an alias")
    ds.add_argument("new", help="the decision that replaces it, or an alias")
    dset = _sub(dc, "set", "a decision's own frontmatter: decision_status, reopen_if, tags, title, description")
    dset.add_argument("id", help="the decision's id")
    dset.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="a field to set; repeat for each")
    dset.add_argument("--unset", action="append", default=[], metavar="KEY", help="a field to remove; repeat for each")
    dac = _sub(dc, "accept", "mark PROVISIONAL decisions reviewed (ACCEPTED): ids and ranges like DEC-86..90, in one write and one op line")
    dac.add_argument("ids", nargs="*", help="the decision ids, aliases or ranges, comma- or space-separated")
    dac.add_argument("--owners", action="store_true", help="also every owner's own decision still PROVISIONAL (recorded before owner decisions were born ACCEPTED), except one with hand-written amendments, which it lists (CE-251)")
    dac.add_argument("--covered-by", default="", metavar="ID", help="the owner record the acceptance rests on: a live story, a charter goal, or an owner's decision that stands (needed, or --gap, when a caller that is not the owner accepts an agent's call)")
    dac.add_argument("--gap", action="store_true", help="no owner record covers the calls, and they are cheap to undo (FRAMEWORK §6.5)")
    dac.add_argument("--built", action="store_true", help="mark the reviewed calls BUILT instead (DEC-388): ids only, from PROVISIONAL or ACCEPTED, every task they list closed (not by housekeeping); the one path to BUILT for an agent's call")
    dun = _sub(dc, "unaccept", "take an acceptance back: ACCEPTED decisions return to PROVISIONAL and lose accepted_by and covered_by, in one write and one op line")
    dun.add_argument("ids", nargs="*", help="the decision ids, aliases or ranges, comma- or space-separated")
    dl = _sub(dc, "link", "link a decision to a task, story, criterion, decision or file::symbol")
    dl.add_argument("id", help="the decision's id")
    dl.add_argument("target", help="a task, story, criterion or decision id, or file::symbol")
    dl.add_argument("--rel", default="", help="tasks, creates, amends, retires, relaxes, code or refs")
    dul = _sub(dc, "unlink", "remove one entry from a decision's tasks, or a REJECTED decision's code: link to removed code")
    dul.add_argument("id", help="the decision's id")
    dul.add_argument("target", help="the tasks entry, or the dead code: link, to remove")
    drl = _sub(dc, "relink", "move a decision's code: link when the code moves")
    drl.add_argument("id", help="the decision's id")
    drl.add_argument("old", help="the code: link to replace")
    drl.add_argument("new", help="the file::symbol it moved to")
    df = _sub(dc, "find", "decisions matching every filter given, one line each")
    df.add_argument("query", nargs="?", default="", help="the text to search titles and bodies for, as --text")
    df.add_argument("--text", default="", help="the text to search titles and bodies for")
    df.add_argument("--tag", default="", help="only decisions with this tag")
    df.add_argument("--status", default="", help="only decisions with this decision_status, e.g. PROVISIONAL")
    df.add_argument("--links-to", default="", help="only decisions that link this id or file::symbol")
    dsh = _sub(dc, "show", "one decision: its status, links and text, or one section")
    dsh.add_argument("id", help="the decision's id, or an alias (an earlier id)")
    dsh.add_argument("--section", help="show only this section, e.g. Amendments")
    _sub(dc, "index", "every decision grouped by status then first tag, one line each; printed on demand, never stored")
    di = _sub(dc, "import", "turn a single-file log into records: each number and text kept, an id in another prefix renamed to the kind's with its old id kept in `aliases`")
    di.add_argument("path", help="the single-file log, e.g. docs/decisions.md (on a branch first)")
    di.add_argument("--dry-run", action="store_true", help="write nothing; print the summary and the id map, a doc to save as evidence before the import")

    co = _sub(groups, "commit", "commit the given paths, plus the op-log lines not yet in HEAD that name a path it carries (any session's) and the files those lines name; the session's other lines stay uncommitted, and are counted; runs no gate (run it first)")
    co.add_argument("--sweep", action="store_true", help="take every uncommitted op-log line, whoever wrote it: for a session known dead")
    co.add_argument("paths", nargs="*", help="files or directories, relative to the root; none: this session's uncommitted op-log lines and the files they name")
    msg = co.add_mutually_exclusive_group(required=True)
    msg.add_argument("-m", "--message", action="append", help="a paragraph of the message, as `git commit -m`; repeat for each")
    msg.add_argument("-F", "--message-file", type=Path, help="read the message from a file")
    who = co.add_mutually_exclusive_group()
    who.add_argument("--co-author", default="", help="the Co-Authored-By line, `Name <email>`, or `none`; default: CE_CO_AUTHOR, else the actor's model")
    who.add_argument("--model", default="", help="a Claude model id the Co-Authored-By line names (claude-opus-5-5: Claude Opus 5.5 <noreply@anthropic.com>)")

    ga = _sub(groups, "gate", "the scoped gate: run the repo's gate command and record its result per scope (FRAMEWORK §8.5 G-V1)").add_subparsers(dest="op", required=True)
    gr = _sub(ga, "run", "run [gate] `command`, or its parts, and append the result to the run ledger")
    gr.add_argument("--readers", action="store_true", help="run only the scopes' readers: the tests that read files outside a scope")
    gr.add_argument("--part", dest="parts", action="append", metavar="NAME", help="with [gate.parts]: run this part only; repeat for each")
    gr.add_argument("--stale", action="store_true", help="with [gate.parts]: run only the stale parts (not fresh on their scope, or not covering `require`)")
    gr.add_argument("--push", action="store_true", help="the whole push check: the local gate where no green run covers it, then every [gate.push.<name>] check on HEAD's commit; with [gate.ci] never the local gate (CI is the whole gate: only [gate.push] checks run)")
    gr.add_argument("--fresh", action="store_true", help="with --push: re-run the local gate and every push check even where a green run covers them")
    gr.add_argument("--tests", nargs="+", metavar="NODEID", help="run only these tests (pytest node ids or paths) and the scopes' readers, and record it for `context-engine commit`: a commit's code paths are taken on it while the code is unchanged; never the push")
    gr.add_argument("--detach", action="store_true", help="start the run as a child that outlives this command and return at once with its run id; `gate status` and `gate wait <id>` read it")
    gr.add_argument("--run-id", dest="run_id", default=None, help="internal: the run id a `--detach` parent gave this child process; never set by hand")
    gw = _sub(ga, "wait", "wait for a detached run (`gate run --detach`) to end; exit as it did, or nonzero if it was refused or abandoned")
    gw.add_argument("id", help="the run id `gate run --detach` printed")
    gw.add_argument("--timeout", type=float, default=None, metavar="SECONDS", help="give up after this long (default: wait for it)")
    gs = _sub(ga, "status", "each scope's id here and whether a green run covers it; with parts, each part fresh or stale")
    gs.add_argument("--require", default="", metavar="SCOPE", help="exit 1 unless this scope is covered; <scope>+readers: its readers too; <scope>+parts: every part fresh too; <scope>+push: the push checks passed on HEAD too (with [gate.ci]: CI's run of its workflow on the commit is green, and no local whole run is asked)")
    gs.add_argument("--rev", default="", metavar="SHA", help="with --require <scope>+push and [gate.ci]: read CI's run on this commit instead of HEAD (for the fast-forward push after HEAD moved); the working tree is then not looked at")

    cr = _sub(groups, "criterion", "criteria rows of [working] criteria, written one row at a time (FRAMEWORK §3.3, §6.2 step 3)").add_subparsers(dest="op", required=True)
    crn = _sub(cr, "new", "draft a criterion: append one row to a criteria table, every other byte of the file unchanged")
    crn.add_argument("text", help="the criterion's words, one line")
    crn.add_argument("--from", dest="source", required=True, help="the story or decision ids it comes from, e.g. `US-3` or `US-3, DEC-5`")
    crn.add_argument("--status", default="planned", help="planned (the default); tested or manual only once a test or driver claims it (G-T2)")
    crn.add_argument("--under", default="", help="the heading of the table the row goes in, its text after the #s (required when the file has several)")
    crn.add_argument("--id", default="", help="a criterion id never used; none takes the next")
    crs = _sub(cr, "set", "rewrite cells of one criterion row in place: status, text or source")
    crs.add_argument("id", help="the criterion's id, e.g. AC-12")
    crs.add_argument("--status", default="", help="planned, tested, manual, deviates or retired; tested or manual only once a test or driver claims it (G-T2)")
    crs.add_argument("--text", default="", help="the criterion's new words, one line")
    crs.add_argument("--from", dest="source", default="", help="the story or decision ids it comes from")
    crs.add_argument("--claimed-by", default="", help="the claiming file to name in the row's claimed by cell, when several claim it")

    wy = _sub(groups, "why", "the decisions that link a task, criterion or file::symbol (and, where the owner's words are kept apart, the stories and tasks that cite a words record)")
    wy.add_argument("target", help="a task, story, criterion or decision id, or file::symbol")

    dd = _sub(groups, "doc", "freeze or archive a hand-written doc (FRAMEWORK §6.7, §7.3)").add_subparsers(dest="op", required=True)
    df_ = _sub(dd, "freeze", "write a FROZEN line with the date above the doc's liveness line, or, in a doc that declares none, after its title, else first after its frontmatter, else as its first line (G-D4 then reads it as FROZEN)")
    df_.add_argument("path", help="the doc, relative to the root")
    df_.add_argument("--note", default="", help="why it is frozen (default: the board items it names closed)")
    da = _sub(dd, "archive", "move a committed doc (or other file) into an archive directory, unrepaired, ARCHIVED <date> first, with a row in that directory's redirect table; or prune some of its lines there")
    da.add_argument("path", help="the doc, or any other tracked file, relative to the root")
    da.add_argument("--to", default="", help="the archive directory (default: [working] archive)")
    da.add_argument("--why", default="", help="the redirect row's reason, e.g. `over its cap (G-D1)`")
    da.add_argument("--lines", default="", metavar="A-B", help="prune these lines of the doc into <dir>/<stem>-pruned.md instead of moving it whole")

    rg = _sub(groups, "register", "the residual-risk register (FRAMEWORK §7.4)").add_subparsers(dest="op", required=True)
    rgs = _sub(rg, "show", "the register's entries")
    rgs.add_argument("--engine", action="store_true", help="the engine's own register, shipped with the package")
    rgr = _sub(rg, "retire", "retire a register entry in place: its heading marked `(retired <session>: <why>)`, a `retired:` line added, its id never reused")
    rgr.add_argument("id", help="the entry, e.g. `INV-97`")
    rgr.add_argument("--why", default="", help="why it is no longer live, one line without brackets, e.g. `a duplicate of INV-95, DEC-162`")
    rgr.add_argument("--into", default="", help="the live entry it is merged into; it gains a `merged:` line")

    si = _sub(groups, "site", "the records as a static HTML site, built on demand and never stored (FRAMEWORK §6.5)").add_subparsers(dest="op", required=True)
    sb = _sub(si, "build", "build the site into a new or empty directory outside the repo (or git-ignored in it): decisions, stories, the board, coverage, the register")
    sb.add_argument("outdir", help="the output directory, relative to the root or absolute; CI uploads it to GitHub Pages")

    bn = _sub(groups, "banner", "the handoff banner: what is true now (FRAMEWORK §5.5)").add_subparsers(dest="op", required=True)
    _sub(bn, "show", "the banner and its hash; pass the hash to `banner set --seen`")
    bs = _sub(bn, "set", "replace the banner, unless another session changed it since you read it")
    bs.add_argument("--seen", required=True, help="the hash `banner show` printed")
    src = bs.add_mutually_exclusive_group(required=True)
    src.add_argument("--text", help="the new banner")
    src.add_argument("--file", type=Path, help="read the new banner from a file")
    return ap


# (group, verb) -> the operation in ``ops.OPS``. The CLI spells `context-engine <group> <verb>`.
CLI_OPS = {
    ("init", None): "init",
    ("upgrade", None): "upgrade",
    ("session", "start"): "session_start",
    ("session", "close"): "session_close",
    ("session", "pause"): "session_pause",
    ("session", "abandon"): "session_abandon",
    ("session", "tasks"): "session_tasks",
    ("session", "touch"): "session_touch",
    ("orient", None): "orient",
    ("routes", None): "routes",
    ("coverage", None): "coverage",
    ("lint", None): "lint",
    ("plan", "check"): "plan_check",
    ("msg", "list"): "msg_list",
    ("msg", "screen"): "msg_screen",
    **{("task", v): f"task_{v}" for v in ("new", "import", "set", "promote", "dep", "comment", "touch", "close", "reopen", "section", "list", "show", "find")},
    **{("ask", v): f"ask_{v}" for v in ("new", "raised", "later", "comment", "answer", "decide")},
    ("id", "reserve"): "id_reserve",
    ("baton", "list"): "baton_list",
    ("baton", "add"): "baton_add",
    ("baton", "done"): "baton_done",
    ("baton", "expire"): "hk_expire_batons",
    ("hk", "close"): "hk_close",
    ("hk", "stamp"): "hk_stamp_asked",
    ("hk", "comment"): "hk_comment",
    ("hk", "run"): "hk_run",
    ("hk", "reconcile"): "hk_reconcile",
    ("pause", "open"): "pause_open",
    ("pause", "resume"): "pause_resume",
    ("record", "new"): "record_new",
    ("record", "stamp"): "record_stamp",
    ("record", "amend"): "record_amend",
    ("record", "correct"): "record_correct",
    ("record", "waive"): "record_waive",
    ("record", "retire"): "record_retire",
    ("record", "confirm"): "record_confirm",
    ("record", "migrate"): "record_migrate",
    ("decision", "supersede"): "decision_supersede",
    ("decision", "set"): "decision_set",
    ("decision", "accept"): "decision_accept",
    ("decision", "unaccept"): "decision_unaccept",
    ("decision", "link"): "decision_link",
    ("decision", "unlink"): "decision_unlink",
    ("decision", "relink"): "decision_relink",
    ("decision", "find"): "decision_find",
    ("decision", "show"): "decision_show",
    ("decision", "index"): "decision_index",
    ("decision", "import"): "decision_import",
    ("commit", None): "commit",
    ("gate", "run"): "gate_run",
    ("gate", "wait"): "gate_wait",
    ("gate", "status"): "gate_status",
    ("criterion", "new"): "criterion_new",
    ("criterion", "set"): "criterion_set",
    ("why", None): "why",
    ("doc", "freeze"): "doc_freeze",
    ("doc", "archive"): "doc_archive",
    ("register", "show"): "register_show",
    ("register", "retire"): "register_retire",
    ("site", "build"): "site_build",
    ("banner", "show"): "banner_show",
    ("banner", "set"): "banner_set",
}


def _params(args: argparse.Namespace) -> dict:
    """Turn the parsed arguments into the operation's parameters (lists, dicts, file bodies)."""
    a = vars(args)
    if args.group == "ask" and a.get("op") == "answer" and len(a["title"]) < 2:  # CE-209: one title is a string
        a["title"] = a["title"][0] if a["title"] else ""
    if a.get("query"):  # `decision find <text>`: the positional is --text (CE-76)
        if a.get("text") and a["text"] != a["query"]:
            raise Refusal(f"two search texts, {a['query']!r} and --text {a['text']!r}", "give the text once, as the argument or as --text")
        a["text"] = a["query"]
    if "set" in a:
        a["fields"] = _fields(a["set"])
    if isinstance(a.get("prefix"), list):
        a["prefix"] = _fields(a["prefix"], "--prefix")
    for name in ("deps", "add", "remove", "blocks", "goals", "sources", "not_dup", "settled"):
        if isinstance(a.get(name), str):
            a[name] = _ids(a[name])
    if isinstance(a.get("ids"), list):
        a["ids"] = _ids(" ".join(a["ids"]))
    if args.group == "commit":
        a["message"] = _read(a["message_file"]) if a.get("message_file") else "\n\n".join(a["message"])
    if a.get("body_file") is not None:
        a["body"] = _read(a["body_file"])
    if a.get("banner_file") is not None:  # `session close --banner-file` (CE-195)
        a["banner"] = _read(a["banner_file"])
    if a.get("ruling_file") is not None:
        a["ruling"] = _read(a["ruling_file"])
    if a.get("opinion_file") is not None:
        a["opinion"] = _read(a["opinion_file"])
    if a.get("answered_file") is not None:
        a["answered"] = _read(a["answered_file"])
    words = WORDS.get((args.group, a.get("op")))
    ways = [how for how, on in (("as an argument", words and a[words] is not None), ("with --file", a.get("file") is not None), ("with --msg", a.get("msg"))) if on]
    if words and not a.get("see") and len(ways) != 1:  # CE-73: the words come one way, exactly
        got = "both " + " and ".join(ways) if ways else "neither as an argument nor with --file"
        by_msg = ", or by the message's id with --msg" if "msg" in a else ""
        raise Refusal(f"`{args.group} {a['op']}` got its {words} {got}", f"give the {words} one way: as the argument, or written to a file and passed with --file{by_msg}")
    if a.get("file") is not None:
        into = {("record", "retire"): "why", ("record", "new"): "body", ("ask", "answer"): "words", ("ask", "comment"): "words", ("ask", "decide"): "why", ("record", "confirm"): "words"}.get((args.group, a.get("op")), "text")
        a[into] = _read(a["file"])
    return a


# (group, verb) -> the optional positional that --file stands in for (CE-73)
WORDS = {("record", "amend"): "text", ("ask", "answer"): "words", ("ask", "comment"): "words", ("ask", "decide"): "why", ("record", "confirm"): "words"}


def _parse(argv: list[str] | None) -> argparse.Namespace:
    """``parse_args``, except that the owner's words after an option (`ask answer ASK-1 --title T
    "<words>"`) still land: argparse before 3.12.7 or so fills an optional positional too early,
    with nothing, and then calls the words unrecognized. Anything else unrecognized is the usual
    usage error."""
    ap = build()
    args, extra = ap.parse_known_args(argv)
    words = WORDS.get((args.group, getattr(args, "op", None)))
    if extra and words and getattr(args, words) is None and len(extra) == 1 and not extra[0].startswith("-"):
        setattr(args, words, extra[0])
    elif extra:
        ap.error(f"unrecognized arguments: {' '.join(extra)}")
    return args


def run(argv: list[str] | None = None) -> tuple[int, str]:
    args = _parse(argv)
    o = ops.OPS[CLI_OPS[(args.group, getattr(args, "op", None))]]
    a = _params(args)
    target = o.target(args.root)
    if o.name == "ask_answer" and a["words"] is not None and a.get("file") is None:
        target.no_ids_as_words(a["words"])
    if o.engine and args.session and o.name != "session_start":  # CE-392: so a close reads the transcripts from before a `/clear`
        target.note_claude_session(args.session)
    return o.call(target, ops.Caller(args.session, args.actor, args.agent), **{p.name: a[p.name] for p in o.params})


def main(argv: list[str] | None = None) -> int:
    try:
        code, out = run(argv)
    except Refusal as r:
        sys.stderr.reconfigure(encoding="utf-8")  # as stdout below: a remedy may say "§"
        print(str(r), file=sys.stderr)
        return 2
    # UTF-8 with LF line ends, on Windows too: a capped read (orient's `orient_max_bytes`) is
    # counted in UTF-8 bytes with LF, and a CRLF translation added a byte a line past the cap
    # (CE-75)
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    print(out)
    return code


if __name__ == "__main__":
    sys.exit(main())

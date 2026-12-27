"""``init``: write the adoption kit into a repo (FRAMEWORK §6.9, §11.4).

The kit is text in ``kit/`` beside this module, shipped as package data, so a plain
``pip install`` of the engine carries it and anyone can read it in the engine repo. ``init``
copies the files a repo is missing and creates the empty record directories. It only ever
creates: an existing file is never touched, except that ``CLAUDE.md`` gets the kit block
appended when no kit block (of any version) is in it yet, the repo's ``.gitignore`` gets the
engine env's line appended when it does not ignore that yet (DEC-41), ``.claude/.gitignore`` gets
``worktrees/`` appended when nothing ignores Claude Code's worktrees (CE-246), and the repo's
``.gitattributes`` gets the op log's ``merge=union`` line appended when it does not give the op
log that yet (CE-53). It warns, and changes nothing, where the checkout converts line endings
(``eol_warnings``). An existing ``context.toml`` is kept,
so init can be re-run after it is edited to fill in what is still missing.

The kit block (CE-38, US-17) is a few lines between the kit markers: the ``framework:`` pin and
an ``@``-import of the framework's own contract (``docs/framework/contract.md``), which an upgrade
replaces whole and lint G-D0 compares with the installed kit. The ``SessionStart`` hook that runs
``orient`` goes into ``.claude/settings.local.json``: its command names this machine's engine
interpreter and repo root, so it is machine-local, like the MCP registration. init creates that
file when absent; one that exists holds the owner's permission grants, so the hook goes into it
only with the owner's yes (``--merge-settings``, DEC-32), and nothing else in it changes.
``--skip-settings`` writes no hook at all, so a repo whose hook comes from the Claude Code plugin
(``plugin/`` in the engine repo, CE-77) gets no second one. The plugin's agent types go into
``.claude/agents/`` either way (CE-359), for a repo whose plugin is enabled but not installed.

The one file init writes outside the repo is the user's own Claude Code ``settings.json``, and only
with ``--keep-transcripts``: it sets ``cleanupPeriodDays``, never shortening it (CE-382).

Deliberately not here: installing anything (the engine runs from its own pinned environment in
``.context-engine/env/``, made before init can run, and is never installed into the target repo's
own environment), registering the MCP server (the plugin brings it, FRAMEWORK §8.0.2: the owner
installs it; ``next_steps`` names the install, DEC-155), and
committing. ``init`` needs no ``context.toml``, because it
is what writes the first one.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import sys
import tomllib
from pathlib import Path

from . import config as C
from .errors import Refusal

KIT = Path(__file__).with_name("kit")
TEMPLATE = "context.toml.template"
CONTRACT = "contract.md"  # the framework's rules; init copies it to CONTRACT_DEST and never edits it
CONTRACT_DEST = "docs/framework/contract.md"  # where kit/bootloader.md's import points
BOOTLOADER = "bootloader.md"  # what CLAUDE.md gets: the kit markers, the pin, the import
CONTRACT_TARGET = "CLAUDE.md"
GATE_PLACEHOLDER = "<this repo's own test command>"  # the bootloader's Gate stub, until the owner fills it in
SETTINGS = ".claude/settings.local.json"  # the SessionStart hook: machine-local (absolute paths)
SETTINGS_IGNORE = ".claude/.gitignore"
WORKTREES_IGNORE = "worktrees/\n"
KEEP_DAYS = {"month": 30, "year": 365, "forever": 9999}  # --keep-transcripts (CE-382)
COUNTS_NOTICE = ("session closes commit token counts and fan-out counts (never text), public where this repo is; "
                 "[working] session_stats = false turns that off")  # said unless the config has them off (CE-392)
CLEANUP = "cleanupPeriodDays"  # the user's own Claude Code setting: every project on the machine
# DEC-41: a target repo's engine runs from a pinned, non-editable install in ENGINE_ENV, inside the
# repo's folder and gitignored, never from the repo's own env (kit README § 1). init cannot create
# it (it runs from it); it makes the repo's own .gitignore ignore ENGINE_DIR, so no clone commits it.
ENGINE_DIR = ".context-engine"
ENGINE_ENV = f"{ENGINE_DIR}/env"
REPO_IGNORE = ".gitignore"
ENGINE_IGNORE = f"# context-engine: the engine's pinned env (kit README § 1)\n{ENGINE_DIR}/\n"
# CE-53: two branches that both wrote op lines merge them without a conflict only on git's union
# merge driver, so the repo's own .gitattributes gives the op log one (FRAMEWORK §5.5 rule 4)
REPO_ATTRIBUTES = ".gitattributes"
UNION_COMMENT = "# context-engine: two branches' op lines merge line by line (FRAMEWORK §5.5 rule 4)"
ATTR_SPECIAL = set(" \t\"\\*?[")  # an op log path holding one needs quoting or escaping in .gitattributes
APPENDED = (CONTRACT_TARGET, REPO_IGNORE, REPO_ATTRIBUTES, SETTINGS_IGNORE)  # files init appends to in place, never replaces
# what --skip-settings says when there is no settings file: init writes no hook (CE-77)
SKIP_ABSENT = "--skip-settings: no hook written; the Claude Code plugin's hook runs orient, or add it by hand, kit README § Hook"
IMPORT_RE = re.compile(r"^@(\S+)[ \t]*$", re.MULTILINE)  # a CLAUDE.md import: `@path` on a line of its own
# the repo's own Gate heading (CE-51): level 1 or 2, the word Gate, then nothing or `(...`, `: ...`, ` - ...`
GATE_RE = re.compile(r"^ {0,3}#{1,2}[ \t]+Gate(?:[ \t]*[(:\u2013\u2014].*|[ \t]+-.*)?[ \t]*$", re.MULTILINE | re.IGNORECASE)
NEXT_HEADING_RE = re.compile(r"^ {0,3}#{1,2}[ \t]", re.MULTILINE)
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[`~]*[ \t]*$", re.MULTILINE | re.DOTALL)  # a closed code fence
OPEN_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})", re.MULTILINE)  # left after FENCE_RE: a fence never closed
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
LINT_RE = re.compile(r"context[-_]engine\s+lint")  # a gate running lint: `context-engine lint` or `-m context_engine lint`
BEGIN, END = "<!-- context-engine kit 0.7 begin -->", "<!-- context-engine kit 0.7 end -->"
# any kit version's begin marker: an older block is the one an upgrade replaces, never a second one
ANY_BEGIN = re.compile(r"<!-- context-engine kit (\S+) begin -->")
FRAMEWORK_LINE_RE = re.compile(r"^framework:[ \t]*(\S*)", re.MULTILINE)  # the value; words after it are a comment
BETA = "-beta"  # the label of a framework version not frozen yet, in the kit's contract only (DEC-480)
# kit file -> where it goes in the repo
FILES = {
    "HANDOFF.md": "HANDOFF.md",
    "docs/charter.md": "docs/charter.md",
    "docs/criteria.md": "docs/criteria.md",
    "docs/ledger/session-log.md": "docs/ledger/session-log.md",
    # the by-hand fallback (P16): every operation, and every procedure's steps in order; the repo's own copy
    "docs/runbooks/manual-mode.md": "docs/runbooks/manual-mode.md",
    "docs/runbooks/procedures.md": "docs/runbooks/procedures.md",
    # the method runbooks (FRAMEWORK §7.5): framework-generic; the repo's values stay in its CLAUDE.md
    "docs/runbooks/gate.md": "docs/runbooks/gate.md",
    "docs/runbooks/sabotage.md": "docs/runbooks/sabotage.md",
    "docs/runbooks/fan-out.md": "docs/runbooks/fan-out.md",
    "docs/runbooks/release.md": "docs/runbooks/release.md",
}
# the by-hand fallback's one-file-per-operation source (CE-325, DEC-446): every file the kit ships in the
# directory, so a new operation file needs no edit here; `docs/runbooks/manual-mode.md` is its stitch
FILES |= {f"docs/runbooks/manual-mode/{p.name}": f"docs/runbooks/manual-mode/{p.name}" for p in sorted((KIT / "docs" / "runbooks" / "manual-mode").glob("*.md"))}
# the plugin's worker and five role types (CE-359, DEC-475): written whatever the settings flags say, because a plugin
# that is enabled may still not be installed; an existing file is kept
AGENTS_DIR = ".claude/agents"
AGENTS = {f"agents/{p.name}": f"{AGENTS_DIR}/{p.name}" for p in sorted((KIT / "agents").glob("*.md"))}
KEEP = ("docs/decisions", "docs/stories", "docs/working", "docs/evidence", "tasks")  # empty dirs get a .gitkeep
SELF_IGNORING = (".context", ".scratch")  # each holds a .gitignore of `*`
PREFIX_RE = re.compile(r"^[A-Z]{2,5}$")  # a prefix init takes: 2 to 5 capitals (FRAMEWORK P3, DEC-230)
# init refuses without a task prefix on a repo with no context.toml (DEC-229); a dry run warns instead
CENSUS_MAX_BYTES = 1 << 20  # the census skips a tracked file larger than this (a data file, not prose citing ids)
CENSUS_PROBE = 8192  # ...and one with a NUL in its first this many bytes (binary)
TASK_REMEDY = "ask the owner for 2 to 5 capitals naming this board (e.g. CE), then run init with --prefix task=<PREFIX>"
EOL_WARNING = (
    "this checkout has core.autocrlf=true, so git writes text files CRLF where the engine writes LF and the gate's "
    "content ids move with no change (a false red): run `git config core.autocrlf input` in this clone, then rewrite "
    "its files once (kit README § 2a)"
)
AUTOCRLF_TRUE = {"true", "yes", "on", "1"}  # git's true spellings; `input` and `false` convert nothing on checkout


def kit_block(text: str) -> tuple[str, str | None] | None:
    """The first kit block in ``text``, line endings normalised: (its version, the text between its
    begin and end markers, or None when no end marker follows). None when it holds no kit block."""
    norm = text.replace("\r\n", "\n")
    m = ANY_BEGIN.search(norm)
    if not m:
        return None
    j = norm.find(f"<!-- context-engine kit {m.group(1)} end -->", m.end())
    return m.group(1), (norm[m.end() : j] if j >= 0 else None)


def bootloader_body() -> str:
    """The text the kit block (`kit/bootloader.md`) holds between its markers: what G-D0 expects there."""
    block = kit_block((KIT / BOOTLOADER).read_text(encoding="utf-8"))
    assert block and block[1] is not None, "kit/bootloader.md has no complete kit block"
    return block[1]


def framework(text: str | None = None) -> str:
    """The version ``text`` (by default the kit's contract) names, its `-beta` label kept, or "".
    The kit's contract is the only place a version is labelled (DEC-480)."""
    if text is None:
        text = (KIT / CONTRACT).read_text(encoding="utf-8")
    m = FRAMEWORK_LINE_RE.search(text)
    return m.group(1) if m else ""


PLACEHOLDER_RE = re.compile(r"<[^<>!\n]+>")  # `<this repo's own test command>`; never an HTML comment


def gate_placeholders() -> list[str]:
    """The `<...>` placeholders in the bootloader's Gate stub, after its end marker (CE-71): text
    a repo must replace, so G-D0 fails a contract that still holds one."""
    text = (KIT / BOOTLOADER).read_text(encoding="utf-8").replace("\r\n", "\n")
    tail = text.split(END, 1)[1] if END in text else ""
    return list(dict.fromkeys(PLACEHOLDER_RE.findall(tail)))


def hook_settings(root: Path) -> str:
    """``.claude/settings.local.json`` holding one ``SessionStart`` hook that runs ``orient`` on
    every source (startup, resume, clear, compact), in exec form: the program in ``command`` and
    its arguments in ``args``, so no shell runs it and nothing is quoted. The interpreter is the
    one running init, which is the engine's own; both paths are absolute, so the hook needs no PATH
    entry, no environment variable. A shell-form line fails where Claude Code runs it in PowerShell
    (it does when it cannot find Git Bash, and a quoted program is a parse error there), and
    ``"shell": "bash"`` is refused then; exec form works either way
    (docs/evidence/hook-shell-windows-2026-12-10.md)."""
    hook = {
        "type": "command",
        "command": Path(sys.executable).as_posix(),
        "args": ["-m", "context_engine", "--root", Path(root).resolve().as_posix(), "orient"],
    }
    return json.dumps({"hooks": {"SessionStart": [{"hooks": [hook]}]}}, indent=2) + "\n"


def hook_line(hook: dict) -> str:
    """One display line for a hook: an exec-form hook as its program and arguments (each quoted
    when it holds a space), a shell-form hook as its ``command``."""
    args = hook.get("args")
    if not isinstance(args, list):
        return str(hook.get("command", ""))
    q = lambda w: f'"{w}"' if " " in str(w) else str(w)  # noqa: E731
    return " ".join(q(w) for w in [hook.get("command", ""), *args])


def hook_exec_form(hook: dict) -> str:
    """The hook as the one-line JSON object an owner puts in ``SessionStart``'s ``hooks`` (exec
    form: ``command`` plus ``args``, which no shell parses), for a refusal's remedy: a one-line
    command rendering would be shell form, which init judges stale again."""
    return json.dumps({k: hook[k] for k in ("type", "command", "args") if k in hook})


def _runs_orient(hook: dict) -> bool:
    """Whether a hook runs the engine's orient, in either spelling: ``context_engine`` then
    ``orient`` in a shell-form ``command``, or in an exec-form ``args``."""
    c, args = hook.get("command", ""), hook.get("args")
    text = " ".join(str(a) for a in args) if isinstance(args, list) else c
    return isinstance(text, str) and "context_engine" in text and "orient" in text


def _hook_state(doc: object, want: dict) -> tuple[str, str]:
    """``("ours", "")`` when the settings hold this repo's orient hook exactly: an entry with no
    matcher whose hook is in exec form with the very ``command`` and ``args`` init writes for this
    machine and root; ``("stale", <line>)`` when they hold another hook running the engine's orient
    (a moved repo, a rebuilt interpreter, an earlier init's shell-form line), which init must not
    take for the hook; else ``("none", "")``."""
    stale = ""
    try:
        for entry in doc["hooks"]["SessionStart"]:  # type: ignore[index]
            for h in entry.get("hooks", []):
                if not isinstance(h, dict) or not isinstance(h.get("command", ""), str):
                    continue
                if h.get("command") == want["command"] and h.get("args") == want["args"] and not h.get("shell") and entry.get("matcher", "") in ("", "*"):
                    return "ours", ""
                if _runs_orient(h):
                    line = hook_line(h)
                    if "args" not in h and "shell" not in h and line.startswith('"'):
                        line += " (a shell-form line, which Claude Code runs in PowerShell when it cannot find Git Bash, where it fails)"
                    stale = stale or line
    except (KeyError, TypeError, AttributeError):
        pass
    return ("stale", stale) if stale else ("none", "")


def _not_json(name: str) -> object:
    raise ValueError(f"{name} is not JSON")


def _finite(token: str) -> float:
    value = float(token)
    if math.isinf(value):
        raise ValueError(f"{token} overflows a float, so it could not be written back as JSON")
    return value


def _strict_json(text: str) -> object:
    """``json.loads``, refusing what a rewrite would change or lose: a key that appears twice (plain
    ``loads`` keeps the last one and the rewrite drops the other; the owner's grants live in this
    file), ``NaN`` and ``Infinity`` (not JSON), and a number that overflows a float."""

    def pairs(items: list[tuple[str, object]]) -> dict:
        keys = [k for k, _ in items]
        dup = sorted({k for k in keys if keys.count(k) > 1})
        if dup:
            raise ValueError(f"the key {dup[0]!r} appears twice")
        return dict(items)

    return json.loads(text, object_pairs_hook=pairs, parse_constant=_not_json, parse_float=_finite)


def merged_settings(root: Path, old: str) -> str | None:
    """``old`` (the settings file's text) with the orient hook appended to ``hooks.SessionStart``,
    every other key and its order kept, the line endings and any BOM kept; None when it already
    holds the hook. Refuses text it cannot merge into without guessing: not strict JSON, or a
    ``hooks`` that is not an object or a ``SessionStart`` that is not a list (DEC-32), or nesting
    deeper than Python reads or writes (CE-388)."""
    remedy = f"fix {SETTINGS} and run init again, or run it with --skip-settings and add the hook by hand (kit README § Hook)"
    try:
        return _merge_hook(root, old, remedy)
    except RecursionError:
        raise Refusal(f"{SETTINGS} is nested too deeply to merge into, so it was left untouched", remedy) from None


def _merge_hook(root: Path, old: str, remedy: str) -> str | None:
    """``merged_settings``'s merge; a RecursionError from any step of it is the caller's to refuse."""
    try:
        doc = _strict_json(old.removeprefix("\ufeff"))
    except ValueError as e:
        raise Refusal(f"{SETTINGS} is not JSON init can merge into ({e}), so it was left untouched", remedy) from None
    if isinstance(doc, dict) and doc.get("disableAllHooks") is True:
        raise Refusal(f"{SETTINGS} sets disableAllHooks, so no hook would run, and it was left untouched", "the owner turned hooks off: run init with --skip-settings, and run orient by hand at session start")
    want = hook_entry(root)["hooks"][0]
    state, other = _hook_state(doc, want)
    if state == "ours":
        return None
    if state == "stale":
        raise Refusal(f"{SETTINGS} holds a SessionStart hook running the engine's orient with another command ({other}), so it was left untouched", f"have the owner replace that hook with the exec-form one for this machine and this repo (kit README § Hook): {hook_exec_form(want)}; or run init with --skip-settings")
    hooks = doc.get("hooks", {}) if isinstance(doc, dict) else None
    starts = hooks.get("SessionStart", []) if isinstance(hooks, dict) else None
    if not isinstance(starts, list):
        raise Refusal(f"{SETTINGS} is not shaped as init expects (an object at the top level, an object at `hooks`, a list at `hooks.SessionStart`), so it was left untouched", remedy)
    doc.setdefault("hooks", hooks)
    hooks["SessionStart"] = starts + [hook_entry(root)]
    text = json.dumps(doc, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    try:
        text.encode("utf-8")
    except UnicodeEncodeError as e:  # a lone surrogate escape parses, but has no UTF-8 form
        raise Refusal(f"{SETTINGS} holds a string with a lone surrogate escape ({e.reason}), which cannot be written back as UTF-8, so it was left untouched", remedy) from None
    return ("\ufeff" if old.startswith("\ufeff") else "") + (text.replace("\n", "\r\n") if "\r\n" in old else text)


def hook_entry(root: Path) -> dict:
    """The one ``SessionStart`` entry init adds: no matcher, one command hook running orient."""
    return json.loads(hook_settings(root))["hooks"]["SessionStart"][0]


def config_text(prefixes: dict[str, str] | None = None) -> str:
    """The kit's ``context.toml`` with each ``kind=PREFIX`` override applied; refuses one that
    names no kind, is not 2 to 5 capitals, is reserved for a kind not built yet, is the standard
    prefix of another role (FRAMEWORK P3, DEC-38), or collides with another kind's."""
    text = (KIT / TEMPLATE).read_text(encoding="utf-8")
    kinds = tomllib.loads(text)["kinds"]
    for kind, prefix in (prefixes or {}).items():
        if kind not in kinds:
            raise Refusal(f"--prefix names kind {kind!r}, which the kit does not declare", f"use one of {', '.join(kinds)}")
        if not PREFIX_RE.match(prefix):
            raise Refusal(f"prefix {prefix!r} for {kind} is not 2 to 5 capital letters", "write it like DEC or CE (FRAMEWORK P3)")
        if prefix in C.RESERVED_PREFIXES:
            raise Refusal(f"prefix {prefix} is reserved for {C.RESERVED_PREFIXES[prefix]}, a kind not built yet", "pick another (FRAMEWORK P3)")
        role = next((r for r, p in C.STANDARD_PREFIXES.items() if p == prefix), None)
        if role is not None and role != kind:
            raise Refusal(
                f"prefix {prefix} is the standard prefix of {role} ids, not of {kind} ids",
                f"pick another (FRAMEWORK P3){': a task prefix is 2 to 5 capitals naming the board' if kind == 'task' else ''}",
            )
        section = re.compile(rf"(^\[kinds\.{re.escape(kind)}\]\n(?:(?!\[).*\n)*?prefix = )\"[^\"]*\"", re.MULTILINE)
        text, n = section.subn(lambda m: f'{m.group(1)}"{prefix}"', text, count=1)
        assert n == 1, kind
    C.from_dict(tomllib.loads(text))  # refuses two kinds sharing a prefix
    return text


def _existing_config(root: Path, prefixes: dict[str, str] | None) -> C.Config:
    """The repo's own ``context.toml``, which init keeps: it must load, and agree with any
    ``--prefix`` given (init never edits a config, so a different prefix is edited by hand)."""
    try:
        cfg = C.load(root)
    except Refusal as e:
        raise Refusal(f"{C.CONFIG_NAME} exists and does not load: {e.message}", e.remedy + "; then run init again") from None
    except ValueError as e:  # tomllib.TOMLDecodeError
        raise Refusal(f"{C.CONFIG_NAME} exists and is not TOML: {e}", "fix it, then run init again") from None
    for kind, prefix in (prefixes or {}).items():
        have = cfg.kinds[kind].prefix if kind in cfg.kinds else None
        if have != prefix:
            raise Refusal(
                f"{C.CONFIG_NAME} exists and gives {kind} the prefix {have!r}, not {prefix!r}",
                f"init never edits a config: change `prefix` in [kinds.{kind}] by hand, or run init without --prefix",
            )
    return cfg


def _uses(cfg: C.Config) -> set[str]:
    """Every repo path the config points at: kind dirs, working files, routes, the lock and op log."""
    w = cfg.working
    paths = [k.dir for k in cfg.kinds.values()] + [r.path for r in cfg.routes] + [cfg.lockfile, cfg.oplog, w.ledger, w.handoff, w.register]
    return {p.strip("/") for p in paths if p}


def _used(rel: str, uses: set[str]) -> bool:
    return any(u == rel or u.startswith(rel + "/") or rel.startswith(u + "/") for u in uses)


def plan(root: Path, prefixes: dict[str, str] | None = None, settings: str = "") -> tuple[dict[str, str], list[str], list[str], dict[str, str], list[str]]:
    """(path -> text to write, created, skipped, seen, warnings). ``CLAUDE.md``'s text, and a
    settings file's the hook is merged into, are the whole new file, and ``seen`` holds the text
    each was planned from; every other write is a new file. ``settings`` is ``merge`` or ``skip``
    for a settings file that exists without the hook; with neither, that refuses, showing the
    change (DEC-32); ``preview`` (a dry run) names that question as a warning instead, so the
    owner sees the whole plan before answering it. ``warnings`` are what the owner must act on.

    A ``context.toml`` already present is kept, once it loads, and a skeleton or directory is then
    written only where that config points: a repo that mapped a component elsewhere (§11.4) does
    not get the kit's default file back on a re-run."""
    root = Path(root)
    writes: dict[str, str] = {}
    skipped: list[str] = []
    seen: dict[str, str] = {}
    warnings: list[str] = []
    text = config_text(prefixes)
    if (root / C.CONFIG_NAME).exists():
        cfg = _existing_config(root, prefixes)
        skipped.append(C.CONFIG_NAME)
    else:
        cfg = C.from_dict(tomllib.loads(text))
        writes[C.CONFIG_NAME] = text
        warnings += census(root, {k.name: k.prefix for k in cfg.kinds.values()})
    uses = _uses(cfg)
    for src, dst in FILES.items():
        if not _used(dst, uses):
            skipped.append(f"{dst} (not in {C.CONFIG_NAME})")
        elif (root / dst).exists():
            skipped.append(dst)
        else:
            writes[dst] = (KIT / src).read_text(encoding="utf-8")
    labels: dict[str, str] = {}
    block = (KIT / BOOTLOADER).read_text(encoding="utf-8")
    claude = root / CONTRACT_TARGET
    if not claude.exists():
        writes[CONTRACT_TARGET] = f"# {root.resolve().name}: contract\n\n" + block
    else:
        old = claude.read_bytes().decode("utf-8")
        have = ANY_BEGIN.search(old)
        if have and have.group(0) == BEGIN:
            found = kit_block(old)
            if found and found[1] is not None and IMPORT_RE.search(found[1]):
                skipped.append(CONTRACT_TARGET)
            else:  # a block from before `kit/bootloader.md` that inlines the rules: its gate line may be filled in, so never by init
                skipped.append(f"{CONTRACT_TARGET} (holds a kit {have.group(1)} block that inlines the rules: replace it with kit/{BOOTLOADER} by hand, kit README § Upgrade)")
        elif have:  # never a second block beside an older one: the upgrade replaces it (kit README § Upgrade)
            skipped.append(f"{CONTRACT_TARGET} (holds the kit {have.group(1)} block: replace it with kit/{BOOTLOADER} by hand, kit README § Upgrade)")
        else:
            norm = old.replace("\r\n", "\n")
            sep = "" if not norm or norm.endswith("\n\n") else ("\n" if norm.endswith("\n") else "\n\n")
            gate = gate_section(norm)
            if gate:  # the repo's own gate stays the one gate: the kit block goes in without the stub (CE-51)
                block = block[: block.index(END) + len(END)] + "\n"
                lint = "" if LINT_RE.search(gate[1]) else ": make it end with `&& context-engine lint`"
                labels[CONTRACT_TARGET] = f'{CONTRACT_TARGET} (kit block appended without the Gate stub: it has its own "{gate[0]}"{lint})'
            add = sep + block
            writes[CONTRACT_TARGET] = old + (add.replace("\n", "\r\n") if "\r\n" in old else add)
            seen[CONTRACT_TARGET] = old
    # the framework's own files, wherever the config maps the rest: the kit block imports the
    # contract by this path, and the hook is what runs orient
    if (root / CONTRACT_DEST).exists():
        skipped.append(CONTRACT_DEST)
    else:
        writes[CONTRACT_DEST] = (KIT / CONTRACT).read_text(encoding="utf-8")
    a_file = any(p.exists() and not p.is_dir() for p in (root / AGENTS_DIR, (root / AGENTS_DIR).parent))
    agents = {} if a_file else AGENTS  # a file there or at `.claude`: skip, name it
    if not agents:
        skipped.append(f"{AGENTS_DIR} (not a directory: no agent file written)")
    for src, dst in agents.items():  # not in FILES: no config path covers them, and `_used` would drop them
        cur, want = root / dst, (KIT / src).read_text(encoding="utf-8")
        if not cur.exists():
            writes[dst] = want
        elif cur.is_file() and cur.read_bytes().decode("utf-8", "replace").replace("\r\n", "\n") != want:
            skipped.append(f"{dst} (not this engine's copy: left as it is, kit README § 4)")
        else:
            skipped.append(dst)
    if (root / SETTINGS).exists():  # it holds the owner's permission grants: changed only with their yes (DEC-32)
        if settings == "skip":
            label, ours = _skip_label(root)
            skipped.append(f"{SETTINGS} ({label})")
            if ours:
                _ensure_ignore(root, writes, skipped, warnings, write=False)
        else:
            old = _read_text(root / SETTINGS)
            new = merged_settings(root, old)
            if new is None:
                skipped.append(f"{SETTINGS} (holds the orient hook)")
                _ensure_ignore(root, writes, skipped, warnings, write=False)  # every run, not only the merging one (CE-70)
            elif settings == "preview":  # a dry run shows the question with the plan, never refuses on it
                skipped.append(f"{SETTINGS} (exists without the orient hook)")
                warnings.append(f"{SETTINGS} is the owner's call: init would append {json.dumps(hook_entry(root))} to hooks.SessionStart and change nothing else{_ignore_too(root)}; with a yes, run init with --merge-settings, with a no, with --skip-settings")
            elif settings != "merge":
                raise Refusal(
                    f"{SETTINGS} exists, so the hook goes into it: init would append {json.dumps(hook_entry(root))} to hooks.SessionStart and change nothing else{_ignore_too(root)}",
                    "show the owner that change and ask: with a yes, run init again with --merge-settings; with a no, with --skip-settings (the hook can be added by hand later, kit README § Hook)",
                )
            else:
                _replaceable(root / SETTINGS)
                writes[SETTINGS] = new
                seen[SETTINGS] = old
                labels[SETTINGS] = f"{SETTINGS} (the orient hook merged in)"
                _ensure_ignore(root, writes, skipped, warnings, write=True)
    elif settings == "skip":  # no hook from init: the plugin's runs orient, or the owner adds one by hand (CE-77)
        skipped.append(f"{SETTINGS} ({SKIP_ABSENT})")
    else:
        writes[SETTINGS] = hook_settings(root)
        _ensure_ignore(root, writes, skipped, warnings, write=True)
    for d in KEEP:
        if not _used(d, uses):
            skipped.append(f"{d}/ (not in {C.CONFIG_NAME})")
        elif (root / d).exists():
            skipped.append(d + "/")
        else:
            writes[f"{d}/.gitkeep"] = ""
    for d in SELF_IGNORING:
        if not _used(d, uses):
            skipped.append(f"{d}/ (not in {C.CONFIG_NAME})")
        elif (root / d / ".gitignore").exists():
            skipped.append(f"{d}/.gitignore")
        else:
            writes[f"{d}/.gitignore"] = "*\n"
    _plan_engine_ignore(root, writes, skipped, seen, labels, warnings)
    _plan_worktrees_ignore(root, writes, skipped, seen, labels, warnings)
    _plan_union(root, cfg.oplog, writes, skipped, seen, labels, warnings)
    warnings += eol_warnings(root)  # every run, a re-run included: that is how an adopted repo sees it
    return writes, [labels.get(k, k) for k in writes], skipped, seen, warnings


def census(root: Path, kinds: dict[str, str]) -> list[str]:
    """One warning per kind whose prefix already appears as an id (`<PREFIX>-n` or `<PREFIX>n`, as
    a word of its own: not `G-TK12`, not `TK12x`) in the files git tracks under ``root``, naming
    the count and the first hit (DEC-234, CE-167). It never refuses: a hit may be this kind's own ids from before.

    Not checked: untracked files, files over CENSUS_MAX_BYTES, binary ones (a NUL in the first
    CENSUS_PROBE bytes), and a repo git cannot list (not a repo, no git): no census, no warning."""
    try:
        r = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return []
    if r.returncode != 0:
        return []
    pats = {kind: re.compile(rf"(?<![A-Za-z0-9_-]){re.escape(p)}-?[0-9]+(?![A-Za-z0-9_])") for kind, p in kinds.items()}
    count = dict.fromkeys(kinds, 0)
    first: dict[str, str] = {}
    for rel in sorted(f for f in r.stdout.decode("utf-8", "replace").split("\0") if f):
        path = Path(root) / rel
        try:
            if not path.is_file() or path.stat().st_size > CENSUS_MAX_BYTES:
                continue
            data = path.read_bytes()
        except OSError:
            continue
        if b"\0" in data[:CENSUS_PROBE]:
            continue
        text = data.decode("utf-8", "replace")
        for kind, pat in pats.items():
            hits = [m.group(0) for m in pat.finditer(text)]
            if hits:
                count[kind] += len(hits)
                first.setdefault(kind, f"{rel}: {hits[0]}")
    return [
        f"the {kind} prefix {kinds[kind]} already appears {n} time{'s' if n != 1 else ''} in tracked files (first: {first[kind]}): "
        f"pick one those ids do not use (`--prefix {kind}=<PREFIX>`), or keep it if they are this kind's ids"
        for kind, n in count.items() if n
    ]


def eol_warnings(root: Path) -> list[str]:
    """``[EOL_WARNING]`` where git checks this repo's text files out CRLF: its config has
    ``core.autocrlf`` true and ``.gitattributes`` pins ``context.toml`` neither ``eol=lf`` nor
    ``-text`` (CE-184). The gate's content ids hash bytes (gate.py), so such a checkout stales a
    green run with no change. init writes no git config and no eol attribute (DEC-94, DEC-270):
    the per-clone fix is the owner's, kit README § 2a. It never refuses.

    Not checked (DEC-272): ``core.eol=crlf`` with a ``text`` attribute, and other files than
    ``context.toml``. No warning where ``root`` holds no ``.git`` (so a plain directory never
    reads the global config) or git fails or is missing."""
    root = Path(root)
    if not (root / ".git").exists():
        return []
    try:
        r = subprocess.run(["git", "-C", str(root), "config", "--get", "core.autocrlf"], capture_output=True, timeout=30)
        # not --type=bool: it errors on `input`
        if r.returncode != 0 or r.stdout.decode("utf-8", "replace").strip().lower() not in AUTOCRLF_TRUE:
            return []
        r = subprocess.run(["git", "-C", str(root), "check-attr", "text", "eol", "--", C.CONFIG_NAME], capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return []
    if r.returncode != 0:
        return []
    attrs = {}
    for line in r.stdout.decode("utf-8", "replace").splitlines():
        parts = line.rsplit(": ", 2)
        if len(parts) == 3:
            attrs[parts[1]] = parts[2].strip()
    if attrs.get("eol") == "lf" or attrs.get("text") == "unset":
        return []
    return [EOL_WARNING]


def _plan_engine_ignore(root: Path, writes: dict[str, str], skipped: list[str], seen: dict[str, str], labels: dict[str, str], warnings: list[str]) -> None:
    """The repo's own ``.gitignore`` ignores ``ENGINE_DIR`` (DEC-41): created holding the line when
    absent, the line appended (in the file's line endings) when it does not ignore it yet, and left
    alone when it does. A tracked root line, not a self-ignoring ``.gitignore`` in the directory,
    because every clone rebuilds the env there and must not see it as untracked."""
    path = root / REPO_IGNORE
    if not path.exists():
        writes[REPO_IGNORE] = ENGINE_IGNORE
        return
    try:
        old = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        skipped.append(REPO_IGNORE)
        warnings.append(f"{REPO_IGNORE} is not UTF-8, so init left it alone: add the line {ENGINE_DIR}/ to it, which the engine's env needs (kit README § 1)")
        return
    if _engine_ignored(old):
        skipped.append(f"{REPO_IGNORE} (ignores {ENGINE_DIR}/)")
        return
    norm = old.replace("\r\n", "\n")
    sep = "" if not norm or norm.endswith("\n\n") else ("\n" if norm.endswith("\n") else "\n\n")
    add = sep + ENGINE_IGNORE
    writes[REPO_IGNORE] = old + (add.replace("\n", "\r\n") if "\r\n" in old else add)
    seen[REPO_IGNORE] = old
    labels[REPO_IGNORE] = f"{REPO_IGNORE} ({ENGINE_DIR}/ appended)"


def _plan_worktrees_ignore(root: Path, writes: dict[str, str], skipped: list[str], seen: dict[str, str], labels: dict[str, str], warnings: list[str]) -> None:
    """Claude Code keeps its worktrees in ``.claude/worktrees/``, whole checkouts git would list as untracked:
    ``.claude/.gitignore`` ignores them, created or appended to on any run, the hook written or not (CE-246)."""
    if _ignored(root, "worktrees", directory=True):
        return
    if SETTINGS_IGNORE in writes:
        writes[SETTINGS_IGNORE] += WORKTREES_IGNORE
        return
    path = root / SETTINGS_IGNORE
    if any(p.exists() and not ok for p, ok in ((path.parent, path.parent.is_dir()), (path, path.is_file()))):
        return  # a file at `.claude`, or a directory at the ignore file's path: nothing init can write
    if not path.exists():
        if not any(w.startswith(f"{SETTINGS_IGNORE} is absent") for w in warnings):  # that warning asks for the file
            writes[SETTINGS_IGNORE] = WORKTREES_IGNORE
        return
    try:
        old = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return
    nl = "\r\n" if "\r\n" in old else "\n"
    writes[SETTINGS_IGNORE] = old + ("" if not old or old.endswith("\n") else nl) + WORKTREES_IGNORE.replace("\n", nl)
    seen[SETTINGS_IGNORE] = old
    labels[SETTINGS_IGNORE] = f"{SETTINGS_IGNORE} (worktrees/ appended)"
    if SETTINGS_IGNORE in skipped:
        skipped.remove(SETTINGS_IGNORE)


def union_line(oplog: str) -> str:
    """What init puts in the repo's ``.gitattributes`` for the op log: a comment and the line."""
    return f"{UNION_COMMENT}\n{oplog} merge=union\n"


def _plan_union(root: Path, oplog: str, writes: dict[str, str], skipped: list[str], seen: dict[str, str], labels: dict[str, str], warnings: list[str]) -> None:
    """The repo's own ``.gitattributes`` gives the op log git's union merge driver (CE-53): created
    holding the line when absent, the line appended (in the file's line endings, after a blank
    line) when the file does not give the op log `merge=union` yet, and left alone when it does.
    No question first: the line names only the engine's own file, as the ``.gitignore`` line does
    (DEC-41, DEC-95). An op log path that git would need quoted there gets a warning instead."""
    if not oplog:
        return
    line = f"{oplog} merge=union"
    if oplog[0] in "#!" or ATTR_SPECIAL & set(oplog):
        skipped.append(REPO_ATTRIBUTES)
        warnings.append(f"{REPO_ATTRIBUTES}: the op log's path ({oplog}) needs quoting there, so init left it alone: give it `merge=union` by hand (FRAMEWORK §5.5 rule 4)")
        return
    path = root / REPO_ATTRIBUTES
    if not path.exists():
        writes[REPO_ATTRIBUTES] = union_line(oplog)
        labels[REPO_ATTRIBUTES] = f"{REPO_ATTRIBUTES} ({line})"
        return
    try:
        old = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        skipped.append(REPO_ATTRIBUTES)
        warnings.append(f"{REPO_ATTRIBUTES} is not UTF-8, so init left it alone: add the line `{line}` to it, or two branches that both wrote op lines conflict at every merge")
        return
    if _union_merged(old, oplog):
        skipped.append(f"{REPO_ATTRIBUTES} (merges {oplog} by union)")
        return
    norm = old.replace("\r\n", "\n")
    sep = "" if not norm or norm.endswith("\n\n") else ("\n" if norm.endswith("\n") else "\n\n")
    add = sep + union_line(oplog)
    writes[REPO_ATTRIBUTES] = old + (add.replace("\n", "\r\n") if "\r\n" in old else add)
    seen[REPO_ATTRIBUTES] = old
    labels[REPO_ATTRIBUTES] = f"{REPO_ATTRIBUTES} ({line} appended)"


def _union_merged(text: str, oplog: str) -> bool:
    """Whether a root ``.gitattributes`` holding ``text`` gives ``oplog`` `merge=union`, the last
    line setting `merge` for it winning, as in git. An approximation of ``git check-attr`` that
    errs only toward appending the line, which is harmless (the appended line comes last, so a
    re-run finds it): only a pattern naming the op log exactly (its path, or its bare file name)
    gives it union, and a wildcard pattern that sets `merge` to anything else undoes that, since
    it may match."""
    base = oplog.rsplit("/", 1)[-1]
    state = False
    for ln in text.splitlines():
        words = ln.split()
        if not words or words[0].startswith("#") or words[0].startswith("[attr]"):
            continue
        merge = [a for a in words[1:] if a in ("merge", "-merge", "!merge") or a.startswith("merge=")]
        if not merge:
            continue
        union = merge[-1] == "merge=union"
        if words[0].lstrip("/") == oplog or words[0] == base:
            state = union
        elif set("*?[") & set(words[0]) and not union:
            state = False
    return state


def _engine_ignored(text: str) -> bool:
    """Whether a root ``.gitignore`` holding ``text`` ignores ``ENGINE_DIR``, the last matching line
    winning as in git (a `!` line re-includes). An approximation of ``git check-ignore`` that errs
    only toward appending the line, which is harmless (the appended line comes last, so a re-run
    finds it): a line naming only something inside the directory (`.context-engine/env/`) does not
    count, a leading space stays part of the pattern as in git, and a later `!` line that may
    re-include anything inside it (`!.context-engine/env/`, or an unanchored `!env/`) undoes it."""
    import fnmatch

    state = False
    for ln in text.splitlines():
        ln = ln.rstrip()  # git drops trailing spaces but keeps leading ones
        if not ln or ln.startswith("#"):
            continue
        neg = ln.startswith("!")
        raw = (ln[1:] if neg else ln).rstrip("/")
        pat = raw.lstrip("/")
        top = pat.split("/")[0]
        if pat in (f"{ENGINE_DIR}/*", f"{ENGINE_DIR}/**") or fnmatch.fnmatchcase(ENGINE_DIR, pat):
            state = not neg
        elif neg and ("/" not in raw or fnmatch.fnmatchcase(ENGINE_DIR, top)):  # a `*` or `**` top matches too
            state = False  # unanchored, or anchored inside ENGINE_DIR: it may re-include part of the env
    return state


def gate_section(text: str) -> tuple[str, str] | None:
    """The Gate section of ``text`` (a ``CLAUDE.md``): its heading and its text up to the next
    heading of level 1 or 2; None when it has none. Only a level 1 or 2 heading reading `Gate`
    (optionally followed by a parenthesis, a colon or a dash and more words) counts, outside code
    fences and HTML comments: the repo's own gate, which the kit block's stub must not double
    (CE-51). A `### Gate` under another section, or `## Gate-keeping`, is not the repo's gate."""
    prose = FENCE_RE.sub("", text.replace("\r\n", "\n").removeprefix("\ufeff"))
    prose = prose[: m.start()] if (m := OPEN_FENCE_RE.search(prose)) else prose  # an unclosed fence runs to the end
    prose = COMMENT_RE.sub("", prose)
    m = GATE_RE.search(prose)
    if not m:
        return None
    nxt = NEXT_HEADING_RE.search(prose, m.end())
    return m.group(0).strip(), prose[m.end() : nxt.start() if nxt else len(prose)]


def _skip_label(root: Path) -> tuple[str, bool]:
    """What ``--skip-settings`` says of a settings file it leaves alone, and whether that file holds
    this repo's orient hook. Read leniently: under ``--skip-settings`` a file init cannot read or
    parse is the owner's to fix, never a refusal (CE-70)."""
    by_hand = "--skip-settings: add the SessionStart hook by hand, kit README § Hook"
    try:
        doc = _strict_json(_read_text(root / SETTINGS).removeprefix("\ufeff"))
    except (Refusal, ValueError, OSError, RecursionError):
        return by_hand, False
    if isinstance(doc, dict) and doc.get("disableAllHooks") is True:
        return "--skip-settings: it sets disableAllHooks, so no hook runs: run orient by hand at session start", False
    want = hook_entry(root)["hooks"][0]
    state, other = _hook_state(doc, want)
    if state == "ours":
        return "holds the orient hook", True
    if state == "stale":
        return f"--skip-settings: its orient hook runs another command ({other}): have the owner replace it with the exec-form hook {hook_exec_form(want)}", False
    return by_hand, False


def _ensure_ignore(root: Path, writes: dict[str, str], skipped: list[str], warnings: list[str], *, write: bool) -> None:
    """The settings file holds (or is about to hold) the hook, with this machine's paths, so git
    must ignore it. When init writes the hook (``write``), it also writes a missing
    ``.claude/.gitignore``; otherwise, and when one exists without the line, it names the gap, on
    every run that finds the hook, so a re-run repeats the warning until it is fixed (CE-70)."""
    if _ignored(root):
        return
    if not (root / SETTINGS_IGNORE).exists():
        if write:
            writes[SETTINGS_IGNORE] = "settings.local.json\n"
        else:
            warnings.append(f"{SETTINGS_IGNORE} is absent and nothing init reads ignores settings.local.json, which holds this machine's paths: create it holding that line, or ignore the file in the repo's own .gitignore")
    else:
        skipped.append(SETTINGS_IGNORE)
        warnings.append(f"{SETTINGS_IGNORE} (it does not ignore settings.local.json, which holds this machine's paths: add that line, or check the repo's own .gitignore does)")


def _ignore_too(root: Path) -> str:
    """What else the owner's yes to the merge brings (DEC-32 asks for it knowing all of it): the
    ``.claude/.gitignore`` that ``_ensure_ignore`` then writes, when nothing ignores the file."""
    if _ignored(root) or (root / SETTINGS_IGNORE).exists():
        return ""
    return f" in it, and would write {SETTINGS_IGNORE} holding settings.local.json beside it (nothing ignores that file)"


def _ignore_lines(path: Path) -> list[str]:
    try:
        text = path.read_bytes().decode("utf-8", "replace") if path.is_file() else ""
    except OSError:
        return []
    return [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]


def _git_matches(pat: str, path: str, directory: bool) -> bool:
    """Whether one ``.gitignore`` pattern (no `!`) matches ``path``, relative to the file holding it, as git does: a `/`
    before the pattern's end anchors it there, else it is tried on the name; `*` stops at a `/` and `**` does not."""
    import fnmatch

    def walk(parts: list[str], pats: list[str]) -> bool:
        if not pats:
            return not parts
        if pats[0] == "**":
            return bool(parts) if len(pats) == 1 else any(walk(parts[i:], pats[1:]) for i in range(len(parts) + 1))
        return bool(parts) and fnmatch.fnmatchcase(parts[0], pats[0]) and walk(parts[1:], pats[1:])

    if pat.endswith("/") and not directory:
        return False
    pat, parts = pat.rstrip("/"), path.split("/")
    return walk(parts, pat.lstrip("/").split("/")) if "/" in pat else fnmatch.fnmatchcase(parts[-1], pat)


def _ignored(root: Path, name: str = "settings.local.json", directory: bool = False) -> bool:
    """Whether the repo's own ``.gitignore`` and then ``.claude/.gitignore`` ignore ``.claude/<name>``
    (the settings file by default; ``directory``: it is one), read the way git reads them: the last matching line
    wins, a negation (`!`) re-includes, a deeper file overrides the root one, and nothing under an excluded
    ``.claude`` can be re-included. An approximation of ``git check-ignore`` (init does not use git): it does not read
    ``.git/info/exclude``, ``core.excludesFile`` or other nested files, so it errs toward writing
    the ignore file, or a warning (CE-70, CE-246)."""
    parent = state = False
    for ln in _ignore_lines(root / ".gitignore"):
        neg, pat = ln.startswith("!"), ln.removeprefix("!")
        if _git_matches(pat, ".claude", True):
            parent = not neg
        if _git_matches(pat, f".claude/{name}", directory):
            state = not neg
    if parent:
        return True
    for ln in _ignore_lines(root / SETTINGS_IGNORE):
        if _git_matches(ln.removeprefix("!"), name, directory):
            state = not ln.startswith("!")
    return state


def _replaceable(path: Path) -> None:
    """Refuse, at plan time and so before any write, a settings file the merge cannot replace
    whole without harm: hard-linked (the replace would split the link) or not writable."""
    target = Path(os.path.realpath(path))  # a symlink is followed: the file it names is replaced
    remedy = "add the hook by hand (kit README § Hook), or run init with --skip-settings"
    if target.stat().st_nlink > 1:
        raise Refusal(f"{SETTINGS} is hard-linked, and replacing it would split the link, so it was left untouched", remedy)
    if not os.access(target, os.W_OK):
        raise Refusal(f"{SETTINGS} is not writable, so it was left untouched", "make it writable and run init again, or " + remedy)


def _read_text(path: Path) -> str:
    try:
        return path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as e:
        raise Refusal(f"{path.name} is not UTF-8 ({e.reason} at byte {e.start}), so it was left untouched", "save it as UTF-8, then run init again") from None


def _current(path: Path) -> str | None:
    return path.read_bytes().decode("utf-8", "replace") if path.exists() else None


def _write(root: Path, rel: str, text: str, seen: dict[str, str], done: list[str]) -> None:
    """Create ``rel``, refusing if it appeared after the plan; or, for a file the plan read, write
    it only if it still holds the text the plan read. ``CLAUDE.md`` is written in place, so a
    linked one stays linked. A settings file the hook is merged into is written to a temp file,
    re-read, and replaced whole, atomically and with its mode: Claude Code writes the owner's permission grants into
    it, and a grant written before the re-read is kept by refusing. One written in the instant
    between the re-read and the replace is lost: there is no lock shared with Claude Code."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    so_far = f"created so far: {', '.join(done) or 'none'}; run init again, it skips what exists"
    if rel in APPENDED and rel in seen:
        if _current(path) != seen[rel]:
            what = {CONTRACT_TARGET: "the kit block", REPO_IGNORE: f"{ENGINE_DIR}/", SETTINGS_IGNORE: "worktrees/"}.get(rel, "the op log's merge=union line")
            raise Refusal(f"{rel} changed while init ran, so {what} was not appended", so_far)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        done.append(rel)
        return
    if rel in seen:
        target = Path(os.path.realpath(path))
        fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=f"{target.name}.", suffix=".init.tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            if target.exists():
                shutil.copymode(target, tmp)  # mkstemp makes it 0600
            if _current(path) != seen[rel]:
                raise Refusal(f"{rel} changed while init ran, so nothing was written to it", so_far)
            try:
                os.replace(tmp, target)
            except OSError as e:
                raise Refusal(f"{rel} could not be replaced ({e.strerror or e}), so nothing was written to it", f"close whatever holds it open, then run init again; {so_far}") from None
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        done.append(rel)
        return
    mode = "x"  # create only: a file that appeared after the plan is refused, never overwritten
    try:
        with open(path, mode, encoding="utf-8", newline="") as f:
            f.write(text)
    except FileExistsError:
        raise Refusal(f"{rel} appeared while init ran, so it was left as it is", so_far) from None
    done.append(rel)


class _Unusable(ValueError):
    """Why the user's settings file cannot be used, as a phrase that reads after its path."""


def _os_reason(e: OSError) -> str:
    return f"could not be read ({e.strerror or e})"


def _user_settings(path: Path) -> tuple[str | None, float | int | None]:
    """The user's settings file as (text, days it keeps transcripts); text is None when there is no
    file, days when it does not say. Raises ``_Unusable`` for a file init must not edit, or
    ``OSError`` for one it cannot read."""
    if path.is_symlink() and not path.exists():
        raise _Unusable("is a link to a file that does not exist")
    if not path.exists():
        return None, None
    if not path.is_file():  # before reading: a FIFO would hang
        raise _Unusable("is not a regular file")
    try:
        text = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        raise _Unusable("is not UTF-8") from None
    body = text.removeprefix("\ufeff")
    if not body.strip():
        return text, None
    try:
        doc = _strict_json(body)
    except (ValueError, RecursionError) as e:
        raise _Unusable(f"is not JSON init can edit ({e})") from None
    if not isinstance(doc, dict):
        raise _Unusable("does not hold a JSON object")
    if CLEANUP not in doc:
        return text, None
    days = doc[CLEANUP]
    if isinstance(days, bool) or not isinstance(days, (int, float)) or days < 1 or days % 1:  # never replaced: it may have meant less
        raise _Unusable(f"sets {CLEANUP} to {json.dumps(days)}, which is not a whole number of days of 1 or more")
    return text, days


def _with_days(text: str, days: int) -> str:
    """``text``, a JSON object, with its top-level ``cleanupPeriodDays`` set to ``days``: only the
    number changes, or one member is added after the last; every other byte stays."""
    dec, ws = json.JSONDecoder(), re.compile(r"[ \t\r\n]*")

    def skip(i: int) -> int:
        return ws.match(text, i).end()

    start = text.index("{") + 1
    first = i = skip(start)
    end = None
    while text[i] != "}":
        name, j = dec.raw_decode(text, i)
        value = skip(skip(j) + 1)
        _, end = dec.raw_decode(text, value)
        if name == CLEANUP:
            return text[:value] + str(days) + text[end:]
        i = skip(end)
        if text[i] == ",":
            i = skip(i + 1)
    item = f'"{CLEANUP}": {days}'
    if end is None:  # an empty object
        nl = "\r\n" if "\r\n" in text else "\n"
        return text[:start] + nl + "  " + item + nl + text[first:]
    return text[:end] + "," + (text[start:first] or " ") + item + text[end:]


def _writable(path: Path) -> None:
    """Raise ``_Unusable`` where replacing the file ``path`` names would fail or damage something."""
    target = Path(os.path.realpath(path))
    if target.exists():
        st = target.stat()
        if st.st_nlink > 1:
            raise _Unusable("is hard-linked, and replacing it would split the link")
        if not os.access(target, os.W_OK):
            raise _Unusable("is not writable")
        euid = getattr(os, "geteuid", None)
        if euid is not None and euid() != st.st_uid:
            raise _Unusable("belongs to another user")
    above = next(p for p in target.parents if p.exists())
    if not above.is_dir():
        raise _Unusable(f"is under {above.as_posix()}, which is not a directory")
    if not os.access(above, os.W_OK):
        raise _Unusable("is in a directory that is not writable")


def _replace_user_settings(path: Path, old: str | None, new: str) -> None:
    """Replace the file ``path`` names with ``new``, atomically and with its mode, unless it no longer
    holds ``old``. A write between that re-read and the replace is lost: no lock is shared with
    Claude Code. ``_writable`` refuses another owner's file; ACLs and extended attributes are not kept."""
    target = Path(os.path.realpath(path))
    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=f"{target.name}.", suffix=".init.tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(new)
            f.flush()
            os.fsync(f.fileno())
        if target.exists():
            shutil.copymode(target, tmp)  # a new file keeps mkstemp's 0600: settings can hold tokens
        now = target.read_bytes() if target.exists() else None
        if now != (None if old is None else old.encode("utf-8")):
            raise _Unusable("changed while init ran")
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _transcripts(keep: str, dry_run: bool) -> tuple[str, tuple[Path, str, str | None, str] | None]:
    """init's words about how long Claude Code keeps transcripts ("" for none), and the write still
    to make: (file, its path as shown, old text, new text). Writes nothing itself (CE-382)."""
    if not keep and os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        return "", None  # a cloud session's machine is thrown away
    shown = "~/.claude/settings.json"
    try:
        try:
            path = C.claude_home() / "settings.json"
        except RuntimeError:
            raise _Unusable("could not be found (this machine names no home directory)") from None
        shown = path.as_posix()
        if path.is_symlink():
            shown += f" (a link to {Path(os.path.realpath(path)).as_posix()})"
        old, days = _user_settings(path)
        if not keep:
            if days is not None:
                return "", None
            how = "pass init" if dry_run else "run init --skip-settings"  # a set-up repo: no hook beside the plugin's
            return (f"transcripts: Claude Code deletes them after 30 days by default, and {shown} does not set {CLEANUP}: ask the owner how "
                    f"long to keep them, then {how} --keep-transcripts month, year or forever (kit README § Keep transcripts longer)"), None
        want = KEEP_DAYS[keep]
        if days is not None and days >= want:
            return f"transcripts: {shown} already keeps them {days} days, so --keep-transcripts {keep} ({want}) changed nothing", None
        _writable(path)
    except (_Unusable, OSError) as e:
        problem = _os_reason(e) if isinstance(e, OSError) else str(e)
        if not keep:
            return f"transcripts: {shown} {problem}, so init cannot tell how long Claude Code keeps them, and left it alone: have the owner fix it", None
        if dry_run:
            return f"transcripts: {shown} {problem}, so init would refuse --keep-transcripts {keep}", None
        raise Refusal(f"{shown} {problem}, so it was left untouched and init wrote nothing",
                      "have the owner fix it, then run init again; or run init without --keep-transcripts") from None
    was = "it was not set" if days is None else f"it was {days}"
    verb = "would set" if dry_run else "set"
    part = f"transcripts: {verb} {CLEANUP} to {want} in {shown} ({was}), for every project on this machine"
    return part, (path, shown, old, _with_days("{}\n" if old is None or not old.removeprefix("\ufeff").strip() else old, want))


def mcp_add_command() -> str:
    """The ``claude mcp add`` that registers this engine's MCP server for the repo Claude Code is
    started in (kit README § 1, DEC-155): the interpreter is the one running now, the engine's own,
    quoted because it may hold a space (``hook_settings`` quotes nothing: it uses exec form). Not checked: that ``claude`` is on PATH, or that the
    command was run."""
    return f'claude mcp add --scope local context-engine -- "{Path(sys.executable).as_posix()}" -m context_engine.mcp'


PLUGIN_INSTALL = "claude plugin install context-engine@context-engine --scope local"  # CE-280, DEC-395: the plugin bundles the MCP server


def next_steps(claude: str) -> str:
    """The bootstrap steps after init, in the kit README's order (§ 2a). The gate step replaces the
    stub's placeholder while ``claude`` (CLAUDE.md as init left it) holds it, and otherwise asks for
    a check of the gate the repo had; naming that command in ``[gate]`` with a code scope is a step
    (CE-240), after it and before lint; registering the MCP server is a step (DEC-155, CE-177), with
    its exact command, after the kit commit and before ``session start``."""
    if GATE_PLACEHOLDER in claude:
        gate = f"replace `{GATE_PLACEHOLDER}` in {CONTRACT_TARGET} § Gate with the repo's test command, "
    else:
        gate = f"check {CONTRACT_TARGET} § Gate runs the repo's tests and ends with `&& context-engine lint`, "
    return (
        f"fill docs/charter.md with the owner, {gate}"
        "set `[gate] command` in context.toml to that command with a code scope (kit README § 5), "
        "so the code gate runs only when the code changed, "
        "run lint, commit the kit's files by path, "
        f"install the plugin with `{PLUGIN_INSTALL}` (recommended: it brings the MCP server, the hooks and the agent types) and ask the owner to restart Claude Code (kit README § Claude Code plugin); the CLI carries every operation without it, "
        "then `session start`"
    )


def init(root: Path | str, prefixes: dict[str, str] | None = None, dry_run: bool = False, merge_settings: bool = False, skip_settings: bool = False, keep_transcripts: str = "") -> str:
    """Write what the repo is missing; return one line naming what was created and skipped.
    ``merge_settings`` (the owner said yes) adds the hook to a settings file that exists;
    ``skip_settings`` (they said no) leaves it alone. ``keep_transcripts`` is their answer to how long
    Claude Code keeps transcripts; only it writes outside the repo (CE-382)."""
    root = Path(root)
    if not root.is_dir():
        raise Refusal(f"{root} is not a directory", "pass the repo root with --root")
    if merge_settings and skip_settings:
        raise Refusal("--merge-settings and --skip-settings contradict each other", "pass the one the owner chose")
    if keep_transcripts and keep_transcripts not in KEEP_DAYS:
        raise Refusal(f"--keep-transcripts takes month, year or forever, not {keep_transcripts!r}", "pass the one the owner chose")
    unchosen = not (root / C.CONFIG_NAME).exists() and "task" not in (prefixes or {})  # a new repo, its task prefix not given (DEC-229)
    if unchosen and not dry_run:  # keyed on dry_run, not on plan's settings: nothing is written
        raise Refusal("init needs the task prefix: the kit gives tasks none of their own", f"{TASK_REMEDY}; `init --dry-run` shows the plan first")
    writes, created, skipped, seen, warnings = plan(root, prefixes, "merge" if merge_settings else "skip" if skip_settings else "preview" if dry_run else "")
    if unchosen:  # a dry run: it shows the whole plan, and names the question instead of refusing
        warnings.insert(0, f"no task prefix chosen: {TASK_REMEDY}")
    keep, pending = _transcripts(keep_transcripts, dry_run)  # before any write: it may refuse
    if not dry_run:
        done: list[str] = []
        for rel, text in writes.items():
            _write(root, rel, text, seen, done)
        if pending:  # last: nothing outside the repo is written by an init that fails
            path, shown, old, new = pending
            try:
                _replace_user_settings(path, old, new)
            except (_Unusable, OSError) as e:
                problem = f"could not be replaced ({e.strerror or e})" if isinstance(e, OSError) else str(e)
                raise Refusal(f"{shown} {problem}, so {CLEANUP} was not set",
                              f"the repo's own files are written (created this run: {', '.join(done) or 'none'}); run init --skip-settings --keep-transcripts {keep_transcripts}") from None
    verb = "would create" if dry_run else "created"
    head = "init (dry run)" if dry_run else "init"
    bootstrap = C.CONFIG_NAME in writes or CONTRACT_TARGET in writes  # a re-run that only fills a gap is no bootstrap
    nxt = "" if dry_run or not bootstrap else "; next: " + next_steps(writes.get(CONTRACT_TARGET) or _current(root / CONTRACT_TARGET) or "")
    counts = f"; {COUNTS_NOTICE}" if C.CONFIG_NAME in writes or C.load(root).working.session_stats else ""
    warn = "".join(f"; warning: {w}" for w in warnings)  # what the owner must act on, apart from what was skipped
    return f"{head}: {verb} {len(created)} ({', '.join(created) or 'none'}); skipped {len(skipped)} ({', '.join(skipped) or 'none'}){warn}{'; ' + keep if keep else ''}{counts}{nxt}"

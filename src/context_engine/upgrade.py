"""``upgrade --dry-run``: what moving this repo's engine pin to this engine will ask (CE-242, US-34).

Read-only for the target repo. It is run by the NEW engine from a clone of the engine repo (kit
README § 4, "Before you start"), because three of its answers live only there: the release notes,
the history that says which steps a pin is past, and the new kit. It opens with whether the new
framework version is a beta or frozen (DEC-480). Four parts:

* the release-note steps the pin lacks, selected by ancestry, never by a section's date (CE-240);
* the kit files the upgrade replaces, adds, or leaves to a merge by hand;
* lint as it will be once those are in place: some guards run only then (G-D0's ACCEPTED enum), so a
  lint run before the upgrade understates it. The kit goes into a temporary copy, never the repo;
* the config this engine no longer reads (``Engine.deprecated_config``).

Not checked: the repo's gate, a repo's own scripts and prose the upgrade makes stale, whether an
optional step is wanted, and an engine clone with uncommitted edits (its files are read as they are).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from . import bootstrap as K
from . import config as C
from . import gate as GATE
from .errors import Refusal
from .store import Failure
from .working import Engine

CHECKOUT = Path(__file__).resolve().parents[2]  # the engine clone, when this package runs from one
NOTES = "docs/framework/RELEASE-NOTES.md"
STAMP = re.compile(r"\*\*Upgrade \(at ([0-9a-f]{7,40})\):\*\*")
CODE_SPAN = re.compile(r"`[^`]+`")  # a span may wrap a line, so it takes newlines
SITE_PACKAGES = ("Lib/site-packages", "lib/python*/site-packages")  # Windows, then Linux and macOS
SHOWN = 3  # how many runbook names a kit line lists; provenance: JUDGEMENT, CE-242
CLONE = (
    "run it from a clone of the engine at the ref you would move to: `git clone https://github.com/averykhoo/context-engine <dir>`, "
    "then `<engine-python> -m context_engine upgrade --dry-run` with PYTHONPATH=<dir>/src (kit README § 4, Before you start)"
)


@dataclass(frozen=True)
class Step:
    sha: str
    title: str
    text: str


def steps(notes: str) -> list[Step]:
    """Every stamped upgrade step in the release notes, in their order (newest first): one per
    bullet, its text running from the stamp to the bullet's end. A stamp in a code span is a
    quotation, not a step. That every step is stamped is pinned by tests/test_release_notes.py."""
    out = []
    for b in re.split(r"\n(?=- |#)", notes.replace("\r\n", "\n")):
        if not b.startswith("- "):
            continue
        m = STAMP.search(CODE_SPAN.sub(lambda s: " " * len(s.group()), b))  # same length, so offsets hold in `b`
        if m:
            title = re.match(r"- \*\*(.+?)\*\*", b, re.DOTALL)
            out.append(Step(m[1], " ".join((title[1] if title else b[2:80]).split()), " ".join(b[m.end():].split())))
    return out


def _git(root: Path, *args: str) -> tuple[int, str]:
    try:
        p = subprocess.run(["git", "-C", str(root), *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=GATE.GIT_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as e:
        raise Refusal(f"git could not run ({e})", "install git: the dry run reads the engine's history with it") from None
    return p.returncode, p.stdout.decode("utf-8", "replace").strip()


def _checkout() -> str:
    """The commit this engine runs at, or a refusal when it does not run from a full clone."""
    rc, top = _git(CHECKOUT, "rev-parse", "--show-toplevel")
    if rc or Path(top).resolve() != CHECKOUT.resolve() or not (CHECKOUT / NOTES).is_file():
        raise Refusal("this engine is an installed package, with no release notes or history to read", CLONE)
    if _git(CHECKOUT, "rev-parse", "--is-shallow-repository")[1] != "false":
        raise Refusal("the engine clone is shallow, so it cannot say which steps a pin is past", "run `git fetch --unshallow` in it")
    return _git(CHECKOUT, "rev-parse", "HEAD")[1]


def installed(root: Path) -> tuple[str, Path] | None:
    """(commit, site-packages) of the engine pinned in the repo's ``.context-engine/env/``, from
    pip's ``direct_url.json``; None when there is none, it is not from git, or two disagree."""
    found: dict[str, Path] = {}
    for pat in SITE_PACKAGES:
        for f in (root / K.ENGINE_ENV).glob(f"{pat}/context_engine-*.dist-info/direct_url.json"):
            try:
                found[str(json.loads(f.read_text(encoding="utf-8"))["vcs_info"]["commit_id"])] = f.parents[1]
            except (OSError, ValueError, KeyError, TypeError):
                continue
    return next(iter(found.items())) if len(found) == 1 else None


def _pin(root: Path, given: str) -> tuple[str, Path | None]:
    """The pin's full commit in the engine clone, and the old kit when the env still holds that pin."""
    have = installed(root)
    ref = given or (have[0] if have else "")
    if not ref:
        raise Refusal(f"{K.ENGINE_ENV}/ names no engine commit", "pass the pin with `--from <commit>`: the ref in the repo's install line, or in its latest upgrade's ledger line")
    rc, sha = _git(CHECKOUT, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    if rc:
        raise Refusal(f"the pin {ref} is no commit of this engine clone", "run `git fetch --all --tags` in the clone, or check the ref")
    kit = have[1] / "context_engine" / "kit" if have and have[0] == sha else None
    return sha, kit if kit and kit.is_dir() else None


def _past(sha: str, pin: str) -> bool:
    """Whether ``pin`` contains ``sha``. Neither yes nor no (a commit the clone lacks) is a refusal."""
    rc, _ = _git(CHECKOUT, "merge-base", "--is-ancestor", sha, pin)
    if rc not in (0, 1):
        raise Refusal(f"git cannot place {sha} in the engine's history", "run `git fetch --all` in the engine clone")
    return rc == 0


def _date(sha: str) -> str:
    return _git(CHECKOUT, "show", "-s", "--no-show-signature", "--format=%ad", "--date=short", sha)[1]


def _lf(p: Path) -> str | None:
    return p.read_bytes().decode("utf-8", "replace").replace("\r\n", "\n") if p.is_file() else None


def _put(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8"))


def replace_kit(copy: Path, cfg: C.Config, old_kit: Path | None) -> list[str]:
    """Kit README § 4 step 2 on ``copy``, a throwaway copy of the repo: the kit block, the contract,
    the runbooks, the agent types (a repo whose git ignores ``.claude/`` sees them as "added": the copy lacks
    ignored files). One line per thing done, and per thing left to a person."""
    out = []
    contract = copy / cfg.contract
    text = _lf(contract) or ""
    block = K.kit_block(text)
    if block is None or block[1] is None:
        out.append(f"- {cfg.contract}: no complete kit block, so neither it nor the contract is replaced here (kit README § 4, step 2)")
    else:
        new = _lf(K.KIT / K.BOOTLOADER)
        new = new[new.index(K.BEGIN) : new.index(K.END) + len(K.END)]
        i = text.index(f"<!-- context-engine kit {block[0]} begin -->")
        end = f"<!-- context-engine kit {block[0]} end -->"
        j = text.index(end, i) + len(end)
        if text[i:j] != new:
            inline = "" if K.IMPORT_RE.search(block[1]) else "; it holds the rules inline, so first move its gate command to `## Gate` below the block"
            out.append(f"- {cfg.contract}: the kit {block[0]} block is replaced{inline}")
            _put(contract, text[:i] + new + text[j:])
        dest = contract.parent / K.CONTRACT_DEST
        had, want = _lf(dest), _lf(K.KIT / K.CONTRACT)
        if had != want:
            was, now = K.framework(had or ""), K.framework(want)
            moved = f" ({was} -> {now})" if was and was != now else ""
            out.append(f"- {dest.relative_to(copy).as_posix()}: {'added' if had is None else 'replaced whole'}{moved}")
            _put(dest, want)
    uses = K._uses(cfg)
    unsure = "" if old_kit else "; the old kit is not at hand, so check git for edits of your own first"

    def sort(files: dict[str, str], noun: str, own_what: str, used: bool) -> None:
        added, replaced, own = [], [], []
        for src, dst in files.items():
            have, want = _lf(copy / dst), _lf(K.KIT / src)
            if have == want or (used and have is None and not K._used(dst, uses)):
                continue
            if have is None:
                added.append(dst)
            elif old_kit and have != _lf(old_kit / src):
                own.append(dst)  # not the old kit's text, so the repo edited it: left as it is
                continue
            else:
                replaced.append(dst)
            _put(copy / dst, want)
        for names, what, show in ((replaced, f"replaced with the kit's{unsure}", SHOWN), (added, "added by `context-engine init`", SHOWN), (own, own_what, len(own))):
            if names:
                rest = f", and {len(names) - show} more" if len(names) > show else ""
                out.append(f"- {len(names)} {noun} {what}: {', '.join(names[:show])}{rest}")

    sort({s: d for s, d in K.FILES.items() if d.startswith("docs/runbooks/")}, "runbook file(s)", "edited by this repo, merge by hand", True)
    # CE-359: the plugin's agent types, written by `init` whatever the plugin; a copy that is not the old kit's is the repo's
    sort(K.AGENTS, "agent type file(s)", "not the old kit's copy (changed here, or copied by hand), merge by hand", False)
    return out


def _copy(root: Path, tmp: Path) -> Path:
    """The repo as lint reads it, in ``tmp``: a clone that borrows its history (so lint's commit
    lookups answer), then every file git does not ignore, as it is on disk now."""
    top, prefix = _git(root, "rev-parse", "--show-toplevel")[1], _git(root, "rev-parse", "--show-prefix")[1]
    if _git(root, "clone", "--quiet", "--shared", "--no-checkout", top, str(tmp / "r"))[0]:
        raise Refusal(f"git could not clone {top} into {tmp}", "check that the temporary directory is writable and has room")
    _git(tmp / "r", "read-tree", "HEAD")  # so the index lists what is tracked; no HEAD before a first commit, which is fine
    copy = tmp / "r" / prefix
    for rel in GATE.files(root):
        if (root / rel).is_file():
            (copy / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / rel, copy / rel)
    return copy


def preview(root: Path, old_kit: Path | None) -> tuple[list[str], list[Failure], list[Failure]]:
    """(kit lines, lint now, lint once the kit is in place). The last is lint on the repo itself, less
    what replacing the kit clears and plus what it adds between two lints of the copy: a file git
    ignores is absent from the copy, and only the difference keeps that from showing as a failure."""
    now = Engine(root).lint()
    with tempfile.TemporaryDirectory(prefix="ce-up-", ignore_cleanup_errors=True) as t:
        copy = _copy(root, Path(t).resolve())
        before = Engine(copy).lint()
        kit = replace_kit(copy, C.load(copy), old_kit)
        after = Engine(copy).lint()
    kept = [f for f in now if f in after or f not in before]
    return kit, now, kept + [f for f in after if f not in before and f not in now]


def dry_run(root: Path | str, pin: str = "") -> tuple[int, str]:
    """The report, and 0; 1 when this engine refuses the repo's config, so the report is partial."""
    root = Path(root).resolve()
    if not (root / C.CONFIG_NAME).is_file():
        raise Refusal(f"no {C.CONFIG_NAME} at {root}, so there is no adopted repo to upgrade", "pass the repo root with --root; a new repo runs `context-engine init`")
    if _git(root, "rev-parse", "--is-inside-work-tree")[1] != "true":
        raise Refusal(f"{root} is not in a git work tree", "pass the root of the repo's checkout")
    new = _checkout()
    old, old_kit = _pin(root, pin)
    out = [f"upgrade (dry run): {old[:9]} ({_date(old)}) -> {new[:9]} ({_date(new)}); nothing in this repo is written"]
    if not _past(old, new):
        out.append(f"warning: the pin is not in {new[:9]}'s history, so this would be a downgrade or a move to another branch")
    version = K.framework()
    state = "a beta, so its contract may still change in place, and a repo on it copies the contract once more when it is frozen"
    if not version.endswith(K.BETA):
        state = "frozen, so its contract changes only with a new version"
    out.append(f"Framework {version}: {state}")
    owed = [s for s in steps((CHECKOUT / NOTES).read_text(encoding="utf-8")) if not _past(s.sha, old)]
    out += ["", f"Release-note steps the pin lacks: {len(owed)}"]
    for s in owed:
        out += [f"- at {s.sha} ({_date(s.sha)}): {s.title}", f"  {s.text}"]
    try:
        cfg = C.load(root)
    except (Refusal, ValueError) as e:  # ValueError: not TOML
        why = f"{e.message}. Remedy: {e.remedy}" if isinstance(e, Refusal) else f"{e}. Remedy: fix it"
        return 1, "\n".join([*out, "", f"Kit files, lint and config: NOT CHECKED, because this engine refuses {C.CONFIG_NAME}: {why}; then run this again"])
    if not (cfg.gate.command or cfg.gate.parts):
        out += ["", f"Whatever the pin: {C.CONFIG_NAME} sets no `[gate] command`, so no run of the code gate is recorded (kit README § 5)"]
    kit, now, then = preview(root, old_kit)
    out += ["", "Kit files:", *(kit or ["- none: every one is this engine's already"])]
    out += ["", f"Lint under this engine: {len(now)} failure(s) now, {len(then)} once the kit files are in place", *(f"- {f}" for f in then)]
    if gone := Engine(root).deprecated_config():
        out += ["", "Config this engine no longer reads:", *gone]
    out += ["", "To upgrade: kit README § 4 (src/context_engine/kit/README.md in the engine clone)"]
    return 0, "\n".join(out)

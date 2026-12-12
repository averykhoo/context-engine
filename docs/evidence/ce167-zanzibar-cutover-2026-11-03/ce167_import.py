"""CE-167: adopt the context-engine record engine in graph-reachability-zanzibar-index ("zanzibar").

One script for the whole import, run on a fresh clone of the backup bundle (the rehearsal) and then,
unchanged, on the ce-cutover worktree (the live run):

    <zanzibar python> ce167_import.py <repo> --pin <engine sha> --log <dir> [--steps A,env,B,C,D,E]

<repo> must be on branch ce-cutover at 4826a01 with a clean tree (step 0 refuses otherwise). Each step
commits by path; nothing is pushed, merged or tagged. The driver itself imports no engine code: every
engine operation runs in <repo>/.context-engine/env (the pinned, non-editable install, DEC-1), and the
board import re-invokes this same file there in helper mode (`--helper create-board`), so the 181 KB
body that no command line can carry goes through the engine's own `Store.create_many`.

Steps (each asserts its anchors exactly once, so a drifted file fails loudly instead of half-editing):
  A    pre-init zanzibar commit: scripts/gate_status.py keeps the engine's config and ledger
       (context.toml, docs/ledger/) out of the tiles' code scope; .gitignore gains .context-engine/;
       .gitattributes pins the engine's files LF. Two new tests, sabotaged; doc_counts --generate.
  env  conda env at .context-engine/env (python 3.12), engine installed from GitHub at the pin.
  B    CLAUDE.md gets its `## Gate` and engine sections, then `init` (DEC/TK/US prefixes); context.toml is
       fitted to this repo (legacy task values, HOLD, caps); lint red only where C/D/E will fix it.
  S    session start (zanzibar's own first engine session).
  C    the board: 303 task.py records become engine records in tasks/ (TK185 -> TK-185 with alias TK185,
       the other series TK-186.. with their old id as alias, ASK-1..3 stay question records), bodies byte
       for byte; scripts/task.py is retired from the gate (it refuses an engine tree; its live-corpus tests
       read the corpus at 4826a01 from git); handoff_lint reads the engine's frontmatter. check_board.py
       (independent of this file) proves conservation.
  D    HANDOFF.md archived verbatim (doc archive) and replaced by the engine-shaped note.
  E    decisions: docs/architecture/decision-log.md, one record per `##` section, imported with
       check_decisions.py proving conservation; the log frozen in place with a pointer line; the old
       session ledger frozen the same way.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = "4826a0151b59a390157208c2ba5bd50c7a479c64"
DATE = "2026-11-03"
ACTOR = "claude-code/claude-opus-5-5"
TOOLS = Path(__file__).resolve().parent
ZPY = "C:/Users/user/anaconda3/envs/graph-reachability-zanzibar-index/python.exe"
CONDA = "C:/Users/user/anaconda3/Scripts/conda.exe"
ENGINE_URL = "https://github.com/averykhoo/context-engine"
TRAILER = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"

ROOT: Path = Path(".")
LOG: Path = Path(".")


# -- plumbing ---------------------------------------------------------------------------------------
def say(msg):
    line = f"- {dt.datetime.now():%H:%M:%S} {msg}"
    print(line, flush=True)
    with open(LOG / "verdicts.md", "a", encoding="utf-8") as f:
        f.write(line + "\n")


class Fail(Exception):
    pass


def die(msg):
    say(f"FAIL: {msg}")
    raise Fail(msg)


def run(args, *, cwd=None, env=None, check=True, out=None, input_=None):
    """Run a command; its combined output goes to LOG/<out> when named. Returns (rc, text)."""
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.run([str(a) for a in args], cwd=str(cwd or ROOT), env=e, capture_output=True, input=input_)
    text = (p.stdout + p.stderr).decode("utf-8", errors="replace")
    if out:
        (LOG / out).write_text(text, encoding="utf-8")
    if check and p.returncode != 0:
        die(f"{' '.join(str(a) for a in args)[:160]} -> rc {p.returncode}: {text[-1500:]}")
    return p.returncode, text


def git(*args, check=True, out=None):
    return run(["git", "-c", "core.autocrlf=false", *args], check=check, out=out)[1]


def env_py():
    return ROOT / ".context-engine" / "env" / "python.exe"


def session_key():
    p = LOG / "key.txt"
    return p.read_text(encoding="utf-8").strip() if p.exists() else ""


def ce(*args, check=True, out=None):
    """The pinned engine, from its own env (never the context-engine checkout: PYTHONPATH is cleared)."""
    env = {"CE_ACTOR": ACTOR, "PYTHONPATH": "", "PYTHONPYCACHEPREFIX": str(LOG / "pycache-engine")}
    if session_key():
        env["CE_SESSION"] = session_key()
    return run([env_py(), "-m", "context_engine", *args], env=env, check=check, out=out)


def zpy(*args, check=True, out=None, env=None):
    e = {"PYTHONPYCACHEPREFIX": tempfile.mkdtemp(prefix="ce167-pyc-")}  # a fresh bytecode cache every run
    e.update(env or {})
    return run([ZPY, *args], check=check, out=out, env=e)


def read_lf(rel):
    data = (ROOT / rel).read_bytes()
    return data.decode("utf-8"), b"\r\n" in data


def edit(rel, old, new, count=1):
    """Replace ``old`` by ``new`` in ``rel``; ``old`` must occur exactly ``count`` times. Line endings kept."""
    text, crlf = read_lf(rel)
    text = text.replace("\r\n", "\n")
    n = text.count(old)
    if n != count:
        die(f"anchor in {rel} found {n} times, want {count}: {old[:90]!r}")
    text = text.replace(old, new)
    if crlf:
        text = text.replace("\n", "\r\n")
    (ROOT / rel).write_bytes(text.encode("utf-8"))


def write(rel, text):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8"))


def commit(paths, message, *, engine=False):
    """Commit exactly ``paths``. With ``engine``, through `context-engine commit` (it adds the op lines
    still uncommitted and the `Session:` trailer); otherwise a plain `git commit -o`."""
    msg = LOG / "msg.txt"
    msg.write_text(message.rstrip("\n") + "\n", encoding="utf-8")
    if engine:
        ce("commit", *paths, "-F", msg, out="commit.txt")
    else:
        new = [p for p in git("ls-files", "-o", "--exclude-standard", "--", *paths).split("\n") if p]
        if new:
            git("add", "--", *new)
        git("commit", "-q", "-F", str(msg), "-o", "--", *paths)
    return git("log", "-1", "--format=%h").strip()


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# -- step 0 -----------------------------------------------------------------------------------------
def step0():
    if git("rev-parse", "--abbrev-ref", "HEAD").strip() != "ce-cutover":
        die("not on branch ce-cutover")
    if git("status", "--porcelain").strip():
        die("tree not clean")
    if run(["git", "merge-base", "--is-ancestor", BASE, "HEAD"], check=False)[0] != 0:
        die("4826a01 is not an ancestor")
    say(f"step 0 PASS: ce-cutover at {git('rev-parse', '--short', 'HEAD').strip()}, clean")


# -- step A: pre-init zanzibar commit -----------------------------------------------------------------
GS_DOC = (
    'CODE_SCOPE_MD_KEEP = (b"tasks/", b"HANDOFF.md", b"PYPI_README.md", b"CHANGELOG.md",\n'
    '                      b"formal/CORRESPONDENCE.md", b"userdocs/")\n'
)
GS_NEW = GS_DOC + (
    "\n"
    "# The record engine's own files (context-engine, adopted 2026-11-03, context-engine CE-167):\n"
    "# `context.toml` is its config and `docs/ledger/` holds its session ledger and op log, which\n"
    "# EVERY engine write appends to. No collected test reads either (both are new, and nothing\n"
    "# under tests/ or formal/conformance/ names them), so like markdown they move `t2a` (`lean`)\n"
    "# but not `t2c`: an engine write does not stale the nine pytest tiles. Exact name and\n"
    "# directory prefix, so `tests/context.toml` or `docs/ledgers.toml` stay code. Pinned both ways\n"
    "# by tests/test_gate_status.py::test_engine_writes_do_not_move_the_code_scoped_id and\n"
    "# ::test_engine_named_files_elsewhere_stay_in_the_code_scope.\n"
    'ENGINE_PROSE_FILES = (b"context.toml",)\n'
    'ENGINE_PROSE_DIRS = (b"docs/ledger/",)\n'
)
GS_IN = '    if p.startswith(b"benchmarks/"):\n        return False\n'
GS_IN_NEW = GS_IN + '    if p in ENGINE_PROSE_FILES or p.startswith(ENGINE_PROSE_DIRS):\n        return False\n'
GS_TESTS = '''

# --------------------------------------------------------------------------- #
# The record engine's files are prose to the tiles (context-engine CE-167, 2026-11-03).
# Written as a PAIR like the exclusions above: the exclusion, and its control.
# SABOTAGE (run by the CE-167 import script, each restored): drop the exclusion -> the first
# test red; widen it to any `context.toml` or any `docs/ledger*` -> the control red.
# --------------------------------------------------------------------------- #
def test_engine_writes_do_not_move_the_code_scoped_id(repo: Path) -> None:
    """`context.toml` and `docs/ledger/` (the engine's op log) change on engine writes only."""
    (repo / "docs" / "ledger").mkdir(parents=True)
    (repo / "context.toml").write_bytes(b"[engine]\\n")
    (repo / "docs" / "ledger" / "ops.jsonl").write_bytes(b'{"op": "new"}\\n')
    before_all, before_code = _id(repo), _code_id(repo)
    (repo / "context.toml").write_bytes(b"[engine]\\ncommit = 'off'\\n")
    (repo / "docs" / "ledger" / "ops.jsonl").write_bytes(b'{"op": "new"}\\n{"op": "set"}\\n')
    assert _id(repo) != before_all, "the ALL scope (lean) must still see an engine write"
    assert _code_id(repo) == before_code


def test_engine_named_files_elsewhere_stay_in_the_code_scope(repo: Path) -> None:
    """The control: only the ROOT `context.toml` and the `docs/ledger/` directory are excluded."""
    for rel in ("tests/context.toml", "docs/ledgers.toml", "docs/x.jsonl", "src/docs/ledger/x.py"):
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_bytes(b"x = 1\\n")
        before = _code_id(repo)
        (repo / rel).write_bytes(b"x = 2\\n")
        assert _code_id(repo) != before, f"{rel} must stay inside the code scope"
'''
GITATTR = (
    "\n# The record engine's files (context-engine, adopted 2026-11-03, context-engine CE-167). The engine\n"
    "# writes LF and lint compares its kit copies (the contract, the runbooks) with the engine's own byte\n"
    "# for byte, so a CRLF checkout would turn them red; tasks/ is already pinned above.\n"
    "context.toml        text eol=lf\n"
    "docs/framework/**   text eol=lf\n"
    "docs/runbooks/**    text eol=lf\n"
    "docs/ledger/**      text eol=lf\n"
    "docs/decisions/**   text eol=lf\n"
    "docs/stories/**     text eol=lf\n"
    "docs/working/**     text eol=lf\n"
    "docs/evidence/**    text eol=lf\n"
    "docs/charter.md     text eol=lf\n"
    "docs/criteria.md    text eol=lf\n"
)


def sabotage(rel, old, new, test, want_red, log):
    """Break ``rel`` (old -> new), run ``test``, expect red naming ``want_red``; restore byte for byte."""
    keep = (ROOT / rel).read_bytes()
    edit(rel, old, new)
    rc, text = zpy("-m", "pytest", "-q", "-p", "no:cacheprovider", test, check=False, out=log)
    (ROOT / rel).write_bytes(keep)
    if rc == 0 or want_red not in text:
        die(f"sabotage {log}: not red for {want_red} (rc {rc})")
    return text.strip().splitlines()[-1]


def keep_eol(rels):
    """Snapshot each file's line endings; the returned callable puts them back after a tool rewrote the file in
    text mode (doc_counts writes FINAL_REVIEW.md with write_text, which is CRLF on Windows: on this LF checkout
    that would commit a whole-file EOL flip)."""
    had = {r: b"\r\n" in (ROOT / r).read_bytes() for r in rels}

    def restore():
        for r, crlf in had.items():
            data = (ROOT / r).read_bytes()
            if not crlf and b"\r\n" in data:
                (ROOT / r).write_bytes(data.replace(b"\r\n", b"\n"))
    return restore


def doc_counts():
    restore = keep_eol(["formal/FINAL_REVIEW.md", "formal/verify.sh"])
    zpy("-m", "formal.conformance.doc_counts", "--generate", out="doc-counts-generate.txt")
    restore()
    zpy("-m", "formal.conformance.doc_counts", "--check", out="doc-counts-check.txt")


def stepA():
    edit("scripts/gate_status.py", GS_DOC, GS_NEW)
    edit("scripts/gate_status.py", GS_IN, GS_IN_NEW)
    t = ROOT / "tests" / "test_gate_status.py"
    t.write_bytes(t.read_bytes() + GS_TESTS.replace("\n", "\r\n" if b"\r\n" in t.read_bytes() else "\n").encode())
    gi = ROOT / ".gitignore"
    data = gi.read_bytes()
    nl = b"\r\n" if b"\r\n" in data else b"\n"
    if b".context-engine" in data:
        die(".gitignore already names .context-engine")
    gi.write_bytes(data + (b"" if data.endswith(nl) else nl) + b"# the record engine's own env (context-engine CE-167), never this repo's" + nl + b".context-engine/" + nl)
    ga = ROOT / ".gitattributes"
    data = ga.read_bytes()
    nl = "\r\n" if b"\r\n" in data else "\n"
    ga.write_bytes(data + GITATTR.replace("\n", nl).encode())
    T = "tests/test_gate_status.py"
    reds = [
        sabotage("scripts/gate_status.py", GS_IN_NEW, GS_IN, T, "test_engine_writes_do_not_move_the_code_scoped_id", "a-sab1.txt"),
        sabotage("scripts/gate_status.py", 'if p in ENGINE_PROSE_FILES or p.startswith(ENGINE_PROSE_DIRS):',
                 'if p.endswith(ENGINE_PROSE_FILES) or p.startswith(ENGINE_PROSE_DIRS):', T, "test_engine_named_files_elsewhere_stay_in_the_code_scope", "a-sab2.txt"),
        sabotage("scripts/gate_status.py", 'ENGINE_PROSE_DIRS = (b"docs/ledger/",)', 'ENGINE_PROSE_DIRS = (b"docs/ledger",)', T,
                 "test_engine_named_files_elsewhere_stay_in_the_code_scope", "a-sab3.txt"),
    ]
    rc, text = zpy("-m", "pytest", "-q", "-p", "no:cacheprovider", T, out="a-tests.txt")
    doc_counts()
    paths = ["scripts/gate_status.py", "tests/test_gate_status.py", ".gitignore", ".gitattributes", "formal/verify.sh", "formal/FINAL_REVIEW.md"]
    extra = [p for p in git("status", "--porcelain").split("\n") if p and p[3:] not in paths]
    if extra:
        die(f"step A touched more than its paths: {extra}")
    h = commit(paths, f"""chore(engine): context.toml and docs/ledger/ are prose to the tiles' code scope

The record engine (context-engine, adopted on this branch, context-engine CE-167) appends to
docs/ledger/ops.jsonl on every write and keeps its config in context.toml. Neither is read by a
collected test, so scripts/gate_status.py::_in_scope now leaves both out of `t2c` (they still move
`t2a`, so `lean` re-runs): an engine write no longer stales the nine pytest tiles. tasks/ and
HANDOFF.md stay in scope. .gitignore gains .context-engine/ (the engine's own env) before that env
exists; .gitattributes pins the engine's files LF (its lint compares kit copies byte for byte).
Two new tests; doc_counts --generate ratchets the floors and the FINAL_REVIEW.md block.

Sabotage: exclusion dropped -> test_engine_writes_do_not_move_the_code_scoped_id red ({reds[0]})
Sabotage: any context.toml excluded -> test_engine_named_files_elsewhere_stay_in_the_code_scope red ({reds[1]})
Sabotage: docs/ledger* excluded -> test_engine_named_files_elsewhere_stay_in_the_code_scope red ({reds[2]})

{TRAILER}""")
    say(f"A PASS: {h}; 3/3 sabotage red; {text.strip().splitlines()[-1]}")


# -- env --------------------------------------------------------------------------------------------
def step_env(pin):
    py = env_py()
    if not py.exists():
        run([CONDA, "create", "-y", "-q", "-p", str(ROOT / ".context-engine" / "env"), "python=3.12"], out="conda.txt")
        run([py, "-m", "pip", "install", "-q", f"context-engine @ git+{ENGINE_URL}@{pin}"], out="pip.txt", env={"PYTHONPATH": ""})
    du = list((ROOT / ".context-engine" / "env" / "Lib" / "site-packages").glob("context_engine-*.dist-info/direct_url.json"))
    if len(du) != 1:
        die(f"direct_url.json: {du}")
    info = json.loads(du[0].read_text(encoding="utf-8"))
    if info.get("vcs_info", {}).get("commit_id") != pin or info.get("dir_info", {}).get("editable"):
        die(f"engine not pinned non-editable at {pin}: {info}")
    rc, where = run([py, "-c", "import context_engine; print(context_engine.__file__)"], env={"PYTHONPATH": ""})
    if ".context-engine" not in where:
        die(f"engine imported from {where}")
    if git("status", "--porcelain").strip():
        die("the env is not ignored")
    say(f"env PASS: {run([py, '--version'])[1].strip()}, context-engine @ {pin} (non-editable, {where.strip()})")


# -- step B: CLAUDE.md, init, context.toml ---------------------------------------------------------------
CLAUDE_ANCHOR = "## Running things\n"


def claude_sections(pin):
    return (
        "## Gate\n"
        "`bash formal/verify.sh <phase>` for each phase, one per command (§ Running things), then\n"
        "`context-engine lint`, from the repo root. `python scripts/gate_status.py` says which phases are\n"
        "green on this tree. The engine's own `[gate]` is off (`context.toml`), so `context-engine commit`\n"
        "does not check the gate: ask `gate_status.py` first.\n"
        "\n"
        "## The record engine (`context-engine`, adopted 2026-11-03)\n"
        "- `context-engine` means `.context-engine/env/python.exe -m context_engine` from the repo root,\n"
        "  with `CE_ACTOR=claude-code/<model-id>` and `CE_SESSION=<key>` set in every command. The env is\n"
        "  the engine's own, gitignored, never this repo's; on a fresh checkout or worktree rebuild it:\n"
        "  `conda create -y -p .context-engine/env python=3.12`, then `.context-engine/env/python.exe -m pip\n"
        f"  install \"context-engine @ git+https://github.com/averykhoo/context-engine@{pin}\"`.\n"
        "- Ids: tasks `TK-n` (the old `TK185` is `TK-185`; the other series took new numbers, each old id\n"
        "  an alias that `task show` and `why` resolve), owner questions `ASK-n`, decisions `DEC-n`,\n"
        "  stories `US-n`, goals `G-n`. Never reuse or renumber one; history keeps the old ids.\n"
        "- `context.toml` and `docs/ledger/` are prose to `scripts/gate_status.py` (they move `t2a`, not\n"
        "  `t2c`); an engine write to `tasks/` or `HANDOFF.md` still stales the tiles.\n"
        "- Where this file and the contract differ, this file wins: `claude-fable-5` subagents stay\n"
        "  allowed for executive decisions (§ Who decides).\n"
        "\n"
    )


def toml_sub(text, old, new):
    if text.count(old) != 1:
        die(f"context.toml anchor found {text.count(old)} times: {old[:90]!r}")
    return text.replace(old, new)


ROUTES = '''
# -- zanzibar's own components (context-engine CE-167, 2026-11-03) ------------------------------------
[[routes]]
component = "Pre-engine session ledger"
path = "docs/history/session-log.md"
mode = "FROZEN 2026-11-03 at its 2026-11-01 entry: the engine's ledger replaced it; entry keys stay citation targets"

[[routes]]
component = "Pre-engine decision log"
path = "docs/architecture/decision-log.md"
mode = "FROZEN 2026-11-03: each ## section imported as a DEC record (docs/evidence/decision-import-2026-11-03.md)"

[[routes]]
component = "Spec deviations log"
path = "docs/spec-deviations.md"
mode = "append-only, zanzibar's own: dated implementation divergences, not engine records"

[[routes]]
component = "Formal orientation note"
path = "formal/HANDOFF.md"
mode = "replaced; the Lean work's frontier note, capped by scripts/handoff_lint.py"

[[routes]]
component = "Retired task tool"
path = "scripts/task.py"
mode = "RETIRED 2026-11-03: refuses an engine tree; kept for its tests (fixtures and the corpus at 4826a01)"
'''


def stepB(pin):
    edit("CLAUDE.md", CLAUDE_ANCHOR, claude_sections(pin) + CLAUDE_ANCHOR)
    edit("CLAUDE.md", "  `handoff_lint.py` and `task.py lint`. **Push only after every phase is green** (+ a fuzz\n",
         "  `handoff_lint.py`. **Push only after every phase is green** (+ a fuzz\n")
    edit("CLAUDE.md", "state lives in the tree (`task.py show <id>`) and in\n",
         "state lives on the board (`context-engine task show <id>`) and in\n")
    ce("init", "--prefix", "decision=DEC", "--prefix", "task=TK", "--prefix", "story=US", out="b-init.txt")
    say(f"B init: {(LOG / 'b-init.txt').read_text(encoding='utf-8').strip()[:600]}")
    t = (ROOT / "context.toml").read_text(encoding="utf-8")
    for kind in ("task", "question"):
        head = f'[kinds.{kind}]\ntype = "{"Task" if kind == "task" else "Question"}"\n'
        i = t.index(head)
        j = t.index("\n\n", i)
        block = t[i:j]
        new = block.replace('required = ["title", "pri", "state", "created"]',
                            'required = ["title", "state", "created"]   # provenance: MEASURED 2026-11-03 (CE-167): 57 closed task.py records have no `pri`; the engine still writes one on every new item')
        new = new.replace('enums = { pri = ["NOW", "NEXT", "LATER", "SOMEDAY"], state = ["open", "closed"] }',
                          'enums = { pri = ["NOW", "NEXT", "LATER", "SOMEDAY", "HOLD"], state = ["open", "closed"] }   # HOLD: zanzibar\'s parked-until-unblocked tier (docs/README.md priority vocabulary), kept at the adoption')
        if new.count("HOLD") != 2 or new.count("CE-167") != 1:
            die(f"kinds.{kind} not fitted: {new}")
        t = t[:i] + new + t[j:]
    t = toml_sub(t, 'links = ["CLAUDE.md", "HANDOFF.md", "docs/runbooks", "docs/charter.md", "docs/criteria.md", "tasks"]',
                 'links = ["CLAUDE.md", "HANDOFF.md", "docs/runbooks", "docs/charter.md", "docs/criteria.md"]   # not tasks/: the task.py bodies cite files and symbols as of their dates (history); provenance: JUDGEMENT, CE-167')
    t = toml_sub(t, 'signals = ["CLAUDE.md", "HANDOFF.md", "docs/runbooks", "docs/charter.md", "docs/criteria.md"]',
                 'signals = ["HANDOFF.md", "docs/runbooks", "docs/charter.md", "docs/criteria.md"]   # not CLAUDE.md: its trap and bold-caps budgets are scripts/handoff_lint.py\'s (WARN_BUDGET, MAX_BOLDCAPS); provenance: JUDGEMENT, CE-167')
    claude = (ROOT / "CLAUDE.md").read_bytes().replace(b"\r\n", b"\n")
    nlines, width = claude.count(b"\n"), max(len(x.decode("utf-8")) for x in claude.split(b"\n"))
    i = t.index('component = "Contract"')
    j = t.index("[[routes]]", i)
    block = t[i:j]
    new = re.sub(r"max_lines = 200 .*\n", f"max_lines = 440    # G-D1; provenance: MEASURED 2026-11-03 (CE-167), CLAUDE.md is {nlines} lines after the adoption; its real cap is bytes, scripts/handoff_lint.py::MAX_BYTES; wrong if a needed rule is cut or moved to stay under it\n", block)
    new = re.sub(r"max_bytes = 16000 .*\n", "max_bytes = 0      # no engine cap: scripts/handoff_lint.py::MAX_BYTES['CLAUDE.md'] is the cap, with its ratchet (MAX_BYTES_SLACK); provenance: JUDGEMENT, CE-167; wrong if that cap is retired\n", new)
    new = re.sub(r"max_width = 120 .*\n", f"max_width = 160    # provenance: MEASURED 2026-11-03 (CE-167), the widest line is {width} characters; wrong if a line is wrapped mid-command to fit\n", new)
    if new.count("CE-167") != 3:
        die(f"Contract route not fitted: {new}")
    t = t[:i] + new + t[j:] + ROUTES
    (ROOT / "context.toml").write_bytes(t.encode("utf-8"))
    ce("lint", check=False, out="b-lint.txt")
    blint = (LOG / "b-lint.txt").read_text(encoding="utf-8").splitlines()
    if any(ln.startswith("G-D0") or ln.startswith("G-D9") or ln.startswith("G-R1") for ln in blint):
        die(f"lint after B names the contract, a provenance note or a route: {[ln for ln in blint if ln[:4] in ('G-D0', 'G-D9', 'G-R1')][:3]}")
    keep = (ROOT / "CLAUDE.md").read_bytes()
    (ROOT / "CLAUDE.md").write_bytes(keep.replace(b"framework: 0.5", b"framework: 0.4", 1))
    rc, text = ce("lint", check=False)
    (ROOT / "CLAUDE.md").write_bytes(keep)
    if "G-D0" not in text:
        die("G-D0 sabotage (framework: 0.4) not red")
    new = [p for p in git("ls-files", "-o", "--exclude-standard").split("\n") if p]
    mod = [p[3:] for p in git("status", "--porcelain").split("\n") if p.startswith(" M")]
    h = commit(new + mod, f"""CE-167: adopt the record engine (context-engine @ {pin[:7]}): kit, CLAUDE.md, context.toml

`context-engine init --prefix decision=DEC --prefix task=TK --prefix story=US` (S-n and D-n are taken here
by audit labels): the kit's runbooks, the framework contract and the kit block in CLAUDE.md, the charter and
criteria skeletons, the ledger, the SessionStart hook (machine-local, not committed). CLAUDE.md gains
§ Gate (verify.sh's phases, then `context-engine lint`) and § The record engine (how to run it, the env
and its pin, the ids). context.toml is fitted: HOLD is a pri tier here, `pri` is not required (closed
task.py records have none), CLAUDE.md's caps are handoff_lint's, the task bodies are not link-checked
(history), and zanzibar's own components are routed. The board, the HANDOFF and the decisions follow.

Sabotage: CLAUDE.md `framework: 0.5` -> `0.4` -> lint G-D0 red; restored.

{TRAILER}""")
    say(f"B PASS: {h}; {len(new)} new files; lint before C/D/E {len(blint)} lines (old tasks and HANDOFF only); G-D0 sabotage red")


def stepS():
    rc, text = ce("session", "start", out="s-start.txt")
    m = re.search(r"session (\d{4}-\d{2}-\d{2}[a-z]+) opened", text)
    if not m:
        die(f"session start: {text[:300]}")
    (LOG / "key.txt").write_text(m.group(1), encoding="utf-8")
    say(f"session {m.group(1)} opened")


# -- step C: the board ----------------------------------------------------------------------------------
LIST_FIELDS = ("deps", "related", "labels")  # scripts/task.py::LIST_FIELDS at 4826a01
DATE_ONLY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ORDER = ("title", "brief", "pri", "state", "size", "deps", "related", "parent", "labels", "source", "source_hash", "created", "moved", "updated", "closed")


def parse_taskpy(text):
    """scripts/task.py::parse_file + parse_value at 4826a01, re-implemented: (pairs, raw body). The raw body is
    every byte after the closing `---` line, its leading blank line included, so it is carried exactly."""
    lines = text.split("\n")
    if lines[0] != "---":
        die("no opening ---")
    close = lines.index("---", 1)
    pairs = []
    for raw in lines[1:close]:
        cut = raw.find(": ")
        key, value = (raw[:cut], raw[cut + 2:]) if cut >= 0 else (raw[:-1], "")
        v = value.strip()
        if key in LIST_FIELDS and v.startswith("[") and v.endswith("]"):
            inner = v[1:-1].strip()
            v = [p.strip() for p in inner.split(",") if p.strip()] if inner else []
        pairs.append((key, v))
    body = text.split("\n---\n", 1)[1]
    return pairs, body


def natural(s):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s)]


def legacy_board():
    """Every task.py record at BASE: (path, old id, fields as task.py read them, raw body)."""
    names = [n for n in git("ls-tree", "-r", "--name-only", BASE, "tasks").split("\n") if n.endswith(".md")]
    names = [n for n in names if n not in ("tasks/README.md", "tasks/BANNER.md")]
    out = []
    for n in names:
        raw = subprocess.run(["git", "-C", str(ROOT), "show", f"{BASE}:{n}"], capture_output=True, check=True).stdout
        text = raw.decode("utf-8")
        pairs, body = parse_taskpy(text)
        f = dict(pairs)
        if [k for k, _ in pairs] != ["id", *ORDER[:3], *ORDER[4:]]:
            die(f"{n}: keys {[k for k, _ in pairs]}")
        out.append((n, f["id"], f, body))
    return out


def id_map(board):
    """TK<n> -> TK-<n>; ASK-<n> stays (a question record); every other id -> TK-186.. by (created date, id)."""
    m = {}
    tk = [b for b in board if re.fullmatch(r"TK\d+", b[1])]
    for _, old, _, _ in tk:
        m[old] = f"TK-{int(old[2:])}"
    for _, old, _, _ in board:
        if re.fullmatch(r"ASK-\d+", old):
            m[old] = old
    top = max(int(v[3:]) for v in m.values() if v.startswith("TK-"))
    rest = sorted((b for b in board if b[1] not in m), key=lambda b: (b[2]["created"][:10], natural(b[1])))
    for i, (_, old, _, _) in enumerate(rest, 1):
        m[old] = f"TK-{top + i}"
    if len(set(m.values())) != len(m) or len(m) != len(board):
        die("id map is not one-to-one")
    return m


def scalar(v):
    if v == "":
        return None
    if DATE_ONLY.match(v):
        return {"$date": v}
    return v


def stepC_board():
    board = legacy_board()
    m = id_map(board)
    items = {"task": [], "question": []}
    for path, old, f, body in board:
        new = m[old]
        kind = "question" if new.startswith("ASK-") else "task"
        fields = {}
        if new != old:
            fields["aliases"] = [old]
        closed = path.startswith("tasks/closed/")
        for k in ORDER:
            if k == "state":
                fields["state"] = "closed" if closed else "open"
                if closed:
                    fields["status"] = "deprecated"  # OKF status of a closed item (G-W4)
            elif k == "created":
                fields["created"] = {"$date": f["created"][:10]}
                if f["created"] != f["created"][:10]:
                    fields["taskpy_created"] = f["created"]
            elif k in ("moved", "updated", "closed"):
                if f[k]:  # the engine owns moved/updated/closed (G-W7): task.py's values keep their own keys
                    fields[f"taskpy_{k}"] = f[k]
            elif k == "deps":
                fields["deps"] = [m[d] for d in f["deps"]]
            elif k in LIST_FIELDS:
                fields[k] = f[k]
            else:
                fields[k] = scalar(f[k])
        items[kind].append([new, fields, body])
    payload = LOG / "c-board-payload.json"
    payload.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    env = {"CE_ACTOR": ACTOR, "CE_SESSION": session_key(), "PYTHONPATH": "", "PYTHONPYCACHEPREFIX": str(LOG / "pycache-engine")}
    run([env_py(), __file__, "--helper", "create-board", str(ROOT), str(payload)], env=env, out="c-create.txt")
    old_paths = [b[0] for b in board]
    git("rm", "-q", "--", *old_paths)
    # the id map, a FROZEN evidence doc the CLAUDE.md and the commit point at
    rows = []
    newpath = {}
    for p in sorted((ROOT / "tasks").glob("*.md")):
        mm = re.match(r"^((?:TK|ASK)-\d+)-", p.name)
        if mm:
            newpath[mm.group(1)] = f"tasks/{p.name}"
    for path, old, f, _ in sorted(board, key=lambda b: natural(m[b[1]])):
        rows.append(f"| {old} | {m[old]} | {'closed' if path.startswith('tasks/closed/') else 'open'} | `{path}` | `{newpath.get(m[old], '?')}` |")
    if "?" in "".join(r.split("|")[5] for r in rows):
        die("a converted record has no file")
    write(f"docs/evidence/board-import-idmap-{DATE}.md",
          f"# Board import: the task.py id map ({DATE})\n\n"
          f"FROZEN {DATE} (session {session_key()}): written by the context-engine CE-167 import script when the\n"
          f"task.py tree at `{BASE[:7]}` became engine records; never edited.\n\n"
          "Every record kept its body byte for byte and its frontmatter values; each old id is the record's alias,\n"
          "so `context-engine task show TK185` (or `P6`, `R6-1`, `ZT-P1-1`) resolves. `TK<n>` kept its number as\n"
          "`TK-<n>`; the owner questions `ASK-n` kept their ids as question records; every other series took the\n"
          "next numbers in the order of its `created` date, then its old id. `state` is the directory the record\n"
          "was in (`tasks/closed/` is closed). History, code comments and commit messages keep the old ids.\n\n"
          "| old id | new id | state | old path | new path |\n|---|---|---|---|---|\n" + "\n".join(rows) + "\n")
    return board, m


def helper_create_board(root, payload):
    """Runs inside <repo>/.context-engine/env: the engine's own Store.create_many, all or nothing per kind."""
    import context_engine
    from context_engine import store as store_mod
    if ".context-engine" not in context_engine.__file__:
        raise SystemExit(f"engine imported from {context_engine.__file__}")
    items = json.loads(Path(payload).read_text(encoding="utf-8"))

    def dec(v):
        if isinstance(v, dict) and set(v) == {"$date"}:
            return dt.date.fromisoformat(v["$date"])
        return v
    st = store_mod.Store(root)
    for kind in ("question", "task"):
        batch = [(rid, {k: dec(v) for k, v in fields.items()}, body) for rid, fields, body in items[kind]]
        recs = st.create_many(kind, batch, session=os.environ["CE_SESSION"], actor=os.environ["CE_ACTOR"], op="import")
        print(f"{kind}: {len(recs)} records created")


# -- step C: retire task.py from the gate; teach handoff_lint the engine's records -----------------------------
HL_HELPERS = '''# The record engine owns tasks/ since 2026-11-03 (context-engine CE-167; CLAUDE.md "The record
# engine"). Its records differ from task.py's in two ways the tree readers below must see: a
# record names its task.py id in `aliases:` (`TK185` on `TK-185`), so a ledger that cites the old
# id still resolves; and a closed record stays in tasks/ with `state: closed` instead of moving to
# tasks/closed/, so "top level" no longer means "open". Pinned by tests/test_ce167_engine_tree.py.
_ALIASES_LINE = re.compile(r'^aliases:\\s*\\[(.*)\\]\\s*$')
_STATE_CLOSED = re.compile(r'^state:\\s*closed\\s*$')


def _frontmatter_head(path):
    """A task file's frontmatter lines (between its `---` fences), or its first 20 lines when it
    has none: the window these readers used before the engine's longer frontmatter."""
    with io.open(path, encoding='utf-8') as fh:
        lines = fh.read().split('\\n')
    if lines and lines[0] == '---' and '---' in lines[1:]:
        return lines[1:lines.index('---', 1)]
    return lines[:20]


def _aliases(line):
    m = _ALIASES_LINE.match(line)
    return [a.strip().strip('\\'"') for a in m.group(1).split(',') if a.strip()] if m else []


def _closed_record(head):
    return any(_STATE_CLOSED.match(ln) for ln in head)


def _tree_ids():
'''

CE167_TEST = '''"""context-engine CE-167 (2026-11-03): handoff_lint's task-tree readers on the record engine's records.

The engine owns tasks/ since its adoption. A record carries its task.py id in `aliases:` (`TK185` on
`TK-185`), and a closed record stays in tasks/ with `state: closed`. So `_tree_ids` must take the alias
(else every ledger citation of an old id is red), and `_tree_open_pris`, `_tree_next_asks` and
`_count_scan_files` must skip a closed record (else every closed item counts against NOW and NEXT, and
every closed body is scanned for restated counts). Each test has its control.

SABOTAGE (run by the CE-167 import script, each restored byte for byte):
  `_aliases` returns [] -> test_an_alias_is_a_known_tree_id red
  `_closed_record` returns False -> test_a_closed_engine_record_is_not_open and its ask and count twins red
"""
import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location(
        "ce167_handoff_lint", str(REPO_ROOT / "scripts" / "handoff_lint.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


HL = _load()

OPEN = ("---\\ntype: Task\\nid: TK-7\\naliases: [TK7]\\ntitle: x\\npri: NOW\\nstate: open\\n"
        "created: 2026-11-03\\n---\\n\\nbody\\n")
CLOSED = ("---\\ntype: Task\\nid: TK-8\\naliases: [P8]\\ntitle: y\\npri: NOW\\nstate: closed\\n"
          "status: deprecated\\ncreated: 2026-11-03\\n---\\n\\nbody\\n")
ASK = ("---\\ntype: Question\\nid: ASK-4\\ntitle: q\\npri: NEXT\\nstate: closed\\nstatus: deprecated\\n"
       "created: 2026-11-03\\n---\\n\\nbody\\n")


def _run(root: Path, files: dict, fn):
    (root / "tasks").mkdir()
    for name, text in files.items():
        (root / "tasks" / name).write_bytes(text.encode("utf-8"))
    old = HL.REPO
    HL.REPO = str(root)
    try:
        return fn()
    finally:
        HL.REPO = old


def test_an_alias_is_a_known_tree_id(tmp_path):
    ids = _run(tmp_path, {"TK-7-x.md": OPEN, "TK-8-y.md": CLOSED}, HL._tree_ids)
    assert {"TK-7", "TK7", "TK-8", "P8"} <= ids, ids


def test_an_id_no_record_names_is_still_unknown(tmp_path):
    ids = _run(tmp_path, {"TK-7-x.md": OPEN}, HL._tree_ids)
    assert "P8" not in ids and "TK8" not in ids and "TK7" in ids, ids


def test_a_closed_engine_record_is_not_open(tmp_path):
    pris = _run(tmp_path, {"TK-7-x.md": OPEN, "TK-8-y.md": CLOSED}, HL._tree_open_pris)
    assert pris == [("NOW", "TK-7-x.md")], pris


def test_an_open_engine_record_is_open(tmp_path):
    reopened = CLOSED.replace("state: closed\\nstatus: deprecated\\n", "state: open\\n")
    pris = _run(tmp_path, {"TK-8-y.md": reopened}, HL._tree_open_pris)
    assert pris == [("NOW", "TK-8-y.md")], pris


def test_a_closed_engine_ask_is_not_a_standing_nag(tmp_path):
    assert _run(tmp_path, {"ASK-4-q.md": ASK}, HL._tree_next_asks) == []


def test_an_open_engine_ask_at_next_is_a_standing_nag(tmp_path):
    reopened = ASK.replace("state: closed\\nstatus: deprecated\\n", "state: open\\n")
    assert _run(tmp_path, {"ASK-4-q.md": reopened}, HL._tree_next_asks) == ["ASK-4"]


def test_a_closed_engine_record_is_out_of_the_count_scan(tmp_path):
    files = _run(tmp_path, {"TK-7-x.md": OPEN, "TK-8-y.md": CLOSED}, HL._count_scan_files)
    assert "tasks/TK-7-x.md" in files and "tasks/TK-8-y.md" not in files, files
'''

LIVE_COPY_OLD = '''def live_copy(name):
    """A throwaway copy of the LIVE `tasks/` corpus. The original is never touched."""
    src = os.path.join(LIVE_TREE, 'tasks')
    assert os.path.isdir(src), (
        'the live corpus %s is missing. This is NOT a skip: a control that silently '
        'skips is this repo\\'s house failure mode, and a live-corpus sabotage against no '
        'corpus proves nothing.' % src)
    root = os.path.join(TMP, name)
    if os.path.isdir(root):
        shutil.rmtree(root)
    os.makedirs(root)
    shutil.copytree(src, os.path.join(root, 'tasks'))
    # The live banner lives in the live note since the cutover; a copy of the corpus
    # without it would refuse `board` and fail check 12 for a reason that is not the
    # test's. (`scripts/gate_status.py::CODE_SCOPE_MD_KEEP` lists HANDOFF.md for this.)
    shutil.copy2(os.path.join(LIVE_TREE, 'HANDOFF.md'), banner_path(root))
    return root
'''
LIVE_COPY_NEW = '''# The corpus task.py last owned. The record engine took tasks/ over on 2026-11-03 (context-engine
# CE-167): its records are not task.py's format and task.py refuses that tree, so the live-corpus
# tests read the tree and its note as they stood at the last commit before the adoption, from git
# (raw blobs, no line-ending filter). A checkout without that commit (a shallow clone) FAILS here,
# never skips; gate.yml fetches full history.
LEGACY_CORPUS_REV = '4826a0151b59a390157208c2ba5bd50c7a479c64'
_LEGACY = []


def _legacy_corpus():
    """{repo-relative path: bytes} of tasks/ and HANDOFF.md at LEGACY_CORPUS_REV, read once."""
    if not _LEGACY:
        ls = subprocess.run(['git', '-C', LIVE_TREE, 'ls-tree', '-r', '-z', LEGACY_CORPUS_REV,
                             '--', 'tasks', 'HANDOFF.md'], capture_output=True, check=True).stdout
        entries = [e.split(b'\\t', 1) for e in ls.split(b'\\0') if e]
        shas = [meta.split()[2] for meta, _ in entries]
        out = subprocess.run(['git', '-C', LIVE_TREE, 'cat-file', '--batch'],
                             input=b'\\n'.join(shas) + b'\\n', capture_output=True, check=True).stdout
        blobs, i = {}, 0
        for (_, path), sha in zip(entries, shas, strict=True):
            nl = out.index(b'\\n', i)
            head = out[i:nl].split()
            assert head[0] == sha and head[1] == b'blob', head
            size = int(head[2])
            blobs[path.decode('utf-8')] = out[nl + 1:nl + 1 + size]
            i = nl + 1 + size + 1
        assert len(blobs) > 300 and 'HANDOFF.md' in blobs, sorted(blobs)[:5]
        _LEGACY.append(blobs)
    return _LEGACY[0]


def live_copy(name):
    """A throwaway copy of the `tasks/` corpus task.py last owned (LEGACY_CORPUS_REV), with that
    day's note as its banner. Nothing in the repo is read or touched but git's objects."""
    root = os.path.join(TMP, name)
    if os.path.isdir(root):
        shutil.rmtree(root)
    os.makedirs(root)
    for rel, data in _legacy_corpus().items():
        dest = banner_path(root) if rel == 'HANDOFF.md' else os.path.join(root, *rel.split('/'))
        if not os.path.isdir(os.path.dirname(dest)):
            os.makedirs(os.path.dirname(dest))
        with io.open(dest, 'wb') as fh:
            fh.write(data)
    return root
'''
REFUSAL_TESTS = '''

# --- RETIRED on the record engine's tree (context-engine CE-167, 2026-11-03) -------------
# The engine owns this repo's tasks/ and its records are not task.py's format, so task.py
# refuses a tree with the engine's config (`context.toml`) beside it, before reading anything.
# SABOTAGE (run by the CE-167 import script, restored byte for byte): `refuse_engine_tree`
# made a no-op -> test_an_engine_tree_is_refused_before_anything_is_read red.
def test_an_engine_tree_is_refused_before_anything_is_read():
    root = fresh('engine_tree')
    write(os.path.join(root, 'context.toml'), '[engine]\\n')
    before = tree_bytes(root)
    rc, out, err = run(root, 'counts')
    assert rc == 2, (rc, out, err)
    assert 'belongs to the record engine' in err, err
    assert tree_bytes(root) == before


def test_a_tree_without_the_engine_config_is_still_served():
    """The control: the same fixture without `context.toml` is served as before."""
    root = fresh('engine_tree_control')
    rc, out, err = run(root, 'counts')
    assert rc == 0, (rc, out, err)
'''
TASKPY_REFUSE = '''ENGINE_CONFIG = 'context.toml'


def refuse_engine_tree(root):
    """RETIRED 2026-11-03 (context-engine CE-167): the record engine owns this repo's tasks/.

    Its records are not this tool's format (`type:`, `state:`, `aliases:` keys, `TK-185` ids),
    so every op here would misread them and every write would corrupt one. The engine's config
    beside tasks/ is the mark. A tree without one (every fixture in tests/test_tasktool.py, and
    the corpus as of 4826a01 its live-corpus tests rebuild from git) is still served.
    """
    if os.path.exists(os.path.join(root, ENGINE_CONFIG)):
        raise Refused('tasks/ under %s belongs to the record engine since 2026-11-03 '
                      '(context-engine CE-167): use `context-engine task list` and '
                      '`context-engine task show <id>` (CLAUDE.md "The record engine"). '
                      'Nothing was read or written.' % root)


def find_cycle(edges, start):
'''
VERIFY_4G_OLD = ('  echo "--- [4g/7] task tree lint (scripts/task.py lint) ---"\n'
                 '  ( cd "$REPO_ROOT" && "$PY" "$REPO_ROOT/scripts/task.py" lint )        || { echo "FAIL: task tree lint (see above)"; exit 1; }\n')
VERIFY_4G_NEW = ('  # RETIRED 2026-11-03 (context-engine CE-167). The record engine owns tasks/ since its adoption:\n'
                 '  # its records are not task.py\'s format, and task.py refuses a tree with the engine\'s config\n'
                 '  # beside it (scripts/task.py::refuse_engine_tree). The tree\'s lint is now `context-engine lint`\n'
                 '  # (schema, ids, aliases, the NOW/NEXT caps, deps), the gate\'s last step (CLAUDE.md § Gate); it\n'
                 '  # is not run here because CI does not install the engine. The step keeps its number so the\n'
                 '  # records above still read; task.py\'s own tests still run in the tiles.\n'
                 '  echo "--- [4g/7] task tree lint: RETIRED 2026-11-03 (the record engine\'s lint, CLAUDE.md § Gate) ---"\n')
START_HERE_OLD = (
    "- **Start with `python scripts/task.py board`** — the session-start view, a QUERY over the\n"
    "  file-per-task tree in `tasks/` (bounded by `task.py::BOARD_MAX_LINES`; never restate it).\n"
    "  It opens with the `## Banner` of [`HANDOFF.md`](HANDOFF.md), a **one-hop note** (banner,\n"
    "  still-owed, where to go next; no row table, no item blocks; capped by\n"
    "  `handoff_lint.py::MAX_LINES` / `MAX_BYTES`). `show <id>` is the per-item read (Log newest\n"
    "  first), `ready` lists unblocked work, `list` is capped and says so. At session end write\n"
    "  back via the Rhythm in [`docs/README.md`](docs/README.md) §7.\n")
START_HERE_NEW = (
    "- **Start with `context-engine orient`** (the `SessionStart` hook prints it), then `context-engine\n"
    "  session start`, in the order `docs/runbooks/procedures.md` § Session start gives. The board is\n"
    "  the engine's: one record per item in `tasks/` (`TK-n`, owner questions `ASK-n`), read with\n"
    "  `context-engine task list` and `task show <id>`. [`HANDOFF.md`](HANDOFF.md) is a **one-hop\n"
    "  note** (the engine's banner, facts, where to go next; capped by `handoff_lint.py::MAX_LINES`\n"
    "  / `MAX_BYTES`). End with the engine's clean close (procedures § Clean close).\n")
SOLE_OLD_HEAD = "- **The tree is the SOLE authority on open work** since the 2026-09-06 cutover (spec\n"
SOLE_OLD_TAIL = "    quotes, or a heredoc, or a file.\n"
SOLE_NEW = (
    "- **The engine's board is the SOLE authority on open work** since the 2026-11-03 adoption\n"
    "  (context-engine CE-167). `scripts/task.py` and its tree format are RETIRED: each task.py record\n"
    "  became an engine record in place, body byte for byte, its old id an alias (map:\n"
    "  [`docs/evidence/board-import-idmap-2026-11-03.md`](docs/evidence/board-import-idmap-2026-11-03.md)).\n"
    "  `task.py` refuses an engine tree; `tests/test_tasktool.py` still pins it on fixtures and on the\n"
    "  corpus as of `4826a01`. Its spec and trial docs are history.\n"
    "  * **Every re-rank, close and progress note goes through an engine op** (`task promote` /\n"
    "    `task touch` / `task close` / `task set` / `task comment`), never a hand edit of a task\n"
    "    file's frontmatter (the contract's § Rules).\n"
    "  * The pre-engine ledger [`docs/history/session-log.md`](docs/history/session-log.md) is\n"
    "    FROZEN at its 2026-11-01 entry, and its `read:` / `asked:` receipt lines with it; the\n"
    "    engine's ledger is `docs/ledger/session-log.md`, written by `session close`.\n"
    "  * ⚠ **A message with backticks inside DOUBLE quotes is command-substituted by the shell**\n"
    "    — the backticked text vanishes silently. Use single quotes, `--file`, or a heredoc.\n")
DOCS_README_NOTE = (
    "**2026-11-03 (context-engine CE-167): the record engine took over the board, the session ledger\n"
    "and the end-of-session write-back.** Where this file describes `scripts/task.py`, the\n"
    "`tasks/closed/` tree, entries in `docs/history/session-log.md` or the §7 Rhythm, the engine's\n"
    "procedures win (`docs/runbooks/procedures.md`: session start, clean close). The rest (liveness,\n"
    "banners, signals, stable keys, where things live) stands.\n\n")
TASKS_README_HEAD = (
    "---\ntype: Readme\n---\n\n"
    "FROZEN 2026-11-03 (context-engine CE-167): the task.py tree this file describes is retired. tasks/ holds\n"
    "the record engine's records (`context-engine task list`); this file is kept because docs and history\n"
    "link here.\n\n")


def stepC_retire():
    # handoff_lint: the tree readers see the engine's records
    hl = "scripts/handoff_lint.py"
    edit(hl, "def _tree_ids():\n", HL_HELPERS)
    edit(hl, "            with io.open(os.path.join(d, name), encoding='utf-8') as fh:\n"
             "                for ln in fh.read().split('\\n')[:20]:\n"
             "                    if ln.startswith('id:'):\n"
             "                        out.add(ln[3:].strip())\n"
             "                        break\n",
         "            for ln in _frontmatter_head(os.path.join(d, name)):\n"
         "                if ln.startswith('id:'):\n"
         "                    out.add(ln[3:].strip())\n"
         "                out.update(_aliases(ln))\n")
    edit(hl, "        with io.open(os.path.join(root, name), encoding='utf-8') as fh:\n"
             "            for ln in fh.read().split('\\n')[:20]:\n"
             "                if ln.startswith('pri:'):\n"
             "                    out.append((ln[4:].strip().upper(), name))\n"
             "                    break\n",
         "        head = _frontmatter_head(os.path.join(root, name))\n"
         "        if _closed_record(head):\n"
         "            continue\n"
         "        for ln in head:\n"
         "            if ln.startswith('pri:'):\n"
         "                out.append((ln[4:].strip().upper(), name))\n"
         "                break\n")
    edit(hl, "        with io.open(os.path.join(root, name), encoding='utf-8') as fh:\n"
             "            head = fh.read().split('\\n')[:20]\n",
         "        head = _frontmatter_head(os.path.join(root, name))\n"
         "        if _closed_record(head):\n"
         "            continue\n")
    edit(hl, "            if d == TASKS_DIR and name in TASKS_NON_TASK_MD:\n                continue\n",
         "            if d == TASKS_DIR and (name in TASKS_NON_TASK_MD or\n"
         "                                   _closed_record(_frontmatter_head(os.path.join(full, name)))):\n"
         "                continue\n")
    write("tests/test_ce167_engine_tree.py", CE167_TEST)
    # task.py refuses the engine's tree
    tp = "scripts/task.py"
    edit(tp, "def find_cycle(edges, start):\n", TASKPY_REFUSE)
    edit(tp, "            if os.path.exists(candidate):\n                return Store(os.path.join(cur, 'tasks'))\n",
         "            if os.path.exists(candidate):\n                refuse_engine_tree(cur)\n                return Store(os.path.join(cur, 'tasks'))\n")
    edit(tp, "                    os.path.exists(os.path.join(cur, 'config.json')):\n                return Store(cur)\n",
         "                    os.path.exists(os.path.join(cur, 'config.json')):\n                refuse_engine_tree(os.path.dirname(cur))\n                return Store(cur)\n")
    # its tests: the live corpus is the legacy one, from git; the token scan skips the engine's dirs
    tt = "tests/test_tasktool.py"
    edit(tt, LIVE_COPY_OLD, LIVE_COPY_NEW)
    edit(tt, "    tasks = os.path.join(LIVE_TREE, 'tasks')\n"
             "    assert os.path.isdir(tasks), (\n"
             "        'the live corpus %s is missing. This is a FAILURE, never a skip.' % tasks)\n",
         "    # The corpus is the one task.py last owned (LEGACY_CORPUS_REV): the record engine owns\n"
         "    # tasks/ since 2026-11-03 (context-engine CE-167). The token scan below stays LIVE.\n"
         "    legacy = live_copy('shipped_config')\n"
         "    tasks = os.path.join(legacy, 'tasks')\n")
    edit(tt, "    rc, rows, err = rj(LIVE_TREE, 'list', '--all', '--limit', '0')\n",
         "    rc, rows, err = rj(legacy, 'list', '--all', '--limit', '0')\n")
    edit(tt, "                                '.lake', '.idea', '.pytest_cache', '.hypothesis',\n"
             "                                'tasks')]\n",
         "                                '.lake', '.idea', '.pytest_cache', '.hypothesis',\n"
         "                                'tasks', '.context-engine', '.context')]\n")
    t = ROOT / tt
    t.write_bytes(t.read_bytes() + REFUSAL_TESTS.encode("utf-8"))
    edit("tests/test_invariants_docstring_matches_body.py",
         "    skip = {'.scratch', '.gate-runs', '.git', '.claude', '.lake', 'build', '.venv', '__pycache__'}\n",
         "    skip = {'.scratch', '.gate-runs', '.git', '.claude', '.lake', 'build', '.venv', '__pycache__',\n"
         "            '.context-engine', '.context'}  # the record engine's own env and lock dir (context-engine CE-167)\n")
    # verify.sh: step 4g retired
    edit("formal/verify.sh", VERIFY_4G_OLD, VERIFY_4G_NEW)
    edit("tests/test_tk130_handoff_size_caps.py", "    assert '\"$REPO_ROOT/scripts/task.py\" lint' in verify\n",
         "    assert 'task tree lint: RETIRED' in verify  # 4g retired 2026-11-03 (context-engine CE-167)\n")
    # CLAUDE.md, docs/README.md, tasks/README.md
    edit("CLAUDE.md", START_HERE_OLD, START_HERE_NEW)
    text, _ = read_lf("CLAUDE.md")
    text = text.replace("\r\n", "\n")
    i, j = text.index(SOLE_OLD_HEAD), text.index(SOLE_OLD_TAIL)
    edit("CLAUDE.md", text[i:j + len(SOLE_OLD_TAIL)], SOLE_NEW)
    edit("CLAUDE.md", "  record the decision and its reasoning on the task row (`task.py comment <id> --session\n  <key>`), and move on.",
         "  record the decision and its reasoning on the task row (`context-engine task comment <id>`,\n  or a PROVISIONAL decision record), and move on.")
    edit("CLAUDE.md", "  * **The task row is the index, the doc is the body.** Close with\n    `task.py comment <id> --session <key>` naming the file,",
         "  * **The task row is the index, the doc is the body.** Close with\n    `context-engine task comment <id>` naming the file,")
    edit("docs/README.md", "## 1. One home per statement\n", DOCS_README_NOTE + "## 1. One home per statement\n")
    t = ROOT / "tasks" / "README.md"
    t.write_bytes(TASKS_README_HEAD.encode("utf-8") + t.read_bytes())
    # CLAUDE.md's byte cap: the adoption adds rules (kit block, § Gate, § The record engine)
    size = len((ROOT / "CLAUDE.md").read_bytes().replace(b"\r\n", b"\n"))
    cap = (size + 600 + 99) // 100 * 100
    edit(hl, "    'CLAUDE.md': 32500,\n",
         f"    'CLAUDE.md': {cap},  # raised from 32500 on 2026-11-03 (context-engine CE-167): the engine's kit\n"
         f"                        # block, § Gate and § The record engine are new rules; {size} B then\n")
    return size, cap


LEDGER_FREEZE_OLD = "# session-log.md — the append-only root session ledger\n\n"
LEDGER_FREEZE_NEW = (
    "# session-log.md — the append-only root session ledger\n\n"
    "**FROZEN 2026-11-03 (context-engine CE-167): no entries after 2026-11-01.** The session ledger is\n"
    "now [`docs/ledger/session-log.md`](../ledger/session-log.md), written by `context-engine session\n"
    "close`. This file and its entry keys stay as citation targets; the rules below say how it was kept.\n\n")


def run_tests(tests, out):
    rc, text = zpy("-m", "pytest", "-q", "-p", "no:cacheprovider", *tests, check=False, out=out)
    tail = text.strip().splitlines()[-1] if text.strip() else ""
    if rc != 0:
        die(f"tests red ({out}): {tail}")
    return tail


def checker_sabotage():
    """check_board.py must FAIL on each of five corruptions of a copy of the converted tasks/."""
    reds = []
    files = sorted(p for p in (ROOT / "tasks").glob("*.md") if re.match(r"^(TK|ASK)-\d+-", p.name))
    big = max(files, key=lambda p: p.stat().st_size)
    tk185 = next(p for p in files if p.name.startswith("TK-185-"))

    def flip_body(d):
        p = d / big.name
        data = p.read_bytes()
        k = data.rindex(b"\n", 0, len(data) - 2)
        p.write_bytes(data[:k] + b"\n#" + data[k + 1:])

    def drop(d):
        (d / tk185.name).unlink()

    def field(d):
        p = d / tk185.name
        p.write_bytes(p.read_bytes().replace(b"\nsize: L\n", b"\nsize: M\n", 1))

    def extra(d):
        p = d / tk185.name
        (d / "TK-999-invented.md").write_bytes(p.read_bytes().replace(b"id: TK-185", b"id: TK-999").replace(b"aliases: [TK185]", b"aliases: [ZZ1]"))

    def alias(d):
        p = d / tk185.name
        p.write_bytes(p.read_bytes().replace(b"aliases: [TK185]\n", b""))

    for name, breaker in (("body byte", flip_body), ("record dropped", drop), ("field changed", field), ("record invented", extra), ("alias dropped", alias)):
        d = Path(tempfile.mkdtemp(prefix="ce167-board-"))
        for p in files:
            shutil.copy2(p, d / p.name)
        breaker(d)
        rc, text = run([env_py(), TOOLS / "check_board.py", ROOT, BASE, "--tasks", d], check=False, env={"PYTHONPATH": ""})
        shutil.rmtree(d, ignore_errors=True)
        if rc == 0 or "FAIL" not in text:
            die(f"check_board.py green under sabotage ({name})")
        reds.append(name)
    return reds


def code_sabotage():
    T = "tests/test_ce167_engine_tree.py"
    TT = "tests/test_tasktool.py"
    return [
        sabotage("scripts/handoff_lint.py", "    m = _ALIASES_LINE.match(line)\n", "    return []\n    m = _ALIASES_LINE.match(line)\n", T, "test_an_alias_is_a_known_tree_id", "c-sab-alias.txt"),
        sabotage("scripts/handoff_lint.py", "def _closed_record(head):\n    return any(", "def _closed_record(head):\n    return False and any(", T, "test_a_closed_engine_record_is_not_open", "c-sab-closed.txt"),
        sabotage("scripts/task.py", "    if os.path.exists(os.path.join(root, ENGINE_CONFIG)):\n        raise Refused(", "    if False:\n        raise Refused(",
                 f"{TT}::test_an_engine_tree_is_refused_before_anything_is_read", "test_an_engine_tree_is_refused_before_anything_is_read", "c-sab-refuse.txt"),
        sabotage(TT, LIVE_COPY_NEW, LIVE_COPY_OLD.replace("LIVE_TREE, 'tasks')", "LIVE_TREE, 'tasks')", 1), f"{TT}::test_sabotage_live_min_parsed_floor", "BASELINE NOT GREEN", "c-sab-livecopy.txt"),
    ]


def stepC():
    board, m = stepC_board()
    size, cap = stepC_retire()
    edit("docs/history/session-log.md", LEDGER_FREEZE_OLD, LEDGER_FREEZE_NEW)
    say(f"C: 303 records converted; CLAUDE.md {size} B, its cap raised 32500 -> {cap}")
    rc, text = run([env_py(), TOOLS / "check_board.py", ROOT, BASE, "--report", LOG / "c-check.txt"], check=False, env={"PYTHONPATH": ""})
    if rc != 0:
        die(f"board conservation: {text[-800:]}")
    reds = checker_sabotage()
    write(f"docs/evidence/board-import-check-{DATE}.md",
          f"# Board import: the conservation check ({DATE})\n\n"
          f"FROZEN {DATE} (session {session_key()}): the check the context-engine CE-167 import script ran on the\n"
          "converted tree; never edited. `check_board.py` (kept with the script, sha256 below) shares no code with\n"
          "the converter: it reads the task.py corpus from git with task.py's own grammar and each record with the\n"
          "engine's parser, and needs every body byte-equal, every frontmatter value equal and nothing lost or invented.\n\n"
          "```text\n" + (LOG / "c-check.txt").read_text(encoding="utf-8") + "```\n\n"
          f"Sabotaged before it was believed, each on a copy of the converted tasks/, each FAIL: {', '.join(reds)}.\n\n"
          f"check_board.py sha256 {sha256(TOOLS / 'check_board.py')}; ce167_import.py sha256 {sha256(__file__)}.\n")
    code_reds = code_sabotage()
    doc_counts()
    tail = run_tests(["tests/test_ce167_engine_tree.py", "tests/test_tasktool.py", "tests/test_tk130_handoff_size_caps.py",
                      "tests/test_tk131_claude_md_cap.py", "tests/test_gate_status.py", "tests/test_tk99_floor_ratchet.py",
                      "tests/test_invariants_docstring_matches_body.py", "tests/test_handoff_lint_b_prime.py",
                      "tests/test_handoff_lint_count_guard.py", "tests/test_handoff_lint_row_ids.py",
                      "tests/test_handoff_lint_still_owed.py", "tests/test_handoff_lint_warn_budget.py"], "c-tests.txt")
    zpy("scripts/handoff_lint.py", out="c-handoff-lint.txt")
    zpy("scripts/lint_gate.py", out="c-lint-gate.txt")  # verify.sh lean 4h: ruff + mypy over what C wrote (r2 found B905)
    ce("lint", check=False, out="c-lint.txt")
    left = [ln for ln in (LOG / "c-lint.txt").read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith(("G-D1 HANDOFF.md", "G-D4 HANDOFF.md"))]
    if left:
        die(f"lint after C has more than the old HANDOFF: {left[:5]}")
    paths = ["tasks", "scripts/handoff_lint.py", "scripts/task.py", "tests/test_tasktool.py", "tests/test_ce167_engine_tree.py",
             "tests/test_invariants_docstring_matches_body.py", "tests/test_tk130_handoff_size_caps.py", "formal/verify.sh",
             "formal/FINAL_REVIEW.md", "CLAUDE.md", "docs/README.md", "docs/history/session-log.md",
             f"docs/evidence/board-import-idmap-{DATE}.md", f"docs/evidence/board-import-check-{DATE}.md"]
    h = commit(paths, f"""CE-167: the board moves to the record engine; scripts/task.py retires from the gate

The task.py tree at 4826a01 becomes engine records in tasks/, one per item: TK<n> keeps its number as
TK-<n>, ASK-1..3 stay question records, and every other series (P, R6, ZT, SD, ...) takes TK-186 and up
by created date; each old id is the record's alias, so `task show TK185` / `P6` / `R6-1` resolve. Bodies
are byte for byte; task.py's created/moved/updated/closed values keep their own `taskpy_*` keys where
the engine's own differ in form. Map and conservation check: docs/evidence/board-import-*-{DATE}.md
(check_board.py: 303 of 303, nothing lost or invented).

scripts/task.py refuses an engine tree (scripts/task.py::refuse_engine_tree); its live-corpus tests
rebuild the corpus at 4826a01 from git. verify.sh step 4g (task.py lint) is retired: the tree's lint
is `context-engine lint`, the gate's last step (CLAUDE.md § Gate). handoff_lint's tree readers take
`aliases:` and skip `state: closed` records. CLAUDE.md's start-of-session rules point at the engine;
its byte cap is raised 32500 -> {cap} for the new rules ({size} B). The pre-engine session ledger is FROZEN.

Sabotage: check_board.py on a corrupted copy ({', '.join(reds)}) -> FAIL each time
Sabotage: handoff_lint._aliases returns [] -> test_an_alias_is_a_known_tree_id red ({code_reds[0]})
Sabotage: handoff_lint._closed_record returns False -> test_a_closed_engine_record_is_not_open red ({code_reds[1]})
Sabotage: refuse_engine_tree a no-op -> test_an_engine_tree_is_refused_before_anything_is_read red ({code_reds[2]})
Sabotage: live_copy back on the live tasks/ -> test_sabotage_live_min_parsed_floor red ({code_reds[3]})

{TRAILER}""", engine=True)
    say(f"C PASS: {h}; conservation PASS (5/5 checker sabotage FAIL); 4/4 code sabotage red; {tail}; handoff_lint clean; lint red only on the old HANDOFF")


# -- step D: HANDOFF ---------------------------------------------------------------------------------------
def new_handoff():
    return (
        "# HANDOFF — the one-hop note\n\n"
        "LIVING. What is true now, the next session's first steps, and facts not derivable from the code.\n"
        "**The board is the record engine's** (`context-engine task list`; adopted 2026-11-03, context-engine\n"
        "CE-167), and this note keeps no copy of it. Formal execution state is in\n"
        "[`formal/HANDOFF.md`](formal/HANDOFF.md); durable rules and the gate in [`CLAUDE.md`](CLAUDE.md); doc\n"
        "conventions in [`docs/README.md`](docs/README.md). The pre-engine note, with its banner history, is\n"
        "[`docs/archive/HANDOFF.md`](docs/archive/HANDOFF.md).\n\n"
        "**A user-assigned task overrides the ranking.** Do not re-rank at session start: work the task,\n"
        "then re-rank once at the close (`context-engine task promote <id> <pri>`).\n\n"
        "## Facts\n\n"
        "- 0.1.2 is the newest release (tag `v0.1.2` on `b743587`, on PyPI). A tag is a release\n"
        "  (`.github/workflows/publish.yml`): tag 0.1.3 only on the user's word.\n"
        "- Do not mirror a future `[Unreleased]` heading into `userdocs/reference/changelog.md` under that word.\n"
        "- Gate: ask `python scripts/gate_status.py`, never this note. `t2c` includes `tasks/` and this note,\n"
        "  so an engine op on a task or a note edit after the tiles stales them; `context.toml` and\n"
        "  `docs/ledger/` do not.\n\n"
        "## Still owed\n\n"
        "Nothing.\n\n"
        "## Next session\n\n"
        "- `context-engine orient` (the hook prints it), `context-engine session start`, then\n"
        "  `context-engine task show <id>` for what it ranks first.\n"
        "- Formal item? Read [`formal/HANDOFF.md`](formal/HANDOFF.md) first.\n"
        "- End of session: the engine's clean close (`docs/runbooks/procedures.md` § Clean close): the gate\n"
        "  (CLAUDE.md § Gate), `session close`, `banner set`, commit by path.\n")


def stepD():
    ce("doc", "archive", "HANDOFF.md", "--why", "the pre-engine HANDOFF and its banner history, replaced at the context-engine adoption (CE-167)", out="d-archive.txt")
    if not (ROOT / "docs" / "archive" / "HANDOFF.md").exists():
        die(f"archive not at docs/archive/HANDOFF.md: {(LOG / 'd-archive.txt').read_text(encoding='utf-8')}")
    write("HANDOFF.md", new_handoff())
    rc, text = ce("lint", check=False, out="d-lint.txt")
    if rc != 0:
        die(f"lint after D: {text[:600]}")
    zpy("scripts/handoff_lint.py", out="d-handoff-lint.txt")
    keep = (ROOT / "HANDOFF.md").read_bytes()
    (ROOT / "HANDOFF.md").write_bytes(run(["git", "show", f"{BASE}:HANDOFF.md"])[1].encode("utf-8"))
    rc, text = ce("lint", check=False)
    (ROOT / "HANDOFF.md").write_bytes(keep)
    if "G-D4 HANDOFF.md" not in text:
        die("old-HANDOFF sabotage not red")
    h = commit(["HANDOFF.md", "docs/archive"], f"""CE-167: archive the pre-engine HANDOFF; the engine's orientation note

The old HANDOFF.md is archived verbatim at docs/archive/HANDOFF.md (redirect row in docs/archive/README.md),
banner history and all. The new note keeps its durable facts (the 0.1.2 release, tag only on the user's
word, the changelog rule, where the gate's truth is) and points at the engine for the board; the engine's
banner is written at the first clean close.

Sabotage: the old HANDOFF.md put back -> lint G-D4 red; restored green.

{TRAILER}""", engine=True)
    say(f"D PASS: {h}; lint clean; handoff_lint clean; old-HANDOFF sabotage red")


# -- step E: decisions -----------------------------------------------------------------------------------------
DLOG = "docs/architecture/decision-log.md"


def normalise_decisions():
    """docs/architecture/decision-log.md -> one `### DEC-n -- <section title> *(actor, date)*` entry per `##`
    section, its lines verbatim. The title is the heading's text; the actor is `owner` only where the heading
    itself says it records a user decision, else `unrecorded` (DEC-57: never guessed); the date is the one in
    the heading, else the date of the commit that wrote the heading line (git blame at BASE)."""
    src = run(["git", "show", f"{BASE}:{DLOG}"])[1].replace("\r\n", "\n")
    lines = src.split("\n")
    heads = [i for i, ln in enumerate(lines) if ln.startswith("## ")]
    out = ["# Decision log (normalised for the import)", "", "## Entries", ""]
    meta = []
    for k, i in enumerate(heads):
        j = heads[k + 1] if k + 1 < len(heads) else len(lines)
        title = lines[i][3:].strip()
        blame = run(["git", "blame", "--porcelain", "-L", f"{i + 1},{i + 1}", BASE, "--", DLOG])[1]
        when = dt.datetime.fromtimestamp(int(re.search(r"^author-time (\d+)$", blame, re.M).group(1))).date().isoformat()
        said = re.search(r"\b(\d{4}-\d{2}-\d{2})[a-z]?\b", title)
        user = re.search(r"\buser decisions?\b", title)
        actor = "owner" if user else "unrecorded"
        why = ("the heading says it records a user decision" if user else "the log names no one")
        date = said.group(1) if said else when
        how = "the date in the heading" if said else "the date of the commit that wrote the heading (git blame)"
        out.append(f"### DEC-{k + 1} -- {title} *({actor}, {why}; {how}, {date})*")
        body = lines[i + 1:j]
        while body and not body[-1].strip():
            body.pop()
        out += body + [""]
        meta.append((k + 1, title, actor, date, i + 1))
    return "\n".join(out), meta, lines[:heads[0]]


def stepE():
    norm, meta, preamble = normalise_decisions()
    copy = f"docs/evidence/decision-log-normalised-{DATE}.md"
    write(copy, norm.replace("# Decision log (normalised for the import)\n",
                             f"# Decision log (normalised for the import)\n\nFROZEN {DATE} (session {session_key()}): the copy of "
                             f"`{DLOG}` at `{BASE[:7]}` that the import read (context-engine CE-167), one entry per `##` section; never edited.\n", 1))
    ce("decision", "import", copy, "--dry-run", out="e-dry.txt")
    dry = (LOG / "e-dry.txt").read_text(encoding="utf-8")
    if f"would import {len(meta)} entries" not in dry:
        die(f"dry run: {dry[:400]}")
    idmap = dry.split("Save everything below this line as the id map's evidence doc, then import:", 1)[1].lstrip("\n")
    write(f"docs/evidence/decision-import-idmap-{DATE}.md", idmap)
    ce("decision", "import", copy, out="e-import.txt")
    rc, text = run([env_py(), TOOLS / "check_decisions.py", ROOT, BASE, DLOG, "--report", LOG / "e-check.txt"], check=False, env={"PYTHONPATH": ""})
    if rc != 0:
        die(f"decision conservation: {text[-800:]}")
    reds = []
    for name, how in (("line dropped", "drop"), ("line changed", "change"), ("record invented", "extra"), ("title changed", "title")):
        d = Path(tempfile.mkdtemp(prefix="ce167-dec-"))
        for p in (ROOT / "docs" / "decisions").glob("DEC-*.md"):
            shutil.copy2(p, d / p.name)
        rc2, t2 = run([env_py(), TOOLS / "check_decisions.py", ROOT, BASE, DLOG, "--decisions", d, "--sabotage", how], check=False, env={"PYTHONPATH": ""})
        shutil.rmtree(d, ignore_errors=True)
        if rc2 == 0 or "FAIL" not in t2:
            die(f"check_decisions.py green under sabotage ({name})")
        reds.append(name)
    write(f"docs/evidence/decision-import-check-{DATE}.md",
          f"# Decision import: the conservation check ({DATE})\n\n"
          f"FROZEN {DATE} (session {session_key()}): the check the context-engine CE-167 import script ran on the import;\n"
          "never edited. `check_decisions.py` reads the log from git and each record with the engine's parser.\n\n"
          "```text\n" + (LOG / "e-check.txt").read_text(encoding="utf-8") + "```\n\n"
          f"Sabotaged before it was believed, each FAIL: {', '.join(reds)}.\n\n"
          f"check_decisions.py sha256 {sha256(TOOLS / 'check_decisions.py')}.\n")
    rc, text = ce("doc", "freeze", DLOG, "--note", "each ## section is imported as a decision record under docs/decisions/ (context-engine CE-167); never appended to again", check=False, out="e-freeze.txt")
    if rc != 0:
        say(f"note: doc freeze refused ({text.strip().splitlines()[0][:200]}); FROZEN line by hand (manual-mode)")
        edit(DLOG, "# Decision log\n\n", f"# Decision log\n\nFROZEN {DATE} (session {session_key()}): each `##` section below is imported as a decision record\n(`DEC-1`..`DEC-{len(meta)}`, docs/decisions/; context-engine CE-167); never appended to again. New decisions are\nengine records (`context-engine record new decision`).\n\n")
    rc, text = ce("lint", check=False, out="e-lint.txt")
    if rc != 0:
        die(f"lint after E: {text[:600]}")
    zpy("scripts/handoff_lint.py", out="e-handoff-lint.txt")
    owner = [f"DEC-{n}" for n, _, a, _, _ in meta if a == "owner"]
    h = commit(["docs/decisions", DLOG, "docs/evidence"], f"""CE-167: docs/architecture/decision-log.md imported as DEC-1..DEC-{len(meta)}, one record per section

The log has no ids, dates or actors per entry, so the normalised copy the import read
(docs/evidence/decision-log-normalised-{DATE}.md, FROZEN) gives each ## section one entry: its heading is
the title, its lines the body, verbatim. Actor `owner` only where the heading itself says it records a user
decision ({', '.join(owner) or 'none'}), else `unrecorded` (never guessed); the date is the heading's,
else the commit that wrote the heading (git blame). Every record is BUILT, as the importer sets it; the
log is FROZEN in place with a pointer line (CLAUDE.md and code cite its section titles).
check_decisions.py: every line of every section is in its record, in order; nothing invented.

Sabotage: check_decisions.py on a corrupted copy ({', '.join(reds)}) -> FAIL each time

{TRAILER}""", engine=True)
    say(f"E PASS: {h}; {len(meta)} records ({len(owner)} owner); conservation PASS; 4/4 checker sabotage FAIL; lint clean")



# -- step F: the first clean close and the first banner (before the gate: zanzibar's records-first rule) --------
BANNER = (
    "- The record engine (context-engine @ {pin}) is adopted on branch `ce-cutover` (off `4826a01`): the board,\n"
    "  the decisions and the session ledger go through `context-engine`. Not merged, not pushed, no tag.\n"
    "- Board: each task.py record is an engine record (`TK185` is `TK-185`; P, R6, ZT and the rest took\n"
    "  `TK-186` up; old ids are aliases). NOW: TK-185, the decided 0.1.3 batch; tag 0.1.3 only on the user's word.\n"
    "- Owed to the owner: the call on merging `ce-cutover`, the go to push (the gate first, then a CI watcher),\n"
    "  and the charter and criteria (templates unfilled).\n")


def stepF(pin):
    tail = (LOG / "c-tests.txt").read_text(encoding="utf-8").strip().splitlines()[-1]
    m = re.search(r"(\d+) passed", tail)
    if not m:
        die(f"no pass count in c-tests.txt: {tail}")
    ce("session", "close",
       "--rows", "TK-1..TK-300, ASK-1..ASK-3 (imported from task.py); DEC-1..DEC-9 (imported)",
       "--summary", f"context-engine adopted on branch ce-cutover (engine {pin[:7]}): kit, CLAUDE.md, context.toml; nothing pushed, merged or tagged",
       "--summary", "the task.py board is engine records in tasks/ (TK185 is TK-185; other series TK-186..TK-300; ASK-1..3 kept); old ids are aliases; conservation PASS",
       "--summary", "scripts/task.py retired from the gate (verify.sh 4g); it refuses an engine tree; handoff_lint reads the engine's records",
       "--summary", "docs/architecture/decision-log.md imported as DEC-1..DEC-9, one per section (conservation PASS), FROZEN in place; the old session ledger FROZEN",
       "--summary", "HANDOFF archived to docs/archive/HANDOFF.md; the new note is the engine's shape",
       "--summary", "scripts/gate_status.py: context.toml and docs/ledger/ are prose to the tiles' code scope",
       "--guards", f"verify.sh not run at close: it runs on the closed tree next (CLAUDE.md: records first, then the gate); "
                   f"context-engine lint clean; the touched test modules {m.group(1)} passed",
       "--read", "zanzibar CLAUDE.md, HANDOFF.md, docs/README.md, docs/architecture/decision-log.md; context-engine CE-167 surveys",
       "--owed", "the owner's call on merging ce-cutover into master",
       "--owed", "the owner's go to push (the full gate first, then a CI watcher); no tag",
       "--owed", "the charter and criteria with the owner (both still the kit's templates)",
       out="f-close.txt")
    rc, text = ce("banner", "show", out="f-banner-show.txt")
    if "none" not in text:
        die(f"banner show: {text[:200]}")
    (LOG / "banner.md").write_text(BANNER.format(pin=pin[:7]), encoding="utf-8")
    ce("banner", "set", "--seen", "none", "--file", LOG / "banner.md", out="f-banner-set.txt")
    rc, text = ce("lint", check=False, out="f-lint.txt")
    if rc != 0:
        die(f"lint after close: {text[:600]}")
    zpy("scripts/handoff_lint.py", out="f-handoff-lint.txt")
    ce("orient", out="f-orient.txt")
    if git("status", "--porcelain").strip():
        die(f"tree not clean after close: {git('status', '--porcelain')[:300]}")
    say(f"F PASS: closed + banner at {git('log', '-1', '--format=%h').strip()}; lint clean; handoff_lint clean; tree clean")

# -- main -------------------------------------------------------------------------------------------------
def main():
    global ROOT, LOG
    if len(sys.argv) > 1 and sys.argv[1] == "--helper":
        if sys.argv[2] == "create-board":
            return helper_create_board(sys.argv[3], sys.argv[4])
        raise SystemExit(f"unknown helper {sys.argv[2]}")
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--pin", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--steps", default="0,A,env,B,S,C,D,E,F")
    a = ap.parse_args()
    ROOT, LOG = Path(a.repo).resolve(), Path(a.log).resolve()
    LOG.mkdir(parents=True, exist_ok=True)
    say(f"ce167_import.py sha256 {sha256(__file__)[:16]} on {ROOT} (steps {a.steps}, pin {a.pin[:7]})")
    steps = {"0": step0, "A": stepA, "env": lambda: step_env(a.pin), "B": lambda: stepB(a.pin), "S": stepS,
             "C": stepC, "D": stepD, "E": stepE, "F": lambda: stepF(a.pin)}
    try:
        for s in a.steps.split(","):
            steps[s]()
    except Fail:
        return 1
    say(f"DONE at {git('rev-parse', '--short', 'HEAD').strip()}; status {len([x for x in git('status', '--porcelain').split(chr(10)) if x])} lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())

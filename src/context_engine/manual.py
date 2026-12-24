"""The by-hand runbook, one file per operation (CE-325, DEC-446): the file name of an operation, each
file's opening line, and the stitch of the directory into the one `manual-mode.md` a person can read
whole. All but `main` is pure: it reads a directory and returns text. `main` is the module command that
writes a repo's stitched file (CE-337); `tools/stitch_manual_mode.py` also mirrors it into the kit, and
`tests/test_manual_mode.py` keeps the kit's copy in step."""

from __future__ import annotations

import re
import sys
from pathlib import Path

DIR = "docs/runbooks/manual-mode"
STITCHED = "docs/runbooks/manual-mode.md"
SKELETON = "README.md"
COMMON = "common.md"
PREFIX = "context-engine "

# the files that are no one operation's: what every write needs, the sections between operations
SHARED = (
    "common.md", "mcp-missing.md", "write-commit.md", "write-oplog.md", "record-kinds.md", "hashes.md",
    "last-rerank.md", "about-hk.md", "about-doc.md", "about-criterion.md", "about-decision.md", "about-gate.md",
    "lint-g-d.md", "lint-g-w.md", "lint-g-t.md", "lint-g-i.md", "lint-g-v.md", "lint-g-r.md",
)
ABOUT = {"hk": "about-hk.md", "doc": "about-doc.md", "criterion": "about-criterion.md", "decision": "about-decision.md", "gate": "about-gate.md"}
LINT_FAMILIES = ("d", "w", "t", "i", "v", "r")

LINK_LINE = re.compile(r"^- \[[^\]\n]*\]\(([a-z0-9-]+\.md)\)$")
_FENCE = re.compile(r"^[ \t]*(```|~~~)")
_LINK = re.compile(r"\]\((\.\./)?(?![#./])([^)/:\s]+\.md)")


def op_file(op: str) -> str:
    """`context-engine task close` -> `task-close.md`; `context-engine lint` -> `lint.md`."""
    name = op[len(PREFIX):] if op.startswith(PREFIX) else op
    return name.replace(" ", "-") + ".md"


def by_hand(op: str) -> str:
    """The repo-relative path of an operation's by-hand file, for an engine remedy to cite."""
    return f"{DIR}/{op_file(op)}"


def preamble(name: str) -> str:
    """Line 1 of every file but the skeleton: it declares liveness (G-D4) and says what to read first."""
    head = "LIVING. One part of [manual-mode.md](../manual-mode.md), generated from this directory: edit here, never there."
    if name == COMMON:
        return f"{head} Read this file before any operation's file."
    if name.startswith("lint-g-"):
        return f"{head} Read [common.md](common.md) and [lint.md](lint.md) first."
    for group, about in ABOUT.items():
        if name.startswith(f"{group}-") and name != about:
            return f"{head} Read [common.md](common.md) and [{about}]({about}) first."
    return f"{head} Read [common.md](common.md) first."


def _links(text: str) -> str:
    """The links of a part, as seen from the stitched file one directory up: `../X` -> `X`, a bare
    sibling -> `manual-mode/<sibling>`. Fenced code is left as written."""
    out, fenced = [], False
    for line in text.split("\n"):
        if _FENCE.match(line):
            fenced = not fenced
        elif not fenced:
            line = _LINK.sub(lambda m: "](" + ("" if m.group(1) else "manual-mode/") + m.group(2), line)
        out.append(line)
    return "\n".join(out)


def body(name: str, text: str) -> str:
    """A file's text minus its preamble (line 1) and the empty line after it, ending in one newline."""
    lines = text.split("\n")
    if len(lines) < 3 or lines[1] != "":
        raise ValueError(f"{name}: line 1 is the preamble and line 2 is empty")
    return "\n".join(lines[2:]).strip("\n") + "\n"


def stitch(directory: Path) -> str:
    """The one-file runbook: the skeleton with every link line replaced by that file's body."""
    def read(name: str) -> str:
        raw = (directory / name).read_bytes().decode("utf-8")
        if "\r" in raw:
            raise ValueError(f"{name} has a CR: the kit's runbooks are LF")
        return raw

    out, seen = [], set()
    for line in read(SKELETON).split("\n"):
        m = LINK_LINE.match(line)
        if not m:
            out.append(_links(line))
            continue
        name = m.group(1)
        if name in seen:
            raise ValueError(f"{SKELETON} links {name} twice")
        seen.add(name)
        out.append(_links(body(name, read(name))).rstrip("\n"))
    return "\n".join(out).rstrip("\n") + "\n"


def main(argv: list[str]) -> int:
    """Write the stitched runbook of the repo in the current directory from its per-operation files (CE-337)."""
    src, out = Path(DIR), Path(STITCHED)
    if argv:
        print("usage: <engine-python> -m context_engine.manual (no arguments), from the repo's root", file=sys.stderr)
        return 2
    try:
        data = stitch(src).encode("utf-8")
        linked = {m.group(1) for ln in (src / SKELETON).read_text(encoding="utf-8").split("\n") if (m := LINK_LINE.match(ln))}
    except (OSError, ValueError) as e:
        print(f"{STITCHED} left as it was: {e}; run it from the repo's root, and `context-engine init` writes a missing file", file=sys.stderr)
        return 2
    stray = sorted(p.name for p in src.glob("*.md") if p.name != SKELETON and p.name not in linked)
    if stray:
        print(f"{STITCHED} left as it was: {DIR}/{SKELETON} links no {', '.join(stray)}; add a line `- [<title>](<file>)` where it belongs", file=sys.stderr)
        return 2
    if out.is_file() and out.read_bytes() == data:
        print(f"{STITCHED} is already the stitch of {DIR}/")
        return 0
    out.write_bytes(data)
    print(f"wrote {STITCHED} from {DIR}/")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

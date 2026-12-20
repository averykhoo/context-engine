"""Which test files CI's chunk `i` of `n` runs (CE-339, DEC-458).

CI (.github/workflows/gate.yml) splits the gate by test file into `n` chunks that run as parallel
jobs on each OS. Each file is in exactly one chunk and the split is a pure function of the file
names and the weights, so a red chunk is reproduced locally with the same files:

    <interpreter> tools/ci_chunks.py --chunk 2 --of 4        # prints chunk 2's files, space-separated
    context-engine gate run --tests $(<interpreter> tools/ci_chunks.py --chunk 2 --of 4)

The output is one line, spaces between the files and no trailing newline: on Windows a text-mode
newline is `\r\n`, and bash's `$(...)` would keep the `\r` on the last file name.

Weights are in tools/ci_chunk_weights.json (file -> weight). The table is NOT a timing: it holds
file size in bytes plus 100 per collected test (`pytest --collect-only`, parametrized cases
counted), a proxy taken 2026-12-20 because a whole timed run costs an hour on a loaded machine.
A file the table lacks falls back to the same formula (size plus 100 per `def test_`), so a new
test file lands in some chunk with no table edit. Balance is greedy longest-processing-time:
heaviest file first into the lightest chunk, ties to the lowest chunk number. Replace the table
with `pytest --durations` seconds when a CI run has measured them.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS = Path(__file__).with_name("ci_chunk_weights.json")
PER_TEST = 100


def test_files(root: Path = ROOT) -> list[str]:
    """Every tests/test_*.py of `root`, as sorted repo-relative posix paths."""
    return sorted(p.relative_to(root).as_posix() for p in (root / "tests").glob("test_*.py"))


def load_weights(path: Path = WEIGHTS) -> dict[str, int]:
    return json.loads(path.read_text(encoding="utf-8"))


def weight(rel: str, table: dict[str, int], root: Path = ROOT) -> int:
    if rel in table:
        return table[rel]
    text = (root / rel).read_text(encoding="utf-8")
    return len(text.encode("utf-8")) + PER_TEST * text.count("def test_")


def chunks(n: int, files: list[str] | None = None, table: dict[str, int] | None = None, root: Path = ROOT) -> list[list[str]]:
    """`n` lists of files, every file in exactly one, each list sorted; deterministic."""
    if n < 1:
        raise ValueError(f"--of must be at least 1, got {n}")
    files = test_files(root) if files is None else files
    table = load_weights() if table is None else table
    weights = {f: weight(f, table, root) for f in files}
    bins: list[list[str]] = [[] for _ in range(n)]
    loads = [0] * n
    for f in sorted(files, key=lambda f: (-weights[f], f)):
        i = min(range(n), key=lambda k: (loads[k], k))
        bins[i].append(f)
        loads[i] += weights[f]
    return [sorted(b) for b in bins]


def chunk(i: int, n: int, **kw) -> list[str]:
    if not 1 <= i <= n:
        raise ValueError(f"--chunk must be 1..{n}, got {i}")
    return chunks(n, **kw)[i - 1]


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--of", type=int, required=True, metavar="N", help="the number of chunks")
    ap.add_argument("--chunk", type=int, metavar="I", help="print chunk I's files (1-based)")
    ap.add_argument("--summary", action="store_true", help="print every chunk's weight and files, for people")
    a = ap.parse_args(argv)
    try:
        if a.summary:
            table = load_weights()
            for k, files in enumerate(chunks(a.of), 1):
                print(f"chunk {k}/{a.of}: weight {sum(weight(f, table) for f in files)}, {len(files)} files: {' '.join(files)}")
            return 0
        if a.chunk is None:
            ap.error("give --chunk I or --summary")
        files = chunk(a.chunk, a.of)
    except ValueError as e:
        print(f"ci_chunks: {e}", file=sys.stderr)
        return 2
    if not files:  # pytest with no files would run the whole suite
        print(f"ci_chunks: chunk {a.chunk} of {a.of} holds no test file (--of exceeds the files)", file=sys.stderr)
        return 2
    sys.stdout.write(" ".join(files))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Stitch docs/runbooks/manual-mode/ (one file per operation, CE-325) into docs/runbooks/manual-mode.md,
then mirror the directory and the stitched file into the kit (src/context_engine/kit/docs/runbooks/).
The per-operation files are the source; the stitched file and the kit copies are derived.

Usage: <interpreter> tools/stitch_manual_mode.py [--check]
--check writes nothing and exits 1 on any difference. Reads no session key."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from context_engine import manual  # noqa: E402

KIT = ROOT / "src" / "context_engine" / "kit"


def main(argv: list[str]) -> int:
    check = "--check" in argv
    src = ROOT / manual.DIR
    stitched = manual.stitch(src).encode("utf-8")
    wanted: dict[Path, bytes] = {ROOT / manual.STITCHED: stitched, KIT / manual.STITCHED: stitched}
    for p in sorted(src.glob("*.md")):
        wanted[KIT / manual.DIR / p.name] = p.read_bytes()
    stale = [p for p, data in wanted.items() if not p.is_file() or p.read_bytes() != data]
    extra = [p for p in sorted((KIT / manual.DIR).glob("*.md")) if p not in wanted] if (KIT / manual.DIR).is_dir() else []
    for p in stale:
        print(f"{'differs' if p.is_file() else 'missing'}: {p.relative_to(ROOT).as_posix()}")
    for p in extra:
        print(f"extra: {p.relative_to(ROOT).as_posix()}")
    if check:
        return 1 if stale or extra else 0
    for p in stale:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(wanted[p])
    for p in extra:
        p.unlink()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

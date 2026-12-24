"""Delete origin's ``ci/`` branches whose head is on origin's main (.github/workflows/ci-cleanup.yml; CE-365, DEC-481).

A branch is deleted only at the head that was checked, so one that moves meanwhile is kept; one that vanished meanwhile is
fine. Exits 1 when a branch that should go is still there at that head. A branch name is any bytes but control characters:
it is decoded with ``surrogateescape``, so it goes back to git unchanged, and printed in ASCII.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "refs/heads/ci/"


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, encoding="utf-8", errors="surrogateescape", check=True).stdout


def _say(text: str) -> None:
    print(text.encode("ascii", "backslashreplace").decode())


def ci_branches(root: Path) -> dict[str, str]:
    """Full ref name -> head, for ``ci/`` only: ls-remote matches a pattern at any depth, so the prefix is checked here."""
    heads = (line.split("\t", 1) for line in _git(root, "ls-remote", "--heads", "origin").split("\n")[:-1])
    return {ref: sha for sha, ref in heads if ref.startswith(PREFIX)}


def delete(root: Path, ref: str, sha: str) -> bool:
    """Delete ``ref`` if it is still at ``sha``; False when it is still there at ``sha`` afterwards."""
    p = subprocess.run(["git", "push", f"--force-with-lease={ref}:{sha}", "origin", f":{ref}"],
                       cwd=root, capture_output=True, encoding="utf-8", errors="surrogateescape")
    if p.returncode == 0:
        _say(f"deleted {ref} ({sha})")
        return True
    if ci_branches(root).get(ref) != sha:
        _say(f"skipped {ref}: it vanished or moved")
        return True
    _say(f"could not delete {ref}: {p.stderr.strip()}")
    return False


def main(root: Path = ROOT) -> int:
    branches = ci_branches(root)
    _git(root, "fetch", "--quiet", "origin", "refs/heads/main")
    on_main = set(_git(root, "rev-list", "FETCH_HEAD").split())
    done = [delete(root, ref, sha) for ref, sha in branches.items() if sha in on_main]
    print(f"{len(branches)} ci/ branch(es), {len(done)} on main")
    return 0 if all(done) else 1


if __name__ == "__main__":
    sys.exit(main())

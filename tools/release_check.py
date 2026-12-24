"""Every check of the release workflow, before its approval step (.github/workflows/release.yml; CE-365, DEC-481).

Reads VERSION, SHA, GITHUB_REF, GITHUB_REPOSITORY and GITHUB_TOKEN from the environment. Exits 0 when the commit may be
tagged ``v<VERSION>``, 1 with one ``refused:`` line otherwise. It writes nothing, and reads the commit, never runs it.
"""
import json
import os
import re
import subprocess
import sys
import tomllib
from dataclasses import replace
from pathlib import Path

from context_engine import ci

ROOT = Path(__file__).resolve().parents[1]
ENVIRONMENT = "release"
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:(?:a|b|rc)[0-9]+)?")  # no .dev: a development version is not released
SHA = re.compile(r"[0-9a-f]{40}")


class Refused(Exception):
    pass


def _git(root: Path, *args: str) -> str:
    p = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        raise Refused(f"git {args[0]} failed: {p.stderr.strip()}")
    return p.stdout


def check_commit(root: Path, version: str, sha: str) -> None:
    """The commit is on origin's main, carries this version, and origin has no such tag."""
    _git(root, "fetch", "--quiet", "origin", "refs/heads/main")
    if sha not in _git(root, "rev-list", "FETCH_HEAD").split():
        raise Refused(f"{sha} is not a commit on main")
    found = tomllib.loads(_git(root, "show", f"{sha}:pyproject.toml"))["project"]["version"]
    if found != version:
        raise Refused(f"pyproject.toml at {sha} says version {found}, not {version}")
    if _git(root, "ls-remote", "origin", f"refs/tags/v{version}").strip():
        raise Refused(f"tag v{version} already exists, and a pushed tag is never moved")


def check_ci(root: Path, repo: str, sha: str) -> None:
    """The workflow `[gate.ci]` names is green on exactly this commit."""
    gate = tomllib.loads((root / "context.toml").read_text(encoding="utf-8"))["gate"]
    seen = ci.verdict(root, replace(ci.from_dict(gate["ci"]), repo=repo), sha)
    if seen.state != ci.GREEN:
        raise Refused(f"CI is {seen.state} on {sha}: {seen.detail} {seen.url}".rstrip())


def check_environment(repo: str) -> None:
    """The approval step's environment exists and has a required reviewer; GitHub would create a missing one unprotected."""
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "context-engine"}
    if token := ci._token():
        headers["Authorization"] = f"Bearer {token}"
    try:
        status, _, body = ci._get(f"{ci.API}/repos/{repo}/environments/{ENVIRONMENT}", headers)
    except OSError as exc:
        raise Refused(f"environment {ENVIRONMENT!r} could not be read ({type(exc).__name__})") from None
    if status != 200:
        raise Refused(f"environment {ENVIRONMENT!r} could not be read (HTTP {status}): the owner creates it with a required reviewer first")
    rules = json.loads(body).get("protection_rules") or []
    if not any(r.get("type") == "required_reviewers" and r.get("reviewers") for r in rules):
        raise Refused(f"environment {ENVIRONMENT!r} has no required reviewer: the owner adds one first")


def main(root: Path = ROOT, env=os.environ) -> int:
    version, sha, repo = env.get("VERSION", ""), env.get("SHA", ""), env.get("GITHUB_REPOSITORY", "")
    try:
        if env.get("GITHUB_REF") != "refs/heads/main":
            raise Refused("start the workflow from main")
        if not VERSION.fullmatch(version):
            raise Refused(f"version {version!r} is not N.N.N, optionally followed by aN, bN or rcN")
        if not SHA.fullmatch(sha):
            raise Refused(f"commit {sha!r} is not a full 40-character lower-case hash")
        check_commit(root, version, sha)
        check_ci(root, repo, sha)
        check_environment(repo)
    except Refused as exc:
        print(f"refused: {exc}")
        return 1
    print(f"ok: {sha} may be tagged v{version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

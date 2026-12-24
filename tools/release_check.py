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
from pathlib import Path

from context_engine import ci

ROOT = Path(__file__).resolve().parents[1]
ENVIRONMENT = "release"
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:(?:a|b|rc)[0-9]+)?")  # no .dev: a development version is not released
SHA = re.compile(r"[0-9a-f]{40}")
EVENTS = ("push", "workflow_dispatch")  # a pull request's run may use a workflow file that is not this commit's own


class Refused(Exception):
    pass


def _git(root: Path, *args: str) -> str:
    p = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        raise Refused(f"git {args[0]} failed: {p.stderr.strip()}")
    return p.stdout


def check_commit(root: Path, version: str, sha: str) -> None:
    """The commit is on origin's main with this version and main's workflow files, and origin has no such tag."""
    _git(root, "fetch", "--quiet", "origin", "refs/heads/main")
    if sha not in _git(root, "rev-list", "FETCH_HEAD").split():
        raise Refused(f"{sha} is not a commit on main")
    found = tomllib.loads(_git(root, "show", f"{sha}:pyproject.toml"))["project"]["version"]
    if found != version:
        raise Refused(f"pyproject.toml at {sha} says version {found}, not {version}")
    if _git(root, "ls-remote", "origin", f"refs/tags/v{version}").strip():
        raise Refused(f"tag v{version} already exists, and a pushed tag is never moved")
    if changed := _git(root, "diff", "--name-only", sha, "FETCH_HEAD", "--", ".github/workflows").split("\n")[:-1]:
        raise Refused(f"main's tip has other workflow files than {sha} ({', '.join(changed)}), and GitHub is reported, not proven, "
                      "to refuse a tag from a workflow's token then; tag by hand where a tag can be pushed: "
                      f"git tag v{version} {sha} && git push origin v{version}")


def _read(what: str, path: str) -> dict:
    """GitHub's answer to one GET; anything but a 200 with JSON is refused, never taken for an answer."""
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "context-engine"}
    if token := ci._token():
        headers["Authorization"] = f"Bearer {token}"
    try:
        status, _, body = ci._get(f"{ci.API}/repos/{path}", headers)
        if status != 200:
            raise Refused(f"{what} could not be read (HTTP {status})")
        return json.loads(body)
    except (OSError, ValueError) as exc:
        raise Refused(f"{what} could not be read ({type(exc).__name__})") from None


def check_ci(root: Path, repo: str, sha: str) -> None:
    """The newest run on exactly this commit of the workflow `[gate.ci]` names, among those `EVENTS` started, is green."""
    gate = tomllib.loads((root / "context.toml").read_text(encoding="utf-8"))["gate"]
    runs = _read("CI", f"{repo}/actions/runs?head_sha={sha}&per_page=100")["workflow_runs"]
    seen = ci._pick([r for r in runs if r.get("event") in EVENTS], sha, ci.from_dict(gate["ci"]), repo)
    if seen.state != ci.GREEN:
        raise Refused(f"CI is {seen.state} on {sha}: {seen.detail} {seen.url}".rstrip())


def check_environment(repo: str) -> None:
    """The approval step's environment exists and has a required reviewer; GitHub would create a missing one unprotected."""
    what = f"environment {ENVIRONMENT!r}, which the owner creates with a required reviewer first,"
    rules = _read(what, f"{repo}/environments/{ENVIRONMENT}").get("protection_rules") or []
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

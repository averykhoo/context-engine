"""CI as the whole gate: read a workflow's run on a commit (CE-339, DEC-458, DEC-464).

``[gate.ci]`` in ``context.toml`` names the workflow that is this repo's whole gate. ``verdict`` asks the
GitHub Actions API for the runs of one commit and answers ``green``, ``red``, ``running``, ``absent`` or
``unknown``.

**What counts as green.** Only a completed run with conclusion ``success``, of exactly the declared
workflow (its ``path``), on exactly the commit asked for (``head_sha`` equal, never a prefix), from this repo
(``head_repository``, not a fork), started by a push or by hand (``EVENTS``), and only when it is the **newest** such run (``created_at``, then
``run_attempt``, then ``id``): a failed re-run after a success is red, a green re-run after a failure is
green. A run still going is ``running``; any other conclusion (failure, cancelled, timed_out, skipped,
neutral, ...) is ``red``; no run is ``absent``, and only another event's run is ``absent``, never red. Another workflow's green run (pages) never counts.

**Offline is unknown, never green.** A network error, a timeout (10 s), an HTTP error, a rate limit or a
body that is not JSON is ``unknown`` with a one-line reason.

**Auth, never printed.** The first call is unauthenticated. Only after a 401, 403, 404 or 429 is it retried
once with a token: ``GH_TOKEN``, then ``GITHUB_TOKEN``, then ``git credential fill`` (never interactive,
15 s). The token goes only in the ``Authorization`` header; it is in no reply, detail, exception text or log.

**Not checked:** a workflow edited on that very commit is judged by the edited workflow (CI runs the commit's
own file); that the workflow runs the whole suite, or that a ``workflow_dispatch`` run checks out the commit.

Seams for tests (module attributes, never stdlib ones): ``API``, ``_get``, ``_token``.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

from .errors import Refusal

API = "https://api.github.com"
TIMEOUT = 10
CLOSE_WAIT = 5  # the most seconds a session close waits for CI's answer (CE-392)
CI_KEYS = ("workflow", "repo", "remote", "provider")
WORKFLOWS = ".github/workflows/"
GREEN, RED, RUNNING, ABSENT, UNKNOWN = "green", "red", "running", "absent", "unknown"
AUTH_FAILED = (401, 403, 404, 429)
# a pull request's run tests the merge commit, not the hash asked for (CE-369)
EVENTS = ("push", "workflow_dispatch")


@dataclass(frozen=True)
class CI:
    """``[gate.ci]``: the workflow that is the repo's whole gate."""

    workflow: str
    repo: str = ""  # owner/name; '' reads it from the remote's URL
    remote: str = "origin"
    provider: str = "github"


class Verdict(NamedTuple):
    state: str
    run_id: str = ""
    url: str = ""
    detail: str = ""


def from_dict(raw: object) -> CI:
    """Parse ``[gate.ci]``, refusing an unknown key, a wrong type, or a workflow path outside ``.github/workflows/``."""
    if not isinstance(raw, dict):
        raise Refusal(f"[gate] `ci` is {type(raw).__name__}, not a table", 'declare it as [gate.ci] with `workflow = ".github/workflows/gate.yml"`')
    extra = sorted(set(raw) - set(CI_KEYS))
    if extra:
        raise Refusal(f"[gate.ci] has unknown key {extra[0]!r}", f"use only {', '.join(CI_KEYS)}")
    for key in CI_KEYS:
        if not isinstance(raw.get(key, ""), str):
            raise Refusal(f"[gate.ci] `{key}` is {type(raw[key]).__name__}, not str", "give a string")
    wf = raw.get("workflow", "")
    if not wf or not wf.startswith(WORKFLOWS) or "\\" in wf or ".." in wf.split("/") or "/" in wf[len(WORKFLOWS):]:
        raise Refusal(f"[gate.ci] `workflow` is {wf!r}", f'name the workflow file under {WORKFLOWS}, e.g. workflow = "{WORKFLOWS}gate.yml"')
    repo = raw.get("repo", "")
    if repo and not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise Refusal(f"[gate.ci] `repo` is {repo!r}", "write it as owner/name, e.g. repo = \"averykhoo/context-engine\"")
    provider = raw.get("provider", "github") or "github"
    if provider != "github":
        raise Refusal(f"[gate.ci] `provider` is {provider!r}", 'only "github" is read (a GitHub Actions workflow); drop the key')
    remote = raw.get("remote", "") or "origin"
    return CI(wf, repo, remote, provider)


_URLS = (
    re.compile(r"^https?://(?:[^/@]+@)?github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$"),
    re.compile(r"^git@github\.com:([^/]+)/([^/]+?)(?:\.git)?/?$"),
    re.compile(r"^ssh://(?:[^/@]+@)?github\.com(?::\d+)?/([^/]+)/([^/]+?)(?:\.git)?/?$"),
)


def repo_of(root: Path, ci: CI) -> str:
    """``owner/name`` of the repo whose runs are read: ``[gate.ci] repo``, else the URL of its remote."""
    if ci.repo:
        return ci.repo
    try:
        p = subprocess.run(["git", "-C", str(root), "remote", "get-url", ci.remote], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
        url = p.stdout.strip() if p.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        url = ""
    for pat in _URLS:
        m = pat.match(url)
        if m:
            return f"{m.group(1)}/{m.group(2)}"
    raise Refusal(f"[gate.ci] cannot read a GitHub repo from remote {ci.remote!r}", 'set [gate.ci] `repo = "owner/name"` (or point `remote` at a github.com remote)')


def _get(url: str, headers: dict[str, str]) -> tuple[int, dict[str, str], bytes]:
    """One GET: ``(status, lower-cased headers, body)``; a network failure raises ``OSError``."""
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:  # noqa: S310 (the URL is built from API)
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as exc:
        return exc.code, {k.lower(): v for k, v in exc.headers.items()}, exc.read()


def _token() -> str | None:
    """A GitHub token, or None: ``GH_TOKEN``, ``GITHUB_TOKEN``, then the credential helper. Never printed."""
    for name in ("GH_TOKEN", "GITHUB_TOKEN"):
        if os.environ.get(name):
            return os.environ[name]
    return _credential()


def _credential() -> str | None:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}
    try:
        p = subprocess.run(["git", "-c", "credential.interactive=false", "credential", "fill"], input="protocol=https\nhost=github.com\n\n",
                           capture_output=True, text=True, timeout=15, env=env)
    except (OSError, subprocess.SubprocessError):
        return None
    if p.returncode != 0:
        return None
    for line in p.stdout.splitlines():
        if line.startswith("password="):
            return line[len("password="):] or None
    return None


def _newest(runs: list[dict]) -> dict:
    return max(runs, key=lambda r: (str(r.get("created_at") or ""), int(r.get("run_attempt") or 0), int(r.get("id") or 0)))


def _pick(runs: list[dict], sha: str, ci: CI, repo: str) -> Verdict:
    """The verdict of ``runs`` (an API answer's ``workflow_runs``) for ``sha``: the newest run of the declared
    workflow on exactly that commit, from this repo, started by one of ``EVENTS``, decides."""
    mine = [r for r in runs if isinstance(r, dict) and r.get("head_sha") == sha and str(r.get("path") or "").split("@")[0] == ci.workflow
            and ((r.get("head_repository") or {}).get("full_name") or "").lower() == repo.lower()]
    counted = [r for r in mine if r.get("event") in EVENTS]
    if not counted:
        detail = f"no run of {ci.workflow} on that commit"
        if mine:
            seen = ", ".join(sorted({f"`{r.get('event')}`" for r in mine}))
            detail += f" but by {seen}, which does not count (only {', '.join(EVENTS)} do)"
        return Verdict(ABSENT, detail=detail)
    r = _newest(counted)
    rid, url = str(r.get("id") or ""), str(r.get("html_url") or "")
    if r.get("status") != "completed":
        return Verdict(RUNNING, rid, url, f"status {r.get('status')}")
    if r.get("conclusion") == "success":
        return Verdict(GREEN, rid, url)
    return Verdict(RED, rid, url, str(r.get("conclusion")))


def verdict(root: Path, ci: CI, sha: str) -> Verdict:
    """What CI says of commit ``sha`` (the full hash): see the module docstring. Never raises for the network."""
    repo = repo_of(root, ci)
    url = f"{API}/repos/{repo}/actions/runs?head_sha={sha}&per_page=100"
    base = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "context-engine"}
    try:
        status, hdrs, body = _get(url, dict(base))
        if status in AUTH_FAILED:
            tok = _token()
            if tok:
                status, hdrs, body = _get(url, {**base, "Authorization": f"Bearer {tok}"})
    except (OSError, ValueError) as exc:  # URLError, TimeoutError, ConnectionError are OSErrors
        return Verdict(UNKNOWN, detail=f"CI could not be reached ({type(exc).__name__})")
    if status != 200:
        limited = " (rate limited)" if hdrs.get("x-ratelimit-remaining") == "0" or status == 429 else ""
        return Verdict(UNKNOWN, detail=f"CI answered HTTP {status}{limited}")
    try:
        data = json.loads(body)
        runs = data["workflow_runs"]
        if not isinstance(runs, list):
            raise TypeError
    except (ValueError, KeyError, TypeError):
        return Verdict(UNKNOWN, detail="CI's answer was not a list of runs")
    return _pick(runs, sha, ci, repo)


def verdict_within(root: Path, ci: CI, sha: str, seconds: float | None = None) -> Verdict:
    """``verdict`` in at most ``seconds`` (``CLOSE_WAIT``), whatever the network or the credential helper
    does: no answer in time, or anything raised, is ``unknown``, so a close never fails or stalls on it (CE-392)."""
    seconds = CLOSE_WAIT if seconds is None else seconds
    said: list[Verdict] = []

    def ask() -> None:
        try:
            said.append(verdict(root, ci, sha))
        except Refusal as r:
            said.append(Verdict(UNKNOWN, detail=r.message))
        except Exception as exc:
            said.append(Verdict(UNKNOWN, detail=f"CI could not be asked ({type(exc).__name__})"))

    t = threading.Thread(target=ask, daemon=True)
    try:
        t.start()
    except RuntimeError:
        return Verdict(UNKNOWN, detail="CI could not be asked (no thread)")
    t.join(seconds)
    return said[0] if said else Verdict(UNKNOWN, detail=f"CI did not answer in {seconds:g} s")

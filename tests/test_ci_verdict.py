"""CI as the whole gate: the verdict reader (CE-339, DEC-458, DEC-464; `ci.py`). Every case answers from a fake
API; the one real-socket test is in test_gate.py. A test that reaches the network fails (conftest)."""

import json
import threading
import time
import urllib.error

import pytest

from context_engine import ci
from context_engine.errors import Refusal
from context_engine.gate import from_dict as gate_from_dict

SHA = "a" * 40
OTHER = "b" * 40
WF = ".github/workflows/gate.yml"
CFG = ci.CI(WF, repo="o/r")
REAL_TOKEN = ci._token  # taken at import, before the conftest fixture stubs it


def run(rid=1, sha=SHA, path=WF, status="completed", conclusion="success", created="2026-12-22T10:00:00Z", attempt=1, repo="o/r", event="push"):
    return {"id": rid, "head_sha": sha, "path": path, "status": status, "conclusion": conclusion, "created_at": created,
            "run_attempt": attempt, "event": event, "html_url": f"https://github.com/{repo}/actions/runs/{rid}", "head_repository": {"full_name": repo}}


def serve(monkeypatch, runs, status=200, headers=None, body=None):
    """Fake the API: every call returns ``runs`` (whatever the sha asked for); calls are recorded."""
    calls = []

    def get(url, hdrs):
        calls.append((url, dict(hdrs)))
        return status, headers or {}, body if body is not None else json.dumps({"workflow_runs": runs}).encode()

    monkeypatch.setattr(ci, "_get", get)
    return calls


CASES = [
    ("success", [run()], ci.GREEN),
    ("queued", [run(status="queued", conclusion=None)], ci.RUNNING),
    ("in_progress", [run(status="in_progress", conclusion=None)], ci.RUNNING),
    ("running with a stale success field", [run(status="in_progress", conclusion="success")], ci.RUNNING),
    ("failure", [run(conclusion="failure")], ci.RED),
    ("cancelled", [run(conclusion="cancelled")], ci.RED),
    ("timed_out", [run(conclusion="timed_out")], ci.RED),
    ("skipped", [run(conclusion="skipped")], ci.RED),
    ("neutral", [run(conclusion="neutral")], ci.RED),
    ("no conclusion", [run(conclusion=None)], ci.RED),
    ("no runs", [], ci.ABSENT),
    ("another sha's run", [run(sha=OTHER)], ci.ABSENT),
    ("a prefix sha's run", [run(sha=SHA[:12])], ci.ABSENT),
    ("only another workflow", [run(path=".github/workflows/pages.yml")], ci.ABSENT),
    ("a fork's run", [run(repo="x/r")], ci.ABSENT),
    ("older success, newer failure", [run(1, created="2026-12-22T10:00:00Z"), run(2, conclusion="failure", created="2026-12-22T10:05:00Z")], ci.RED),
    ("older failure, newer success", [run(1, conclusion="failure", created="2026-12-22T10:00:00Z"), run(2, created="2026-12-22T10:05:00Z")], ci.GREEN),
    ("a re-run attempt after a failure", [run(1, conclusion="failure", attempt=1), run(1, attempt=2)], ci.GREEN),
    ("a ref-qualified path", [run(path=WF + "@refs/heads/ci/x")], ci.GREEN),
    ("success beside a green pages run and a red other sha", [run(1), run(2, path=".github/workflows/pages.yml"), run(3, sha=OTHER, conclusion="failure")], ci.GREEN),
    ("a red push, a newer green pull request", [run(1, conclusion="failure"), run(2, event="pull_request", created="2026-12-22T10:05:00Z")], ci.RED),
    ("a green push, a newer red pull request", [run(1), run(2, event="pull_request", conclusion="failure", created="2026-12-22T10:05:00Z")], ci.GREEN),
    ("only a green pull request", [run(event="pull_request")], ci.ABSENT),
    ("only a red pull request", [run(event="pull_request", conclusion="failure")], ci.ABSENT),
    ("started by hand", [run(event="workflow_dispatch")], ci.GREEN),
    ("no event", [run(event=None)], ci.ABSENT),
]


@pytest.mark.criterion("AC-272")
@pytest.mark.parametrize("name,runs,want", CASES, ids=[c[0] for c in CASES])
def test_ci_verdict_is_green_only_for_the_newest_completed_success_of_the_workflow_on_the_exact_sha(monkeypatch, tmp_path, name, runs, want):
    calls = serve(monkeypatch, runs)
    v = ci.verdict(tmp_path, CFG, SHA)
    assert v.state == want, (name, v)
    assert f"head_sha={SHA}" in calls[0][0] and "/repos/o/r/actions/runs" in calls[0][0]
    if want == ci.GREEN:
        assert v.run_id and v.url.startswith("https://github.com/o/r/actions/runs/")


@pytest.mark.criterion("AC-272")
def test_a_pull_requests_run_alone_is_no_run_and_says_why(monkeypatch, tmp_path):
    serve(monkeypatch, [run(event="pull_request")])
    detail = ci.verdict(tmp_path, CFG, SHA).detail
    assert "pull_request" in detail and "does not count" in detail, detail
    serve(monkeypatch, [])
    detail = ci.verdict(tmp_path, CFG, SHA).detail
    assert "pull_request" not in detail and "does not count" not in detail, detail


@pytest.mark.criterion("AC-272")
@pytest.mark.parametrize("how", ["urlerror", "timeout", "connection", "403-limit", "500", "not-json", "no-key", "runs-not-list"])
def test_ci_verdict_is_unknown_and_never_green_offline_rate_limited_or_on_bad_json(monkeypatch, tmp_path, how):
    good = json.dumps({"workflow_runs": [run()]}).encode()
    if how in ("urlerror", "timeout", "connection"):
        exc = {"urlerror": urllib.error.URLError("no route"), "timeout": TimeoutError("slow"), "connection": ConnectionResetError("reset")}[how]

        def get(url, hdrs):
            raise exc

        monkeypatch.setattr(ci, "_get", get)
    elif how == "403-limit":
        serve(monkeypatch, [], 403, {"x-ratelimit-remaining": "0"}, good)
    elif how == "500":
        serve(monkeypatch, [], 500, {}, good)
    elif how == "not-json":
        serve(monkeypatch, [], 200, {}, b"<html>")
    elif how == "no-key":
        serve(monkeypatch, [], 200, {}, b"{}")
    else:
        serve(monkeypatch, [], 200, {}, b'{"workflow_runs": 5}')
    v = ci.verdict(tmp_path, CFG, SHA)
    assert v.state == ci.UNKNOWN and v.detail and v.state != ci.GREEN
    if how == "403-limit":
        assert "rate limited" in v.detail


@pytest.mark.criterion("AC-272")
def test_ci_token_is_used_only_after_an_auth_failure_and_never_appears_in_any_output(monkeypatch, tmp_path):
    monkeypatch.setenv("GH_TOKEN", "tok-SECRET")
    monkeypatch.setattr(ci, "_token", REAL_TOKEN)  # the conftest stubs it: the real one reads the variable
    monkeypatch.setattr(ci, "_credential", lambda: None)
    seen = []

    def get(url, hdrs):
        seen.append(dict(hdrs))
        if "Authorization" not in hdrs:
            return 404, {}, b"{}"
        return 200, {}, json.dumps({"workflow_runs": [run()]}).encode()

    monkeypatch.setattr(ci, "_get", get)
    v = ci.verdict(tmp_path, CFG, SHA)
    assert v.state == ci.GREEN and len(seen) == 2
    assert "Authorization" not in seen[0] and seen[1]["Authorization"] == "Bearer tok-SECRET"
    assert "tok-SECRET" not in repr(v) and all("tok-SECRET" not in repr(x) for x in v)
    assert seen[0]["User-Agent"] == "context-engine"

    def failing(url, hdrs):  # the authenticated call fails too: still no token in the answer
        if "Authorization" in hdrs:
            return 401, {"www-authenticate": "Bearer tok-SECRET"}, b"bad credentials tok-SECRET"
        return 403, {}, b"{}"

    monkeypatch.setattr(ci, "_get", failing)
    v = ci.verdict(tmp_path, CFG, SHA)
    assert v.state == ci.UNKNOWN and "tok-SECRET" not in repr(v)


@pytest.mark.criterion("AC-272")
def test_a_clean_unauthenticated_answer_never_looks_for_a_token(monkeypatch, tmp_path):
    def boom():
        raise AssertionError("looked for a token")

    monkeypatch.setattr(ci, "_token", boom)
    serve(monkeypatch, [run()])
    assert ci.verdict(tmp_path, CFG, SHA).state == ci.GREEN


@pytest.mark.criterion("AC-272")
@pytest.mark.parametrize("url,repo", [
    ("https://github.com/o/r", "o/r"),
    ("https://github.com/o/r.git", "o/r"),
    ("https://user@github.com/o/r.git", "o/r"),
    ("git@github.com:o/r.git", "o/r"),
    ("git@github.com:o/r", "o/r"),
    ("ssh://git@github.com/o/r.git", "o/r"),
])
def test_the_ci_repo_is_read_from_the_remote_url_or_refused(tmp_path, url, repo):
    import subprocess

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "remote", "add", "origin", url], check=True)
    assert ci.repo_of(tmp_path, ci.CI(WF)) == repo
    assert ci.repo_of(tmp_path, ci.CI(WF, repo="x/y")) == "x/y"
    subprocess.run(["git", "-C", str(tmp_path), "remote", "set-url", "origin", "https://gitlab.com/o/r.git"], check=True)
    with pytest.raises(Refusal, match=r"\[gate\.ci\] `repo"):
        ci.repo_of(tmp_path, ci.CI(WF))
    with pytest.raises(Refusal, match=r"\[gate\.ci\] `repo"):
        ci.repo_of(tmp_path, ci.CI(WF, remote="nowhere"))


@pytest.mark.criterion("AC-272")
@pytest.mark.parametrize("raw,match", [
    ({"workflow": WF, "x": 1}, "unknown key 'x'"),
    ({"workflow": WF, "provider": "gitlab"}, "provider"),
    ({"workflow": "ci/gate.yml"}, "workflow"),
    ({"workflow": ".github/workflows/../x.yml"}, "workflow"),
    ({"workflow": ".github/workflows/sub/x.yml"}, "workflow"),
    ({}, "workflow"),
    ({"workflow": WF, "repo": "justname"}, "repo"),
    ({"workflow": WF, "remote": 3}, "remote"),
    ("x", "not a table"),
])
def test_gate_ci_tables_parse_and_refuse_bad_ones(raw, match):
    with pytest.raises(Refusal, match=match):
        ci.from_dict(raw)
    good = gate_from_dict({"command": ["x"], "scopes": {"s": {}}, "ci": {"workflow": WF, "repo": "o/r"}})
    assert good.ci == ci.CI(WF, "o/r", "origin", "github")
    assert gate_from_dict({"command": ["x"], "scopes": {"s": {}}}).ci is None
    with pytest.raises(Refusal, match=match):
        gate_from_dict({"command": ["x"], "scopes": {"s": {}}, "ci": raw})


@pytest.mark.criterion("AC-272")
def test_the_conftest_guard_stops_a_test_that_reaches_the_network(tmp_path):
    with pytest.raises(AssertionError, match="reached the network"):
        ci.verdict(tmp_path, CFG, SHA)


@pytest.mark.criterion("AC-329")
def test_a_close_never_waits_long_for_ci_and_never_fails_on_it(monkeypatch, tmp_path):
    """CE-392: a hung network, a helper that raises and a remote that names no repo are all `unknown`."""
    serve(monkeypatch, [run()])
    assert ci.verdict_within(tmp_path, CFG, SHA).state == ci.GREEN
    release = threading.Event()
    monkeypatch.setattr(ci, "_get", lambda url, hdrs: release.wait(20) or (500, {}, b""))
    began = time.monotonic()
    v = ci.verdict_within(tmp_path, CFG, SHA, 0.2)
    took = time.monotonic() - began
    release.set()
    assert v.state == ci.UNKNOWN and "did not answer in 0.2 s" in v.detail and took < 5, (v, took)
    assert 0 < ci.CLOSE_WAIT <= 10

    def broken(url, hdrs):
        raise RuntimeError("a surprise")

    monkeypatch.setattr(ci, "_get", broken)
    assert ci.verdict_within(tmp_path, CFG, SHA) == ci.Verdict(ci.UNKNOWN, detail="CI could not be asked (RuntimeError)")
    v = ci.verdict_within(tmp_path, ci.CI(WF), SHA)
    assert v.state == ci.UNKNOWN and "cannot read a GitHub repo" in v.detail

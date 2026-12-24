import hashlib
import re
import tomllib
from pathlib import Path

import pytest

import context_engine
from context_engine import bootstrap as B

DOCS = Path(__file__).parents[1] / "docs" / "framework"


def test_package_version_matches_pyproject():
    pyproject = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text())
    assert context_engine.__version__ == pyproject["project"]["version"]


def test_the_spec_names_the_framework_version_the_engine_implements():
    # DEC-19/DEC-23: a framework bump moves the engine's major.minor, the contract's pin and the spec's own banner together
    spec = (DOCS / "FRAMEWORK.md").read_text(encoding="utf-8")
    want = ".".join(context_engine.__version__.split(".")[:2])
    assert re.findall(r"\bFramework (\d+\.\d+(?:-beta)?)", spec.split("\n\n", 2)[1]) == [B.framework()], "FRAMEWORK.md's banner names the framework version"
    assert B.framework().removesuffix(B.BETA) == want


def freeze_problem(contract: str, notes: str) -> str:
    """"" when the newest release-notes heading agrees with ``contract``: a beta's says `from`, a
    frozen version's holds the hash of the frozen text (release.md § Freeze a framework version)."""
    version = B.framework(contract)
    heading = next((x for x in notes.splitlines() if x.startswith("## ")), "(none)")
    if version.endswith(B.BETA):
        return "" if heading.startswith(f"## {version}, from ") else f"the newest release notes heading does not say {version} is a beta: {heading}"
    sha = hashlib.sha256(contract.replace("\r\n", "\n").encode("utf-8")).hexdigest()[:12]
    m = re.match(rf"## {re.escape(version)}, frozen \d{{4}}-\d\d-\d\d \(contract sha256 ([0-9a-f]{{12}})\)", heading)
    if m is None:
        return f'the newest release notes heading does not say {version} is frozen: {heading}; write it as "## {version}, frozen <date> (contract sha256 {sha})" (release.md § Freeze a framework version)'
    if m.group(1) == sha:
        return ""
    return f"the contract of frozen framework {version} changed: undo it, or move to the next version as a beta (release.md § Freeze a framework version)"


@pytest.mark.criterion("AC-297")
def test_a_frozen_contract_is_the_text_that_was_frozen():
    contract = (DOCS / "contract.md").read_bytes().decode("utf-8")
    assert freeze_problem(contract, (DOCS / "RELEASE-NOTES.md").read_text(encoding="utf-8")) == ""


def test_the_freeze_check_sees_each_way_it_can_be_wrong():
    beta, frozen = "framework: 0.7-beta\n", "framework: 0.7\n"
    sha = hashlib.sha256(frozen.encode()).hexdigest()[:12]
    notes = f"# Notes\n\n## 0.7, frozen 2027-01-02 (contract sha256 {sha}): x\n"
    assert freeze_problem(beta, "## 0.7-beta, from 2026-12-23: x\n") == ""
    assert freeze_problem(frozen, notes) == "" and freeze_problem(frozen.replace("\n", "\r\n"), notes) == ""
    assert "changed: undo it" in freeze_problem(frozen + "one more rule\n", notes)
    short = f"## 0.7, frozen 2027-01-02 (contract sha256 {sha[:11]}): x\n"
    for bad in ("## 0.7, from 2026-12-23: x\n", "# Notes\n", short):
        said = freeze_problem(frozen, bad)
        assert "does not say 0.7 is frozen" in said and sha in said and "changed" not in said, bad
    assert "is a beta" in freeze_problem(beta, notes)
    assert "is a beta" in freeze_problem(beta, "# Notes\n")

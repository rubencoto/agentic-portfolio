
import sqlite3

import pytest
from jsonschema import ValidationError

from agentic_portfolio.rsi.contracts import checked
from agentic_portfolio.rsi.memory import GateError, ImprovementLoop
from agentic_portfolio.rsi.roles import Architect, Builder, Reviewer


def test_gate_and_results_survive_restart(tmp_path):
    db = tmp_path / "improvement.sqlite"
    original = ImprovementLoop(db)
    first = original.loop_a()
    assert first["evaluation"]["baseline"]["correct"] == 10
    assert first["evaluation"]["candidate"]["correct"] == 15
    assert not first["evaluation"]["would_promote"]
    proposal = original.propose()
    assert original.propose() == proposal
    digest = proposal["digest"]

    restarted = ImprovementLoop(db)
    with pytest.raises(GateError, match="human approval"):
        restarted.apply(digest)
    with pytest.raises(GateError, match="digest"):
        restarted.approve("incorrect", "demo reviewer")
    assert restarted.status()["policy"]["revision"] == 0
    restarted.approve(digest, "demo reviewer")
    assert restarted.propose()["status"] == "approved"
    assert restarted.status()["policy"]["revision"] == 0

    applied = ImprovementLoop(db).apply(digest)
    assert applied["policy"] == {"name": "qualified", "revision": 1}
    with pytest.raises(GateError, match="already been applied"):
        restarted.apply(digest)
    second = restarted.loop_a()
    assert second["evaluation"]["would_promote"]
    assert second["evaluation"]["candidate"]["correct"] == 16
    assert restarted.status()["runs"] == 2


def test_stale_proposal_cannot_be_applied(tmp_path):
    loop = ImprovementLoop(tmp_path / "improvement.sqlite")
    loop.loop_a()
    old = loop.propose()["digest"]
    loop.approve(old, "demo reviewer")
    loop.loop_a()
    newer = loop.propose()["digest"]
    loop.approve(newer, "demo reviewer")
    loop.apply(newer)
    with pytest.raises(GateError, match="stale"):
        loop.apply(old)


def test_tampered_payload_fails_digest_check(tmp_path):
    path = tmp_path / "improvement.sqlite"
    loop = ImprovementLoop(path)
    loop.loop_a()
    digest = loop.propose()["digest"]
    with sqlite3.connect(path) as db:
        db.execute("UPDATE proposals SET payload = '{}'")
    with pytest.raises(GateError, match="digest"):
        loop.approve(digest, "demo reviewer")


@pytest.mark.parametrize("profile", ["unknown", 3])
def test_schema_validation(profile):
    with pytest.raises(ValidationError):
        checked("plan", {"policy": profile, "policy_revision": 0, "objective": "demo"})


def test_reviewer_flags_unknown_rules():
    plan = Architect().plan("qualified", 1)
    candidate = Builder().build(plan)
    candidate["identity"].append("unrecognized")
    assert not Reviewer().review(candidate, plan)["accepted"]


import sqlite3

import pytest

from agentic_portfolio.research.engine import HOLDOUT_SEEDS, TRAIN_SEEDS, ResearchEngine
from agentic_portfolio.research.pareto import Trial, dominates, fronts, select
from agentic_portfolio.research.simulator import Case, Policy, Workload, simulate
from agentic_portfolio.research.statistics import paired_summary


def test_pareto_non_dominance_and_crowding():
    left = Trial(Policy(1), (1.0, 3.0))
    right = Trial(Policy(2), (3.0, 1.0))
    middle = Trial(Policy(3), (2.0, 2.0))
    dominated = Trial(Policy(4), (4.0, 4.0))
    assert dominates(left, dominated)
    assert not dominates(left, middle)
    assert fronts([left, right, middle, dominated]) == [[left, right, middle], [dominated]]
    assert select([left, right, middle, dominated], 2) == [left, right]


def test_queue_drains_after_last_arrival_and_minimizes_urgent_wait():
    sample = Workload(
        (Case(0, 0, False, 2, 5), Case(1, 0, True, 0, 5)),
        (5,),
    )
    assert simulate(Policy(), sample) == (0.5, 0.5, 1.0)
    assert simulate(Policy(urgency=1), sample) == (0.0, 0.5, 0.0)


def test_resume_matches_uninterrupted_search(tmp_path):
    path = tmp_path / "resumed.sqlite"
    resumed = ResearchEngine(path)
    assert resumed.run(11)["evaluated"] == 11
    resumed = ResearchEngine(path)
    assert resumed.run(4)["evaluated"] == 11
    final = resumed.run(25)
    direct = ResearchEngine(tmp_path / "direct.sqlite").run(25)
    assert final == direct
    assert resumed.validate()["evaluated"] == 25
    assert resumed.summary() == final
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(DISTINCT genes) FROM trials").fetchone() == (25,)


def test_config_and_budget_validation(tmp_path):
    path = tmp_path / "research.sqlite"
    engine = ResearchEngine(path)
    assert engine.summary()["evaluated"] == 0
    with pytest.raises(ValueError, match="training evaluation"):
        engine.validate()
    with pytest.raises(ValueError, match="another search configuration"):
        ResearchEngine(path, seed=5)
    with pytest.raises(ValueError, match="evaluation budget"):
        engine.run(0)
    with pytest.raises(ValueError, match="time budget"):
        engine.run(5, seconds=float("nan"))


def test_holdout_seeds_are_disjoint_and_paired_stats_are_reproducible():
    assert not set(HOLDOUT_SEEDS) & set(TRAIN_SEEDS)
    output = paired_summary([2.0, 4.0, 6.0], [1.0, 2.0, 3.0], seed=23)
    assert output == paired_summary([2.0, 4.0, 6.0], [1.0, 2.0, 3.0], seed=23)
    assert output["improvement"] == output["cohen_dz"] == 2.0
    assert output["ci95"][0] > 0
    assert paired_summary([1.0, 1.0], [1.0, 1.0], seed=1)["cohen_dz"] is None

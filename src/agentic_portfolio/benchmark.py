
"""Regenerate the checked-in evidence with isolated temporary state."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .assistant.evaluation import run_evaluation
from .research.engine import ResearchEngine
from .rsi.memory import GateError, ImprovementLoop


def evidence() -> dict:
    with TemporaryDirectory(prefix="portfolio-benchmark-") as directory:
        root = Path(directory)
        loop = ImprovementLoop(root / "improvement.sqlite")
        before = loop.loop_a()
        proposal = loop.propose()
        try:
            loop.apply(proposal["digest"])
        except GateError as error:
            if str(error) != "Explicit human approval is required.":
                raise
            rejected_unapproved = True
        else:
            raise AssertionError("The approval gate allowed an unapproved change.")
        # This is a disposable test database with a synthetic operator approval.
        loop.approve(proposal["digest"], "benchmark operator")
        loop.apply(proposal["digest"])
        after = loop.loop_a()
        engine = ResearchEngine(root / "research.sqlite")
        training = engine.run(96)
        holdout = engine.validate()
    return {
        "assistant": run_evaluation(),
        "rsi": {"before_approval": before["evaluation"], "after_approval": after["evaluation"],
                "unapproved_apply_rejected": rejected_unapproved, "final_policy": after["plan"]["policy"]},
        "research": {"training": training, "holdout": holdout},
    }


def evidence_json() -> str:
    return json.dumps(evidence(), indent=2, sort_keys=True) + "\n"

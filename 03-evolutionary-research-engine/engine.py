
"""Steady-state evolutionary search with atomic SQLite checkpoints."""

from contextlib import closing, contextmanager
from itertools import product
import json
from math import isfinite
from pathlib import Path
from random import Random
import sqlite3
from statistics import fmean
from time import monotonic

from .pareto import Trial, nondominated, select
from .simulator import FIFO, GENE_LIMIT, METRICS, Policy, simulate, workload
from .statistics import paired_summary


TRAIN_SEEDS = tuple(range(100, 108))
HOLDOUT_SEEDS = tuple(range(1000, 1024))
POPULATION_SIZE = 14
GENE_COUNT = len(FIFO.genes())
SPACE_SIZE = (GENE_LIMIT + 1) ** GENE_COUNT
OBJECTIVE_WEIGHTS = (0.45, 0.30, 0.25)
CHECKPOINT_VERSION = 1


def train_score(policy: Policy, samples: tuple) -> Trial:
    results = [simulate(policy, sample) for sample in samples]
    return Trial(policy, tuple(fmean(column) for column in zip(*results, strict=True)))


def next_policy(seed: int, trials: list[Trial], population: list[Trial]) -> Policy:
    if not trials:
        return FIFO
    rng = Random(seed * 1_000_003 + len(trials))
    existing = {trial.policy for trial in trials}
    for _ in range(80):
        if len(trials) < POPULATION_SIZE or rng.random() < 0.12:
            genes = [rng.randint(0, GENE_LIMIT) for _ in range(GENE_COUNT)]
        else:
            first, second = rng.sample(population, 2)
            genes = [rng.choice(pair) for pair in zip(first.policy.genes(), second.policy.genes(), strict=True)]
            locus = rng.randrange(GENE_COUNT)
            alternatives = [value for value in range(GENE_LIMIT + 1) if value != genes[locus]]
            genes[locus] = rng.choice(alternatives)
        policy = Policy(*genes)
        if policy not in existing:
            return policy
    return next(Policy(*genes) for genes in product(range(GENE_LIMIT + 1), repeat=GENE_COUNT)
                if Policy(*genes) not in existing)


def chosen_policy(front: list[Trial], baseline: Trial) -> Trial:
    def preference(trial: Trial) -> tuple:
        score = sum(weight * candidate / (reference or 1)
                    for weight, candidate, reference in zip(
                        OBJECTIVE_WEIGHTS, trial.objectives, baseline.objectives, strict=True
                    ))
        return score, trial.policy
    return min(front, key=preference)


class ResearchEngine:
    def __init__(self, path: Path, seed: int = 57):
        self.path = path
        self.seed = seed
        self.samples = tuple(workload(value) for value in TRAIN_SEEDS)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        config = json.dumps({"version": CHECKPOINT_VERSION, "seed": self.seed,
                             "training": TRAIN_SEEDS, "population_size": POPULATION_SIZE},
                            sort_keys=True)
        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS checkpoint (
                singleton INTEGER PRIMARY KEY CHECK(singleton=1), config TEXT NOT NULL,
                completed INTEGER NOT NULL, population TEXT NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS trials (
                id INTEGER PRIMARY KEY, genes TEXT NOT NULL UNIQUE, objectives TEXT NOT NULL
            )""")
            db.execute("INSERT OR IGNORE INTO checkpoint VALUES (1, ?, 0, '[]')", (config,))
            saved, = db.execute("SELECT config FROM checkpoint WHERE singleton=1").fetchone()
            if saved != config:
                raise ValueError("This database belongs to another search configuration.")

    @contextmanager
    def transaction(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            yield db

    @staticmethod
    def _load(db: sqlite3.Connection) -> tuple[list[Trial], list[Trial]]:
        completed, saved = db.execute("SELECT completed, population FROM checkpoint WHERE singleton=1").fetchone()
        trials = [Trial(Policy(*json.loads(genes)), tuple(json.loads(objectives)))
                  for genes, objectives in db.execute("SELECT genes, objectives FROM trials ORDER BY id")]
        indices = json.loads(saved)
        if completed != len(trials) or len(indices) > POPULATION_SIZE or any(
            index < 0 or index >= completed for index in indices
        ):
            raise ValueError("The search checkpoint and trial memory disagree.")
        return trials, [trials[index] for index in indices]

    def run(self, budget: int, seconds: float | None = None) -> dict:
        if not 1 <= budget <= SPACE_SIZE:
            raise ValueError(f"Use an evaluation budget from 1 to {SPACE_SIZE}.")
        if seconds is not None and (not isfinite(seconds) or seconds <= 0):
            raise ValueError("The time budget must be positive and finite.")
        started = monotonic()
        while seconds is None or monotonic() - started < seconds:
            with self.transaction() as db:
                trials, population = self._load(db)
                if len(trials) >= budget:
                    break
                policy = next_policy(self.seed, trials, population)
                trial = train_score(policy, self.samples)
                index = len(trials)
                indices = {item: idx for idx, item in enumerate([*trials, trial])}
                next_population = select([*population, trial], POPULATION_SIZE)
                db.execute("INSERT INTO trials(id, genes, objectives) VALUES (?,?,?)",
                           (index, json.dumps(policy.genes()), json.dumps(trial.objectives)))
                db.execute("UPDATE checkpoint SET completed=?, population=? WHERE singleton=1",
                           (index + 1, json.dumps([indices[item] for item in next_population])))
        return self.summary()

    def _selection(self) -> tuple[list[Trial], list[Trial], Trial] | None:
        with self.transaction() as db:
            trials, _ = self._load(db)
        if not trials:
            return None
        front = nondominated(trials)
        return trials, front, chosen_policy(front, trials[0])

    def summary(self) -> dict:
        history = self._selection()
        if history is None:
            return {"evaluated": 0, "pareto_size": 0, "selected_policy": None}
        trials, front, chosen = history
        return {
            "evaluated": len(trials),
            "pareto_size": len(front),
            "training_seeds": list(TRAIN_SEEDS),
            "selected_policy": dict(zip(("urgency", "deadline", "small_case", "aging"), chosen.policy.genes(), strict=True)),
            "training_baseline": dict(zip(METRICS, (round(x, 6) for x in trials[0].objectives), strict=True)),
            "training_selected": dict(zip(METRICS, (round(x, 6) for x in chosen.objectives), strict=True)),
            "pareto_front": [
                {"genes": list(trial.policy.genes()), "objectives": [round(x, 6) for x in trial.objectives]}
                for trial in front
            ],
        }

    def validate(self) -> dict:
        history = self._selection()
        if history is None:
            raise ValueError("Complete at least one training evaluation first.")
        trials, _, chosen = history
        samples = tuple(workload(seed) for seed in HOLDOUT_SEEDS)
        before = list(zip(*(simulate(FIFO, sample) for sample in samples), strict=True))
        after = list(zip(*(simulate(chosen.policy, sample) for sample in samples), strict=True))
        return {
            "evaluated": len(trials),
            "selected_genes": list(chosen.policy.genes()),
            "holdout_seeds": list(HOLDOUT_SEEDS),
            "metrics": {metric: paired_summary(list(a), list(b), seed=1337 + j)
                        for j, (metric, a, b) in enumerate(zip(METRICS, before, after, strict=True))},
        }

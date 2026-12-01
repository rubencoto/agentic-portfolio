
"""Nondominated ranking and crowding distance for minimizing multiple objectives."""

from dataclasses import dataclass
from math import inf

from .simulator import Policy


@dataclass(frozen=True)
class Trial:
    policy: Policy
    objectives: tuple[float, ...]


def dominates(left: Trial, right: Trial) -> bool:
    return (
        all(a <= b for a, b in zip(left.objectives, right.objectives, strict=True))
        and any(a < b for a, b in zip(left.objectives, right.objectives, strict=True))
    )


def nondominated(trials: list[Trial]) -> list[Trial]:
    return [trial for trial in trials
            if not any(dominates(other, trial) for other in trials)]


def fronts(trials: list[Trial]) -> list[list[Trial]]:
    ranked = []
    remaining = list(trials)
    while remaining:
        front = nondominated(remaining)
        ranked.append(front)
        front_set = set(front)
        remaining = [trial for trial in remaining if trial not in front_set]
    return ranked


def crowding(front: list[Trial]) -> dict[Trial, float]:
    distance = dict.fromkeys(front, 0.0)
    for objective in range(len(front[0].objectives)):
        ordered = sorted(front, key=lambda trial: (trial.objectives[objective], trial.policy))
        low, high = (trial.objectives[objective] for trial in (ordered[0], ordered[-1]))
        if high == low:
            continue
        distance[ordered[0]] = distance[ordered[-1]] = inf
        for previous, trial, following in zip(ordered, ordered[1:], ordered[2:]):
            distance[trial] += (following.objectives[objective] - previous.objectives[objective]) / (high - low)
    return distance


def select(trials: list[Trial], size: int) -> list[Trial]:
    population = []
    for front in fronts(trials):
        distance = crowding(front)
        population.extend(sorted(front, key=lambda trial: (-distance[trial], trial.policy)))
        if len(population) >= size:
            return population[:size]
    return population

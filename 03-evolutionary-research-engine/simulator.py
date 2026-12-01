
"""Discrete-day simulator for synthetic credit-dispute triage."""

from dataclasses import dataclass
from random import Random
from statistics import fmean


METRICS = ("late_rate", "mean_days", "urgent_mean_days")
GENE_LIMIT = 5


@dataclass(frozen=True, order=True)
class Policy:
    urgency: int = 0
    deadline: int = 0
    small_case: int = 0
    aging: int = 0

    def genes(self) -> tuple[int, ...]:
        return self.urgency, self.deadline, self.small_case, self.aging

    def priority(self, case: "Case", day: int) -> int:
        age = day - case.arrival
        return (
            self.urgency * int(case.urgent) * 3
            + self.deadline * min(8, max(0, age - case.target + 4))
            + self.small_case * (5 - case.work)
            + self.aging * age
        )


FIFO = Policy()


@dataclass(frozen=True)
class Case:
    reference: int
    arrival: int
    urgent: bool
    target: int
    work: int


@dataclass(frozen=True)
class Workload:
    cases: tuple[Case, ...]
    capacity: tuple[int, ...]


def workload(seed: int) -> Workload:
    rng = Random(seed)
    cases = []
    capacity = []
    for day in range(42):
        capacity.append(rng.randint(15, 24))
        arrivals = rng.randint(4, 9) + (4 if day % 11 == 0 else 0)
        for _ in range(arrivals):
            urgent = rng.random() < 0.23
            target = rng.randint(2, 4) if urgent else rng.randint(6, 10)
            effort = rng.randint(2, 5) if urgent else rng.randint(1, 5)
            cases.append(Case(len(cases), day, urgent, target, effort))
    return Workload(tuple(cases), tuple(capacity))


def simulate(policy: Policy, sample: Workload) -> tuple[float, float, float]:
    arrivals = iter(sample.cases)
    upcoming = next(arrivals, None)
    queue: list[Case] = []
    ages = []
    urgent_ages = []
    late = day = 0
    while upcoming is not None or queue:
        while upcoming is not None and upcoming.arrival == day:
            queue.append(upcoming)
            upcoming = next(arrivals, None)
        remaining = sample.capacity[day] if day < len(sample.capacity) else 20
        queue.sort(key=lambda case: (-policy.priority(case, day), case.reference))
        deferred = []
        for case in queue:
            if case.work > remaining:
                deferred.append(case)
                continue
            remaining -= case.work
            age = day - case.arrival
            ages.append(age)
            late += age > case.target
            if case.urgent:
                urgent_ages.append(age)
        queue = deferred
        day += 1
    return late / len(ages), fmean(ages), fmean(urgent_ages) if urgent_ages else 0.0

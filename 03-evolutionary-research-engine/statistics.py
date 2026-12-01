
"""Paired bootstrap confidence intervals and standardized paired differences."""

from random import Random
from statistics import fmean, stdev


def paired_summary(baseline: list[float], candidate: list[float], *, seed: int,
                   resamples: int = 3000) -> dict:
    deltas = [a - b for a, b in zip(baseline, candidate, strict=True)]
    if len(deltas) < 2 or resamples < 100:
        raise ValueError("Use at least two paired samples and 100 bootstrap resamples.")
    rng = Random(seed)
    n = len(deltas)
    draws = sorted(fmean(rng.choices(deltas, k=n)) for _ in range(resamples))
    average = fmean(deltas)
    deviation = stdev(deltas)
    return {
        "pairs": n,
        "baseline": round(fmean(baseline), 6),
        "candidate": round(fmean(candidate), 6),
        "improvement": round(average, 6),
        "ci95": [round(draws[int((resamples - 1) * fraction)], 6) for fraction in (0.025, 0.975)],
        "cohen_dz": round(average / deviation, 6) if deviation else None,
    }

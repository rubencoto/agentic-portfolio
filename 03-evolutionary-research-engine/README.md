
# Evolutionary research engine

Tune the priority formula in a discrete-day credit-dispute queue with variable arrivals and analyst capacity. All workloads are deterministic draws from synthetic seeds. Cases carry an arrival day, a synthetic completion target, an urgency flag, and a work estimate. The simulator runs through the tail of the queue and measures late cases, overall resolution time, and urgent resolution time.

```sh
portfolio research --db artifacts/search.sqlite run --budget 24
portfolio research --db artifacts/search.sqlite run --budget 96
portfolio research --db artifacts/search.sqlite status
portfolio research --db artifacts/search.sqlite validate
```

The evaluation budget counts total unique policies including FIFO. The second invocation resumes the same checkpoint until it reaches 96. Use `--seconds` to add a soft time cap for one invocation. The cap is checked between trials.

Selection preserves diverse points on the training Pareto front using crowding distance. A fixed weighted score normalized against FIFO selects one policy from that front. Validation evaluates that selected policy and FIFO on a separate set of 24 paired seeds, then computes 3,000 bootstrap resamples per metric and paired Cohen's dᶻ. Positive deltas favor the selected policy.

- [engine.py](engine.py) contains the search, training and holdout split, and checkpoint transactions.
- [pareto.py](pareto.py) implements dominance, fronts, and crowding.
- [simulator.py](simulator.py) implements workload generation and queue execution.
- [statistics.py](statistics.py) calculates paired interval estimates and standardized effects.

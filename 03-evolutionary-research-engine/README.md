# SGC Research Lab · Clinic scheduling

The lab investigates changes to SGC before they reach clinic staff. Research roles formulate hypotheses and examine failure cases. A deterministic Python engine mutates and recombines candidate policies, ranks trade-offs and stores experiment history in SQLite. Evaluation budgets and checkpoints allow a search to resume. An integration proposal moves a reproduced finding into human review.

### Scheduling pilot · PROB-002

The pilot ranked appointment slots in a synthetic clinic simulator. It evaluated competing policies against the existing scheduling baseline on separate development, validation and holdout workloads. The selected policy balanced patient preferences with gaps between appointments.

| Held-out metric | Baseline | Selected policy |
| --- | ---: | ---: |
| Composite score | 37.95 | 47.27 |
| Preference match | 40.25% | 99.54% |
| Average schedule gap, minutes | 1.56 | 0.02 |
| Mean wait, days | 0.017 | 0.126 |

The composite score improved 24.6%, with zero recorded conflicts, boundary violations or fairness violations. Preference matching improved while average wait increased. The evaluator reproduced the result, and the lab submitted an integration proposal for human review. The measurements describe simulated appointments.

[Inspect the proposal and holdout metrics](evidence.json)

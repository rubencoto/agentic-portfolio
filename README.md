
# Agentic AI Portfolio

Three runnable Python systems for a synthetic credit-dispute bureau. The portfolio covers tool orchestration, evidence-driven changes to an agent workflow, and evolutionary search under an evaluation budget.

[![CI](https://github.com/rubencoto/agentic-portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/rubencoto/agentic-portfolio/actions/workflows/ci.yml)

| Project | What to look at | Reproduced result |
| --- | --- | --- |
| [01 · Multi-agent assistant](01-multi-agent-assistant/) | An orchestrator delegates to four specialists across 30 mock API tools. Write actions require deterministic confirmation. | **60/60** scenarios passed with specialist routing vs **56/60** with one generalist. |
| [02 · RSI loop](02-rsi-loop/) | Five roles compare candidate behavior to a baseline and propose a change to the improvement process. A human approves the exact proposal before it can be applied. | **10/16** baseline, **15/16** before the process change, **16/16** after approval. |
| [03 · Evolutionary research engine](03-evolutionary-research-engine/) | A checkpointed Pareto search tunes policy weights, then evaluates the selected policy on unseen simulation seeds. | On 24 holdout seeds, missed deadlines went from **8.66% to 1.55%** against FIFO. |

## Quickstart

Python 3.11 or newer. The mock model, SQLite memory, simulation, tests, and benchmark all run locally without API keys.

```sh
git clone https://github.com/rubencoto/agentic-portfolio.git
cd agentic-portfolio
python -m pip install -e ".[dev]"

python -m agentic_portfolio assistant chat --trace --turn "Open dispute" --turn "ACCT-002" --turn "duplicate" --turn "yes"
python -m agentic_portfolio assistant eval
python -m agentic_portfolio rsi run
python -m agentic_portfolio research run --budget 96
python -m agentic_portfolio research validate

python -m pytest -q
python -m agentic_portfolio verify-results
```

The install also provides the shorter `portfolio` command. The two SQLite databases are created under `artifacts/` by default. Supply `--db PATH` after `rsi` or `research` to start with separate state.

## 01 · Multi-agent assistant

```mermaid
flowchart LR
    U[User turn] --> G[Redaction and input guards]
    G --> O[Orchestrator]
    G -. Benchmark baseline .-> S[Single generalist]
    O --> A[Reports]
    O --> B[Disputes]
    O --> C[Identity and support]
    O --> D[Operations]
    A --> P[Role and record checks]
    B --> P
    C --> P
    D --> P
    S --> P
    P --> Q{Write action}
    Q -->|Yes| Y[Collect fields and confirm]
    Q -->|No| M[Mock API]
    Y -->|Exact yes| M
```

Both modes share the vocabulary, guards, API, and dispute workflow. The 60 hand-authored scenarios cover all 30 tools, ambiguous routing, redaction, access control, and multi-turn workflows. The generalist asked for clarification on four ambiguous status requests. The specialists used the surrounding case or freeze context, at the cost of a second routing stage on delegated turns. The benchmark measures these deterministic mock routers on the published scenarios.

## 02 · RSI loop

```mermaid
flowchart LR
    A[Architect] --> B[Builder]
    B --> R[Reviewer]
    R -->|Review passes| E[Evaluator compares baseline and candidate]
    E --> M[(SQLite run memory)]
    M --> I[Improver proposes a policy change]
    I --> H{Human approves the proposal digest}
    H -->|Approved and applied| P[New process revision]
    H -->|No approval| N[Proposal remains pending]
    P --> A
```

Loop A builds a candidate dispute classifier. The first candidate improved accuracy to 15/16 but introduced a false positive, so it failed the promotion criteria. Loop B proposed requiring qualifying phrases for identity rules. An unapproved application was rejected. After an explicit test approval, the next Loop A scored 16/16 with zero identity misses and false positives. Both runs used the same frozen comparison set, so the second score demonstrates the gated workflow on this fixture. The [RSI walkthrough](02-rsi-loop/) shows how to approve and apply a proposal manually.

## 03 · Evolutionary research engine

```mermaid
flowchart LR
    T[8 training workloads] --> E[Simulate and score]
    E --> P[Pareto rank and preserve diversity]
    P --> M[(SQLite trials and checkpoint)]
    M --> X[Select parents, cross and mutate]
    X --> E
    M -->|Training budget reached| F[Select one policy from the Pareto front]
    F --> V[Paired validation against FIFO]
    H[24 holdout workloads] --> V
    V --> C[Bootstrap confidence intervals and effect sizes]
```

With a budget of **96 unique policy evaluations**, the search found **18 non-dominated policies**. The selected policy weighted urgency, deadline pressure, short cases, and aging at **2 / 2 / 0 / 1**. FIFO and the selected policy received identical workloads in each holdout pair.

| Holdout metric | FIFO | Selected policy | Improvement, paired 95% CI | Cohen's dᶻ |
| --- | ---: | ---: | ---: | ---: |
| Missed deadlines | 8.66% | 1.55% | +7.12 pp [5.44, 8.74] | +1.66 |
| Mean resolution time | 2.696 d | 2.734 d | −0.039 d [−0.079, 0.002] | −0.37 |
| Urgent mean resolution time | 2.836 d | 0.339 d | +2.497 d [2.206, 2.787] | +3.33 |

Improvement is FIFO minus the selected policy. The selected policy resolved urgent cases earlier while the overall mean was slightly higher, with a confidence interval spanning zero. The intervals resample the 24 paired simulation seeds, and the results describe this synthetic queue.

## Reproduce the evidence

[results.json](results.json) contains the scenario outcomes, approval-gate check, training Pareto front, and full-precision holdout statistics. CI runs the tests and regenerates the evidence on Python 3.11, 3.12, and 3.13. To regenerate the checked-in file from temporary, clean databases:

```sh
python -m agentic_portfolio results --write results.json
```

The benchmark uses the bundled mock model. To try hosted routing with synthetic prompts, install `.[openai]` or `.[anthropic]`, set the provider's standard API key environment variable, and pass `--provider openai|anthropic --model YOUR_MODEL_ID` to `assistant chat` or `rsi propose`. Hosted calls can affect routing or proposal selection. Authorizations, confirmed mock writes, and approval checks are enforced by Python.

All implementations, fixtures, and measurements in this repository were created for the portfolio. The domain, records, and operational targets are synthetic.

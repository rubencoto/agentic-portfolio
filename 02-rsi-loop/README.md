
# Recursive self-improvement loop

Loop A passes a declared strategy through **Architect → Builder → Reviewer → Evaluator**. The target is a toy classifier for synthetic credit disputes. The builder derives rules from training examples. The evaluator compares baseline and candidate on a fixed set and rejects a candidate that adds false positives or identity misses.

Loop B's **Improver** reads earlier evaluation results and may propose changing the builder's strategy. The proposal is stored with a SHA-256 digest and the source policy revision. The operator approves the exact digest separately, then applies it. Applying an approved proposal updates the policy and its revision in one SQLite transaction.

```text
portfolio rsi --db artifacts/walkthrough.sqlite run
portfolio rsi --db artifacts/walkthrough.sqlite propose
portfolio rsi --db artifacts/walkthrough.sqlite approve PROPOSAL_DIGEST --reviewer "Demo operator"
portfolio rsi --db artifacts/walkthrough.sqlite apply PROPOSAL_DIGEST
portfolio rsi --db artifacts/walkthrough.sqlite run
portfolio rsi --db artifacts/walkthrough.sqlite status
```

Replace `PROPOSAL_DIGEST` with the digest printed by `propose`. The approval gate trusts the local operator who can run this CLI and access the SQLite file. The applied change is a revisioned builder policy selected from supported strategies.

- [roles.py](roles.py) defines role inputs, promotion criteria, and proposal rules.
- [schemas](schemas/) contains the four JSON Schema contracts checked at runtime.
- [memory.py](memory.py) contains durable run history and the approval transaction.
- [target.py](target.py) contains the classifier and its synthetic fixtures.

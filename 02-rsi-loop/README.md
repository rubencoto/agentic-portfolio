# RSI · Engineering changes to SGC

The recursive self-improvement workflow works on the clinical application itself. Loop A tests a proposed code change. Loop B uses the findings to propose changes to the engineering process. A human decides whether to merge a candidate or apply a change to the workflow.

| Role | Responsibility |
| --- | --- |
| Architect | Selects a bounded change and defines acceptance criteria and evaluation scopes. |
| Builder | Implements the candidate in an isolated worktree. |
| Reviewer | Inspects the patch and reports defects before acceptance. |
| Evaluator | Executes the scoped checks and compares the candidate with the baseline. |
| Improver | Records lessons and proposes changes to instructions or checks for human review. |

### A real cycle · CintIA routing

Cycle 007 evaluated splitting the staff copilot's tools among domain specialists and exposing delegation in the UI. Its acceptance criteria covered tool-schema limits, permissions, approval behavior, trace events and frontend compatibility. The reviewer approved the second iteration and the evaluator recorded a pass. The cycle ended pending human merge.

A subsequent cycle added the continuity specialist. In its first iteration the reviewer found a mismatch between a backend status and frontend validation, along with a duplicated panel. After correction, the candidate passed all 22 continuity tests with MySQL integration enabled. The report also recorded 435 passing frontend tests. These are candidate evaluation results.

[Inspect the cycle 007 decision](evidence.json)

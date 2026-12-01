---
name: sgc-improvement-cycle
description: >-
  Run one bounded SGC autonomous multi-agent improvement cycle (Loop A product improvement
  plus Loop B meta-learning) using native Antigravity orchestration, persistent knowledge,
  isolated builder workspaces, independent review, and deterministic evaluation gates.
  Use when asked to run or continue an SGC improvement cycle or Experiment Cycle #1.
---

# SGC Autonomous Improvement Cycle (`/sgc-improvement-cycle`)

Run **one bounded cycle** of **Loop A (Product Improvement)** followed by **Loop B (Agent Improvement)** with strict clinical safety, subscription-only execution, and deterministic verification.

> **Do NOT use this skill to modify production infrastructure, run `dotnet ef migrations`, access real patient records, auto-merge to protected branches, or auto-apply unapproved changes to `.agents/` or `AGENTS.md`.**

---

## Model & Adaptive Orchestration Allocation (Subscription-Only)

Use subscription-accessible models only (never introduce paid external LLM API keys), and **choose the lightest execution mode that still preserves independent verification**:

### Adaptive Mode Selection (Decide in Phase 1)

| Mode | When to Use | Agents Spawned |
|---|---|---|
| **Direct (No Swarm)** | Trivial 1–2 file non-PHI fix or test addition with obvious scope (e.g., `QA-23`, `QA-11`) where spawning workers adds more overhead than value. *(Note: still run `run_evaluation.ps1` baseline & candidate, and state clearly in the report that independent swarm review was skipped for trivial scope.)* | `0` workers (Coordinator executes + runs `run_evaluation.ps1`) |
| **Light Swarm (2 workers — Default)** | Bounded single-module/component fix (`<= 4` files) with clear acceptance criteria. Coordinator handles Discovery, Baseline, Planning, Candidate Evaluation, and Loop B persistence directly. | `Builder` (`gemini-4-hydrogen-medium`, `workspace: "share"`) + `Independent Reviewer` (`gemini-4-neon-medium` or `gemini-4-hydrogen-medium`) |
| **Full Swarm (up to 5 workers)** | High-risk clinical/security/concurrency surface (`Audit` PHI, `Identity` auth/tokens, `Citas` scheduling/concurrency, `HistorialClinico`, `whatsapp-agent` PII/guards), cross-module/cross-layer changes (`> 4` files), or ambiguous root cause. | `Architect` (`gemini-4-neon-medium`), `Builder` (`gemini-4-hydrogen-medium`, `workspace: "share"`), `Reviewer` (`gemini-4-neon-medium`), `Evaluator` (`gemini-4-hydrogen-medium`), `Improver` (`gemini-4-hydrogen-medium` or `gemini-4-neon-medium`) |

- **Recommended Chat / Coordinator Model:** `gemini-4-hydrogen-medium` (avoids long-context caching overhead in Neon while keeping orchestration fast; Neon is reserved for short, bounded Architect/Reviewer passes).
- **Fallback on Subscription Quota Exhaustion:** `gemini-4-hydrogen-low` (if also exhausted, halt cleanly and report status; never bypass limits or use billed external APIs).

*(Alternative programmatic runner: `run_workflow` with `.agents/workflows/improvement_cycle.py`, which uses tier aliases `"inherit"` / `"flash"` instead of exact model IDs.)*

---

## 10-Phase Orchestration Engine

Follow phases in strict order. Load `.agents/agents/<role>.md` on demand when briefing each worker.

> **Swarm Watchdog & PowerShell Hygiene:** Always pair `swarm_wait(since=...)` with a bounded `schedule(DurationSeconds=300..600, TimerCondition="any", ...)` watchdog so stalled workers are detected automatically. In worker briefs, prohibit multiline `npx tsx -e "..."` PowerShell commands or unexited `ioredis`-importing one-liners (`KF-011`); require single-line standard commands or scratch `.mjs`/`.ps1` scripts ending with `process.exit(0)`.

### Phase 1 — Discovery & Mode Selection
1. Inspect `git status` and preserve all existing modified/untracked user files.
2. Read `.agents/knowledge/architecture.md`, `.agents/knowledge/known-failures.md`, and `.agents/knowledge/lessons-learned.md`.
3. Select the execution mode (**Direct**, **Light Swarm**, or **Full Swarm**) using the criteria above.
4. Identify one bounded improvement target, exact files, and evaluation `-Scope` (`repo-rules`, `backend-module`, `frontend`, or `whatsapp-agent`). In **Full Swarm** mode, delegate target/plan refinement to **Agent A (Architect)**.

### Phase 2 — Baseline
1. Have **Agent D (Evaluator)** run `.agents/evaluations/run_evaluation.ps1 -Kind baseline -Scope <scope> [-Module <Module>]`.
2. Record the baseline JSON artifact path under `.agents/evaluations/baselines/`. Do not proceed until baseline measurements are recorded.

### Phase 3 — Planning
1. Have **Agent A (Architect)** finalize:
   - Hypothesis
   - Explicit file allowlist for Builder
   - Measurable acceptance criteria
   - Regression & clinical safety risks

### Phase 4 — Delegation
1. Spawn **Agent B (Builder)** with `swarm(action="add", model="gemini-4-hydrogen-medium", workspace="share", ...)` (or sequential `run_workflow` step).
2. Pass only the Architect plan, file allowlist, `CLAUDE.md` rules for that layer, and `.agents/knowledge/known-failures.md`.
3. Require Builder's structured Implementation Report.

### Phase 5 — Independent Validation
1. **Agent D (Evaluator)** runs `.agents/evaluations/run_evaluation.ps1 -Kind candidate -Scope <scope> [-Module <Module>] -RepoRoot <builder_workspace>` and writes candidate JSON under `.agents/evaluations/results/`.
2. **Agent C (Independent Reviewer)** inspects Builder's diff, Architect's acceptance criteria, and Evaluator's artifact using `.agents/agents/reviewer.md`'s clinical/SGC checklist.

### Phase 6 — Decision (Bounded Loop A Retry)
- Accept candidate **only if** Evaluator returns `PASS` (`overallPassed == true`, no test weakening/drops) **and** Reviewer returns `APPROVE`.
- If `CHANGES_REQUIRED` or `FAIL`, allow at most **3 total Loop A iterations** in the same isolated workspace.
- Never auto-merge into `main` or protected branches; leave verified changes staged/reported for human review.

### Phase 7 — Recursive Learning (Loop B)
1. Regardless of Loop A acceptance or rejection, invoke **Agent E (Improver)** to examine friction, rework, review findings, or wasted turns.
2. Separate **hypotheses** from **verified findings**. Emit one bounded proposal JSON conforming to `.agents/schemas/improvement-proposal.schema.json` with `approvalStatus: "proposed"`.

### Phase 8 — Meta-Evaluation
1. Have **Agent E** (and/or Evaluator) test or dry-run the Loop B proposal against representative or held-out scenarios (e.g., validating scripts/schemas/commands or checking whether the guidance catches an actual observed defect) without weakening any evaluation gate.

### Phase 9 — Persistence
1. Write the cycle experiment report (`.agents/experiments/cycle-<id>.md` + JSON matching `.agents/schemas/experiment-report.schema.json` if requested), using `.agents/experiments/experiment-report-template.md`.
2. Append verified Loop A lessons (with source commit SHA and evidence path) to `.agents/knowledge/lessons-learned.md` and consolidate redundant entries.
3. Keep Loop B changes to `.agents/` or `AGENTS.md` in `proposed` state until the user explicitly approves applying them.

### Phase 10 — Termination
Stop immediately and report clearly when **any** condition occurs:
- Acceptance criteria satisfied (Loop A + Loop B complete for the cycle)
- `3` Loop A iterations attempted
- No measurable progress between iterations (stall)
- Subscription quota or resource budget exhausted
- A mandatory evaluation/security gate fails repeatedly
- Explicit human approval is required (merging, deploying, schema SQL execution, or applying Loop B instruction edits)

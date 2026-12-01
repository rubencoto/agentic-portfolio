"""Programmatic Antigravity `run_workflow` script for one bounded SGC improvement cycle.

Invoke via Antigravity's `run_workflow` tool:
    run_workflow(
        ScriptPath=".agents/workflows/improvement_cycle.py",
        Args={"target_hint": "non-production-critical backend component", "max_iterations": 3},
        Description="Run one bounded SGC Loop A + Loop B improvement cycle",
    )

Note: `run_workflow` selects model tiers ("inherit", "flash", "flash_lite", "pro").
When exact model ID pinning (e.g. `gemini-4-hydrogen-medium`) is preferred, use the
`swarm` orchestration documented in `.agents/skills/sgc-improvement-cycle/SKILL.md`.
"""

import json

_args = globals().get("args") or {}
TARGET_HINT = str(_args.get("target_hint", "Select a low-risk, non-production-critical backend component with existing automated tests."))
MAX_ITERATIONS = min(max(int(_args.get("max_iterations", 3)), 1), 3)

PLAN_SCHEMA = {
    "type": "object",
    "required": ["targetComponent", "scope", "module", "hypothesis", "allowedFiles", "acceptanceCriteria", "regressionRisks"],
    "properties": {
        "targetComponent": {"type": "string"},
        "scope": {"type": "string", "enum": ["repo-rules", "backend-module", "frontend", "whatsapp-agent"]},
        "module": {"type": ["string", "null"]},
        "hypothesis": {"type": "string"},
        "allowedFiles": {"type": "array", "items": {"type": "string"}},
        "acceptanceCriteria": {"type": "array", "items": {"type": "string"}},
        "regressionRisks": {"type": "array", "items": {"type": "string"}},
    },
}

BUILD_SCHEMA = {
    "type": "object",
    "required": ["workspacePath", "filesModified", "testsAddedOrUpdated", "builderChecksSummary", "openRisks"],
    "properties": {
        "workspacePath": {"type": "string"},
        "filesModified": {"type": "array", "items": {"type": "string"}},
        "testsAddedOrUpdated": {"type": "array", "items": {"type": "string"}},
        "builderChecksSummary": {"type": "string"},
        "openRisks": {"type": "array", "items": {"type": "string"}},
    },
}

EVAL_SCHEMA = {
    "type": "object",
    "required": ["verdict", "artifactPath", "overallPassed", "summary"],
    "properties": {
        "verdict": {"type": "string", "enum": ["PASS", "FAIL", "BLOCKED"]},
        "artifactPath": {"type": "string"},
        "overallPassed": {"type": "boolean"},
        "summary": {"type": "string"},
    },
}

REVIEW_SCHEMA = {
    "type": "object",
    "required": ["decision", "findings", "criteriaVerified"],
    "properties": {
        "decision": {"type": "string", "enum": ["APPROVE", "CHANGES_REQUIRED", "REJECT"]},
        "findings": {"type": "array", "items": {"type": "string"}},
        "criteriaVerified": {"type": "boolean"},
    },
}

IMPROVE_SCHEMA = {
    "type": "object",
    "required": ["problemObserved", "hypothesis", "targetFiles", "proposedChangeSummary", "metaEvaluationPlan"],
    "properties": {
        "problemObserved": {"type": "string"},
        "hypothesis": {"type": "string"},
        "targetFiles": {"type": "array", "items": {"type": "string"}},
        "proposedChangeSummary": {"type": "string"},
        "metaEvaluationPlan": {"type": "string"},
    },
}


async def run_cycle():
    phase("1-3. Discovery, Baseline & Planning")
    architect_plan = await agent(
        f"""You are Agent A (Architect). Read .agents/agents/architect.md, .agents/knowledge/architecture.md,
and .agents/knowledge/known-failures.md. Inspect git status (preserve all uncommitted files) and identify ONE
bounded improvement target matching: {TARGET_HINT}
Do not edit files. Return a concrete plan matching the required schema.""",
        schema=PLAN_SCHEMA,
        role="Agent A - Architect",
        workspace="inherit",
        model="inherit",
    )
    log("Architect selected:", architect_plan["targetComponent"], "scope:", architect_plan["scope"])

    module_flag = f"-Module {architect_plan['module']}" if architect_plan.get("module") else ""
    baseline = await agent(
        f"""You are Agent D (Evaluator). Read .agents/agents/evaluator.md.
Run ./.agents/evaluations/run_evaluation.ps1 -Kind baseline -Scope {architect_plan['scope']} {module_flag}.
Verify the JSON written under .agents/evaluations/baselines/ matches .agents/schemas/evaluation-result.schema.json.
Report exact artifactPath and observed output.""",
        schema=EVAL_SCHEMA,
        role="Agent D - Baseline Evaluator",
        workspace="inherit",
        model="flash",
    )
    log("Baseline verdict:", baseline["verdict"], baseline["artifactPath"])

    phase("4-6. Bounded Delegation & Validation")
    builder = agent(
        """You are Agent B (Builder). Read .agents/agents/builder.md and .agents/knowledge/known-failures.md.
Work strictly within your isolated workspace and allowed file list. Never weaken tests or run dotnet ef.""",
        role="Agent B - Builder",
        workspace="share",
        model="flash",
    )

    accepted = False
    last_eval = None
    last_review = None
    last_build = None
    iterations = 0

    for attempt in range(1, MAX_ITERATIONS + 1):
        iterations = attempt
        feedback = ""
        if last_eval or last_review:
            feedback = f"\nPrevious feedback to address:\nEval={json.dumps(last_eval)}\nReview={json.dumps(last_review)}"

        last_build = await builder(
            f"""Attempt {attempt}/{MAX_ITERATIONS}.
Implement this Architect plan:
{json.dumps(architect_plan, indent=2)}
{feedback}
Include regression tests and report exact modified files plus your current repository workspace root path in workspacePath.""",
            schema=BUILD_SCHEMA,
        )
        log(f"Builder attempt {attempt} modified:", last_build["filesModified"])

        candidate_root = last_build["workspacePath"]
        last_eval = await agent(
            f"""You are Agent D (Evaluator). Read .agents/agents/evaluator.md.
Run ./.agents/evaluations/run_evaluation.ps1 -Kind candidate -Scope {architect_plan['scope']} {module_flag} -RepoRoot "{candidate_root}".
Compare against baseline {baseline['artifactPath']}. Do not weaken tests or fabricate counts.""",
            schema=EVAL_SCHEMA,
            role=f"Agent D - Candidate Evaluator #{attempt}",
            workspace="inherit",
            model="flash",
        )

        last_review = await agent(
            f"""You are Agent C (Independent Reviewer). Read .agents/agents/reviewer.md and .agents/knowledge/known-failures.md.
Audit the candidate changes inside "{candidate_root}" and Evaluator output independently against clinical safety,
authorization, concurrency, cross-module isolation, Result<T>, and Architect criteria:
Plan: {json.dumps(architect_plan)}
Builder report: {json.dumps(last_build)}
Evaluator result: {json.dumps(last_eval)}""",
            schema=REVIEW_SCHEMA,
            role=f"Agent C - Independent Reviewer #{attempt}",
            workspace="inherit",
            model="inherit",
        )

        if last_eval["verdict"] == "PASS" and last_review["decision"] == "APPROVE":
            accepted = True
            break
        if last_eval["verdict"] == "BLOCKED" or last_review["decision"] == "REJECT":
            break

    del builder

    phase("7-9. Loop B Recursive Learning")
    loop_b = await agent(
        f"""You are Agent E (Learning & Improvement Agent). Read .agents/agents/improver.md and .agents/schemas/improvement-proposal.schema.json.
Analyze this cycle:
- Plan: {json.dumps(architect_plan)}
- Baseline: {json.dumps(baseline)}
- Last Eval: {json.dumps(last_eval)}
- Last Review: {json.dumps(last_review)}
- Accepted: {accepted} after {iterations} iteration(s)
Propose ONE bounded Loop B improvement to agent instructions, retrieval, or evaluation without auto-applying it.""",
        schema=IMPROVE_SCHEMA,
        role="Agent E - Learning Agent",
        workspace="inherit",
        model="inherit",
    )

    phase("10. Termination")
    summary = {
        "accepted": accepted,
        "iterations": iterations,
        "baseline": baseline,
        "lastEvaluation": last_eval,
        "lastReview": last_review,
        "loopBProposal": loop_b,
    }
    log("Cycle finished:", json.dumps(summary, indent=2))
    return summary


result = await run_cycle()
result

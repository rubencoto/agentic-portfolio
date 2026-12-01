"""Export public aggregate evidence from an authorized local SGC checkout."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def select(mapping, keys):
    return {key: mapping[key] for key in keys}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def collect(sgc):
    with tempfile.TemporaryDirectory() as destination:
        subprocess.run(
            ["node", "--import", "tsx", "evals/cintia-admin-audit.ts", "--write",
             "--verify", "--architecture=orchestrator", f"--out-dir={destination}"],
            cwd=sgc / "whatsapp-agent", capture_output=True, check=True,
        )
        trace_file = Path(destination) / "CINTIA_ADMIN_EXECUTION_TRACES.jsonl"
        turns = [
            select(json.loads(line), ("scenario_id", "turn_number", "tool_call_sequence", "outcome"))
            for line in trace_file.read_text(encoding="utf-8").splitlines()
        ]
    audit = subprocess.run(
        ["node", "--import", "tsx", "evals/cintia-admin-audit.ts",
         "--verify", "--architecture=compare"],
        cwd=sgc / "whatsapp-agent", capture_output=True, text=True,
        encoding="utf-8", check=True,
    )
    comparison = json.loads(audit.stdout)["comparison"]
    routing = {
        name: select(comparison[name], (
            "scenariosPassed", "strictCoverage", "avgDeclaredToolsPerCall",
            "maxDeclaredToolsPerCall", "passed",
        ))
        for name in ("monolith", "orchestrator")
    }
    cycle = read(sgc / ".agents/experiments/cycle-007.json")
    decision = select(cycle, (
        "cycleId", "iterationsAttempted", "reviewerVerdict", "evaluatorVerdict", "decision",
    ))
    proposal = read(sgc / "research/integration-proposals/prop-prob-002-01.json")
    pilot = select(proposal, ("problem_id", "proposal_id", "approval_status"))
    summary = proposal["evidence_summary"]
    pilot.update(select(summary, ("holdout_composite_pct", "holdout_composite_delta", "ci95")))
    metrics = (
        "composite_score", "fragmentation_gap_minutes", "preference_match_rate",
        "mean_wait_days", "conflict_violations", "boundary_violations", "fairness_violations",
    )
    for group in ("baseline_metrics", "candidate_metrics"):
        pilot[group] = select(summary[group], metrics)
    return {
        "01-multi-agent-assistant": {"provider": "scripted_deterministic", "comparison": routing, "turns": turns},
        "02-rsi-loop": decision,
        "03-evolutionary-research-engine": pilot,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sgc_checkout", type=Path)
    parser.add_argument(
        "--output-dir", type=Path, default=ROOT,
        help="Directory for exported evidence (default: this portfolio checkout).",
    )
    args = parser.parse_args()
    sgc_checkout = args.sgc_checkout.resolve()
    required_files = (
        "whatsapp-agent/evals/cintia-admin-audit.ts",
        ".agents/experiments/cycle-007.json",
        "research/integration-proposals/prop-prob-002-01.json",
    )
    for relative_path in required_files:
        source = sgc_checkout / relative_path
        if not source.is_file():
            parser.error(f"SGC checkout is missing a required input: {source}")

    for project, result in collect(sgc_checkout).items():
        project_dir = args.output_dir / project
        project_dir.mkdir(parents=True, exist_ok=True)
        (project_dir / "evidence.json").write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8"
        )

"""Inspect recorded SGC engineering evidence. Python standard library only."""

import argparse
import json
from pathlib import Path


PROJECTS = {
    "cintia": "01-multi-agent-assistant",
    "rsi": "02-rsi-loop",
    "research": "03-evolutionary-research-engine",
}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project", choices=PROJECTS)
    cli.add_argument("--scenario", help="Show the recorded turns of one CintIA audit scenario.")
    args = cli.parse_args()
    path = Path(__file__).parent / PROJECTS[args.project] / "evidence.json"
    evidence = json.loads(path.read_text(encoding="utf-8"))
    if args.project == "cintia":
        turns = evidence.pop("turns")
        if args.scenario:
            selected = [turn for turn in turns if turn["scenario_id"] == args.scenario.upper()]
            if not selected:
                cli.error("Unknown scenario. Run 'python showcase.py cintia' to list scenario IDs.")
            for turn in selected:
                calls = " -> ".join(turn["tool_call_sequence"]) or "(no tool call)"
                print(f"Turn {turn['turn_number']} | {turn['outcome']} | {calls}")
            return
        evidence["scenario_ids"] = sorted({turn["scenario_id"] for turn in turns})
    elif args.scenario:
        cli.error("--scenario applies to the CintIA audit")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()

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
    scenario_options = cli.add_mutually_exclusive_group()
    scenario_options.add_argument("--scenario", help="Show the recorded turns of one CintIA audit scenario.")
    scenario_options.add_argument("--list-scenarios", action="store_true", help="List available CintIA scenario IDs.")
    args = cli.parse_args()
    if args.project != "cintia" and (args.scenario is not None or args.list_scenarios):
        cli.error("--scenario and --list-scenarios apply to the CintIA audit")
    path = Path(__file__).parent / PROJECTS[args.project] / "evidence.json"
    evidence = json.loads(path.read_text(encoding="utf-8"))
    if args.project == "cintia":
        turns = evidence.pop("turns")
        scenario_ids = sorted({turn["scenario_id"] for turn in turns})
        if args.list_scenarios:
            print("\n".join(scenario_ids))
            return
        if args.scenario is not None:
            selected = [turn for turn in turns if turn["scenario_id"] == args.scenario.upper()]
            if not selected:
                cli.error("Unknown scenario. Run 'python showcase.py cintia --list-scenarios' to list scenario IDs.")
            for turn in selected:
                calls = " -> ".join(turn["tool_call_sequence"]) or "(no tool call)"
                print(f"Turn {turn['turn_number']} | {turn['outcome']} | {calls}")
            return
        evidence["scenario_ids"] = scenario_ids
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()

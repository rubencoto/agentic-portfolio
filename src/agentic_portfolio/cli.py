
"""Command-line entry points for the three portfolio projects."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path

from .assistant.api import Principal
from .assistant.assistant import Assistant
from .assistant.catalog import ROLES
from .assistant.evaluation import run_evaluation
from .benchmark import evidence_json
from .providers import make_model
from .research.engine import ResearchEngine
from .rsi.memory import ImprovementLoop


def emit(payload) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True))


def add_model_arguments(parser) -> None:
    parser.add_argument("--provider", choices=("mock", "openai", "anthropic"), default="mock")
    parser.add_argument("--model", help="Required model ID for a hosted provider")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="portfolio", description=__doc__)
    systems = parser.add_subparsers(dest="system", required=True)
    assistant = systems.add_parser("assistant", help="Run or evaluate the assistant")
    assistant_commands = assistant.add_subparsers(dest="action", required=True)
    assistant_commands.add_parser("eval", help="Compare both routers across 60 scenarios")
    chat = assistant_commands.add_parser("chat", help="Run a synthetic conversation")
    chat.add_argument("--mode", choices=("single", "multi"), default="multi")
    chat.add_argument("--role", choices=ROLES, default="consumer", help="Select the synthetic session role")
    chat.add_argument("--trace", action="store_true")
    chat.add_argument("--turn", action="append", help="Supply a turn, repeat for a scripted conversation")
    add_model_arguments(chat)

    rsi = systems.add_parser("rsi", help="Run the improvement loop and manage approvals")
    rsi.add_argument("--db", type=Path, default=Path("artifacts/rsi.sqlite"))
    rsi_commands = rsi.add_subparsers(dest="action", required=True)
    rsi_commands.add_parser("run", help="Run Loop A")
    rsi_commands.add_parser("status", help="Show current policy and approvals")
    add_model_arguments(rsi_commands.add_parser("propose", help="Propose a process change"))
    approve = rsi_commands.add_parser("approve", help="Record human approval for one exact proposal")
    approve.add_argument("digest")
    approve.add_argument("--reviewer", required=True)
    rsi_commands.add_parser("apply", help="Apply an already-approved proposal").add_argument("digest")

    research = systems.add_parser("research", help="Search and validate queue policies")
    research.add_argument("--db", type=Path, default=Path("artifacts/research.sqlite"))
    research.add_argument("--seed", type=int, default=57, help="Evolution seed (independent of workload seeds)")
    research_commands = research.add_subparsers(dest="action", required=True)
    run = research_commands.add_parser("run", help="Run or resume the training search")
    run.add_argument("--budget", type=int, default=96, help="Total evaluations, counting stored trials")
    run.add_argument("--seconds", type=float, help="Soft wall-clock budget for this invocation")
    research_commands.add_parser("status", help="Show the training Pareto front")
    research_commands.add_parser("validate", help="Evaluate the selected policy on held-out seeds")

    results = systems.add_parser("results", help="Generate the reproducible benchmark JSON")
    results.add_argument("--write", type=Path, help="Store benchmark output at this path")
    verify = systems.add_parser("verify-results", help="Verify the checked-in benchmark JSON")
    verify.add_argument("--file", type=Path, default=Path("results.json"))
    return parser


def chat(args) -> None:
    assistant = Assistant(Principal(args.role), args.mode, model=make_model(args.provider, args.model))

    def turn(message: str) -> None:
        reply = asdict(assistant.respond(message))
        if not args.trace:
            del reply["trace"]
        emit(reply)

    if args.turn is not None:
        for message in args.turn:
            turn(message)
        return

    print("Synthetic credit-dispute assistant. Use /quit to exit.")
    while True:
        try:
            message = input("You > ")
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if message == "/quit":
            return
        turn(message)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.system == "assistant":
            if args.action == "chat":
                chat(args)
            else:
                emit(run_evaluation())
        elif args.system == "rsi":
            model = make_model(args.provider, args.model) if args.action == "propose" else None
            loop = ImprovementLoop(args.db, model)
            if args.action == "approve":
                emit(loop.approve(args.digest, args.reviewer))
            elif args.action == "apply":
                emit(loop.apply(args.digest))
            else:
                emit({"run": loop.loop_a, "status": loop.status, "propose": loop.propose}[args.action]())
        elif args.system == "research":
            engine = ResearchEngine(args.db, args.seed)
            if args.action == "run":
                emit(engine.run(args.budget, args.seconds))
            else:
                emit({"status": engine.summary, "validate": engine.validate}[args.action]())
        elif args.system == "verify-results":
            if json.loads(args.file.read_text(encoding="utf-8")) != json.loads(evidence_json()):
                parser.exit(1, "Benchmark results differ. Regenerate with portfolio results --write results.json.\n")
            print(f"Verified {args.file}")
        else:
            output = evidence_json()
            if args.write:
                args.write.write_text(output, encoding="utf-8", newline="\n")
            else:
                print(output, end="")
    except (ValueError, FileNotFoundError, ImportError) as error:
        parser.exit(2, f"{error}\n")
    return 0

"""Command-line interface for research-agent."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

from . import __version__
from .graph import build_graph


def cmd_research(args: argparse.Namespace) -> int:
    graph = build_graph()
    initial = {
        "topic": args.topic,
        "max_iterations": args.max_iterations,
        "findings": [],
    }
    print(f"Researching: {args.topic}", file=sys.stderr)

    final: dict | None = None
    for chunk in graph.stream(initial, {"recursion_limit": 50}):
        for node, payload in chunk.items():
            if node == "plan" and "plan" in payload:
                print(
                    f"  plan ({len(payload['plan'])} questions):", file=sys.stderr
                )
                for q in payload["plan"]:
                    print(f"    - {q}", file=sys.stderr)
            elif node == "search" and "findings" in payload:
                f = payload["findings"][-1]
                print(f"  searched: {f['query']}", file=sys.stderr)
            elif node == "write":
                final = payload

    if not final or "report" not in final:
        print("No report produced.", file=sys.stderr)
        return 1

    if args.output:
        Path(args.output).write_text(final["report"], encoding="utf-8")
        print(f"\nReport written to {args.output}", file=sys.stderr)
    else:
        print(final["report"])
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="research-agent",
        description="LangGraph-powered web research agent that produces cited markdown reports.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("topic", help="Research topic or question")
    p.add_argument(
        "-o", "--output", help="Write report to this file (default: stdout)"
    )
    p.add_argument(
        "--max-iterations",
        type=int,
        default=6,
        help="Max search iterations (default: 6)",
    )
    p.set_defaults(func=cmd_research)
    return p


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

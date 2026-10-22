import argparse
import json
from pathlib import Path
from .config import load_config
from .report import aggregate, chart, compare, markdown
from .runner import run


def main() -> None:
    parser = argparse.ArgumentParser(description="Reproducible context-budget experiments")
    sub = parser.add_subparsers(dest="command", required=True)
    execute = sub.add_parser("run")
    execute.add_argument("config")
    execute.add_argument("--output", "-o", required=True)
    report = sub.add_parser("report")
    report.add_argument("input")
    report.add_argument("--output", "-o")
    report.add_argument("--chart")
    report.add_argument("--format", choices=("markdown", "json"), default="markdown")
    diff = sub.add_parser("compare")
    diff.add_argument("left")
    diff.add_argument("right")
    diff.add_argument("--output", "-o")
    args = parser.parse_args()
    try:
        if args.command == "run":
            result = run(load_config(args.config))
            Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
            return
        result = json.loads(Path(args.input if args.command == "report" else args.left).read_text())
        text = (
            (json.dumps(aggregate(result), indent=2) + "\n" if args.format == "json" else markdown(result))
            if args.command == "report"
            else compare(result, json.loads(Path(args.right).read_text()))
        )
        if args.output:
            Path(args.output).write_text(text)
        else:
            print(text, end="")
        if args.command == "report" and args.chart:
            chart(result, Path(args.chart))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.error(str(exc))

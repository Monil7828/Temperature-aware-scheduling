from __future__ import annotations

import argparse
from pathlib import Path

from .benchmarks import build_benchmark_suite
from .csv_io import load_workload_csv
from .evaluation import evaluate_suite, evaluate_workload, print_console_summary, write_suite_artifacts


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Research prototype for a temperature-aware instruction scheduler."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list", help="List available synthetic workloads.")

    suite_parser = subparsers.add_parser("suite", help="Run the full benchmark suite and write reports.")
    suite_parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/latest"),
        help="Directory where report artifacts should be written.",
    )

    workload_parser = subparsers.add_parser("workload", help="Run one workload and write reports.")
    workload_parser.add_argument("name", help="Workload name.")
    workload_parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/latest"),
        help="Directory where report artifacts should be written.",
    )

    csv_parser = subparsers.add_parser("csv", help="Run one workload loaded from a CSV file.")
    csv_parser.add_argument("path", type=Path, help="Path to the input workload CSV.")
    csv_parser.add_argument(
        "--name",
        help="Optional workload name override. Defaults to the CSV filename stem.",
    )
    csv_parser.add_argument(
        "--description",
        help="Optional workload description override.",
    )
    csv_parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/latest"),
        help="Directory where report artifacts should be written.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    workloads = build_benchmark_suite()
    workload_map = {workload.name: workload for workload in workloads}

    if args.command == "list":
        for workload in workloads:
            print(f"{workload.name}: {workload.description}")
        return 0

    if args.command == "workload":
        workload = workload_map.get(args.name)
        if workload is None:
            parser.error(f"unknown workload {args.name!r}")
        results = {workload.name: evaluate_workload(workload)}
        artifacts = write_suite_artifacts(results, [workload], args.output)
        print(print_console_summary(results))
        print(f"\nReport written to {artifacts['report_html']}")
        return 0

    if args.command == "csv":
        workload = load_workload_csv(
            args.path,
            workload_name=args.name,
            description=args.description,
        )
        results = {workload.name: evaluate_workload(workload)}
        artifacts = write_suite_artifacts(results, [workload], args.output)
        print(print_console_summary(results))
        print(f"\nReport written to {artifacts['report_html']}")
        print(f"Averages written to {artifacts['averages_csv']}")
        return 0

    if args.command == "suite":
        results = evaluate_suite(workloads)
        artifacts = write_suite_artifacts(results, workloads, args.output)
        print(print_console_summary(results))
        print(f"\nReport written to {artifacts['report_html']}")
        return 0

    parser.error("unknown command")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

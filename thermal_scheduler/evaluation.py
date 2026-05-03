from __future__ import annotations

import csv
import json
from pathlib import Path

from .benchmarks import build_benchmark_suite
from .models import ScheduleResult, Workload
from .scheduler import BaselineScheduler, TemperatureAwareScheduler
from .visualization import write_html_report


def evaluate_workload(workload: Workload) -> list[ScheduleResult]:
    schedulers = [BaselineScheduler(), TemperatureAwareScheduler()]
    return [scheduler.schedule(workload) for scheduler in schedulers]


def evaluate_suite(workloads: list[Workload] | None = None) -> dict[str, list[ScheduleResult]]:
    selected_workloads = workloads or build_benchmark_suite()
    results: dict[str, list[ScheduleResult]] = {}
    for workload in selected_workloads:
        results[workload.name] = evaluate_workload(workload)
    return results


def compute_scheduler_averages(
    workload_results: dict[str, list[ScheduleResult]],
) -> list[dict[str, float | int | str]]:
    grouped: dict[str, list[ScheduleResult]] = {}
    for results in workload_results.values():
        for result in results:
            grouped.setdefault(result.scheduler_name, []).append(result)

    averages: list[dict[str, float | int | str]] = []
    for scheduler_name in sorted(grouped):
        rows = grouped[scheduler_name]
        count = len(rows)
        averages.append(
            {
                "scheduler": scheduler_name,
                "workload_count": count,
                "average_cycles": round(sum(row.total_cycles for row in rows) / count, 3),
                "average_peak_temperature": round(
                    sum(row.peak_temperature for row in rows) / count, 3
                ),
                "average_temperature": round(
                    sum(row.average_temperature for row in rows) / count, 3
                ),
                "average_total_energy": round(sum(row.total_energy for row in rows) / count, 3),
                "average_throttle_events": round(
                    sum(row.throttle_events for row in rows) / count, 3
                ),
                "average_final_temperature": round(
                    sum(row.final_temperature for row in rows) / count, 3
                ),
            }
        )
    return averages


def write_suite_artifacts(
    workload_results: dict[str, list[ScheduleResult]],
    workloads: list[Workload],
    output_dir: Path,
) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    summary_json_path = output_dir / "summary.json"
    summary_csv_path = output_dir / "summary.csv"
    averages_csv_path = output_dir / "averages.csv"
    html_path = output_dir / "report.html"

    summary_payload = []
    grouped_workloads = {workload.name: workload for workload in workloads}
    for workload_name, results in workload_results.items():
        for result in results:
            summary_payload.append(
                {
                    "workload": workload_name,
                    "description": grouped_workloads[workload_name].description,
                    "scheduler": result.scheduler_name,
                    "total_cycles": result.total_cycles,
                    "peak_temperature": round(result.peak_temperature, 3),
                    "average_temperature": round(result.average_temperature, 3),
                    "total_energy": round(result.total_energy, 3),
                    "throttle_events": result.throttle_events,
                    "final_temperature": round(result.final_temperature, 3),
                }
            )

    averages_payload = compute_scheduler_averages(workload_results)

    summary_json_path.write_text(
        json.dumps({"results": summary_payload, "averages": averages_payload}, indent=2),
        encoding="utf-8",
    )
    with summary_csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "workload",
                "description",
                "scheduler",
                "total_cycles",
                "peak_temperature",
                "average_temperature",
                "total_energy",
                "throttle_events",
                "final_temperature",
            ],
        )
        writer.writeheader()
        writer.writerows(summary_payload)

    with averages_csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "scheduler",
                "workload_count",
                "average_cycles",
                "average_peak_temperature",
                "average_temperature",
                "average_total_energy",
                "average_throttle_events",
                "average_final_temperature",
            ],
        )
        writer.writeheader()
        writer.writerows(averages_payload)

    write_html_report(output_path=html_path, workload_results=workload_results, workloads=grouped_workloads)
    return {
        "summary_json": summary_json_path,
        "summary_csv": summary_csv_path,
        "averages_csv": averages_csv_path,
        "report_html": html_path,
    }


def print_console_summary(workload_results: dict[str, list[ScheduleResult]]) -> str:
    lines = []
    for workload_name, results in workload_results.items():
        lines.append(workload_name)
        for result in results:
            lines.append(
                "  "
                f"{result.scheduler_name:<18} cycles={result.total_cycles:<4} "
                f"peak_temp={result.peak_temperature:>6.2f}C "
                f"energy={result.total_energy:>7.2f} "
                f"throttle_events={result.throttle_events}"
            )
    averages = compute_scheduler_averages(workload_results)
    if averages:
        lines.append("")
        lines.append("averages")
        for row in averages:
            lines.append(
                "  "
                f"{row['scheduler']:<18} avg_cycles={row['average_cycles']:<6} "
                f"avg_peak_temp={row['average_peak_temperature']:>6.2f}C "
                f"avg_energy={row['average_total_energy']:>7.2f} "
                f"avg_throttle_events={row['average_throttle_events']}"
            )
    return "\n".join(lines)

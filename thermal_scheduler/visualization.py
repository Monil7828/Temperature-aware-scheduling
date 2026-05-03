from __future__ import annotations

import html
from pathlib import Path

from .models import ScheduleResult, Workload


def write_html_report(
    output_path: Path,
    workload_results: dict[str, list[ScheduleResult]],
    workloads: dict[str, Workload],
) -> None:
    sections = []
    for workload_name, results in workload_results.items():
        sections.append(_render_workload_section(workloads[workload_name], results))

    document = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Temperature-Aware Scheduler Report</title>
  <style>
    :root {{
      --bg: #f7f4ee;
      --panel: #fffaf2;
      --ink: #1f2933;
      --muted: #52606d;
      --accent: #d97706;
      --accent2: #0f766e;
      --border: #e8dcc8;
    }}
    body {{
      margin: 0;
      font-family: Georgia, "Times New Roman", serif;
      background: linear-gradient(180deg, #f3eadb 0%, var(--bg) 28%, #fff 100%);
      color: var(--ink);
    }}
    main {{
      max-width: 1100px;
      margin: 0 auto;
      padding: 40px 24px 72px;
    }}
    h1, h2 {{
      margin: 0 0 12px;
      letter-spacing: 0;
    }}
    p {{
      color: var(--muted);
      line-height: 1.5;
    }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 20px;
      margin-top: 20px;
      box-shadow: 0 18px 40px rgba(80, 61, 42, 0.06);
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin-top: 12px;
    }}
    th, td {{
      text-align: left;
      padding: 10px 8px;
      border-bottom: 1px solid var(--border);
      font-size: 14px;
    }}
    .meta {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 12px;
      margin-top: 16px;
    }}
    .metric {{
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px;
      background: rgba(255, 255, 255, 0.72);
    }}
    .metric strong {{
      display: block;
      font-size: 13px;
      color: var(--muted);
      font-weight: normal;
    }}
    .metric span {{
      display: block;
      margin-top: 6px;
      font-size: 24px;
    }}
    .legend {{
      display: flex;
      gap: 16px;
      margin-top: 10px;
      font-size: 13px;
      color: var(--muted);
    }}
    .legend span::before {{
      content: "";
      display: inline-block;
      width: 10px;
      height: 10px;
      margin-right: 8px;
      border-radius: 999px;
      vertical-align: middle;
    }}
    .legend .baseline::before {{ background: var(--accent); }}
    .legend .thermal::before {{ background: var(--accent2); }}
    code {{
      background: rgba(15, 118, 110, 0.08);
      border-radius: 4px;
      padding: 2px 6px;
    }}
  </style>
</head>
<body>
  <main>
    <h1>LLVM Temperature-Aware Scheduler Prototype</h1>
    <p>This report compares a baseline critical-path scheduler against a temperature-aware scheduler with an inversion-zone heuristic and DVFS throttling.</p>
    {''.join(sections)}
  </main>
</body>
</html>
"""
    output_path.write_text(document, encoding="utf-8")


def _render_workload_section(workload: Workload, results: list[ScheduleResult]) -> str:
    baseline = next(result for result in results if result.scheduler_name == "baseline")
    thermal = next(result for result in results if result.scheduler_name == "temperature-aware")
    chart = _render_temperature_chart(results)

    cycle_delta = thermal.total_cycles - baseline.total_cycles
    energy_delta = thermal.total_energy - baseline.total_energy
    peak_delta = thermal.peak_temperature - baseline.peak_temperature

    rows = []
    for result in results:
        rows.append(
            "<tr>"
            f"<td>{html.escape(result.scheduler_name)}</td>"
            f"<td>{result.total_cycles}</td>"
            f"<td>{result.peak_temperature:.2f} C</td>"
            f"<td>{result.average_temperature:.2f} C</td>"
            f"<td>{result.total_energy:.2f}</td>"
            f"<td>{result.throttle_events}</td>"
            "</tr>"
        )

    return (
        '<section class="panel">'
        f"<h2>{html.escape(workload.name)}</h2>"
        f"<p>{html.escape(workload.description)}</p>"
        '<div class="meta">'
        f'<div class="metric"><strong>Instructions</strong><span>{len(workload.instructions)}</span></div>'
        f'<div class="metric"><strong>Cycle Delta</strong><span>{cycle_delta:+d}</span></div>'
        f'<div class="metric"><strong>Peak Temp Delta</strong><span>{peak_delta:+.2f} C</span></div>'
        f'<div class="metric"><strong>Energy Delta</strong><span>{energy_delta:+.2f}</span></div>'
        "</div>"
        '<div class="legend"><span class="baseline">baseline</span><span class="thermal">temperature-aware</span></div>'
        f"{chart}"
        "<table>"
        "<thead><tr><th>Scheduler</th><th>Total cycles</th><th>Peak temp</th><th>Average temp</th><th>Total energy</th><th>Throttle events</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody>"
        "</table>"
        "</section>"
    )


def _render_temperature_chart(results: list[ScheduleResult]) -> str:
    width = 980
    height = 280
    padding = 32
    x_max = max(len(result.temperature_trace) for result in results)
    y_max = max(max(result.temperature_trace) for result in results) + 4.0
    y_min = min(min(result.temperature_trace) for result in results) - 4.0
    if x_max <= 1:
        x_max = 2

    palette = {
        "baseline": "#d97706",
        "temperature-aware": "#0f766e",
    }

    polylines = []
    for result in results:
        points = []
        for index, temperature in enumerate(result.temperature_trace):
            x = padding + (index / (x_max - 1)) * (width - padding * 2)
            y = height - padding - ((temperature - y_min) / (y_max - y_min)) * (height - padding * 2)
            points.append(f"{x:.2f},{y:.2f}")
        polylines.append(
            f'<polyline fill="none" stroke="{palette[result.scheduler_name]}" '
            f'stroke-width="3" points="{" ".join(points)}" />'
        )

    grid_lines = []
    for fraction in (0.0, 0.25, 0.5, 0.75, 1.0):
        y = padding + fraction * (height - padding * 2)
        label = y_max - fraction * (y_max - y_min)
        grid_lines.append(
            f'<line x1="{padding}" y1="{y:.2f}" x2="{width - padding}" y2="{y:.2f}" stroke="#d9cbb5" stroke-width="1" />'
            f'<text x="4" y="{y + 4:.2f}" fill="#52606d" font-size="12">{label:.1f}</text>'
        )

    return (
        f'<svg viewBox="0 0 {width} {height}" width="100%" height="280" role="img" aria-label="Temperature chart">'
        f'{"".join(grid_lines)}'
        f'<line x1="{padding}" y1="{height - padding}" x2="{width - padding}" y2="{height - padding}" stroke="#8b6f47" stroke-width="1.5" />'
        f'{"".join(polylines)}'
        "</svg>"
    )


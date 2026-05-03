from __future__ import annotations

import csv
from pathlib import Path

from .models import Instruction, Workload


def load_workload_csv(
    csv_path: Path,
    *,
    workload_name: str | None = None,
    description: str | None = None,
) -> Workload:
    instructions: list[Instruction] = []
    with csv_path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        expected = {"name", "opcode", "latency", "deps", "comment"}
        missing = expected.difference(reader.fieldnames or [])
        if missing:
            joined = ", ".join(sorted(missing))
            raise ValueError(f"CSV file {csv_path} is missing required columns: {joined}")

        for row_number, row in enumerate(reader, start=2):
            name = (row.get("name") or "").strip()
            opcode = (row.get("opcode") or "").strip().upper()
            latency_text = (row.get("latency") or "").strip()
            deps_text = (row.get("deps") or "").strip()
            comment = (row.get("comment") or "").strip()

            if not name:
                raise ValueError(f"row {row_number} in {csv_path} is missing a name")
            if not opcode:
                raise ValueError(f"row {row_number} in {csv_path} is missing an opcode")
            if not latency_text:
                raise ValueError(f"row {row_number} in {csv_path} is missing a latency")

            try:
                latency = int(latency_text)
            except ValueError as exc:
                raise ValueError(
                    f"row {row_number} in {csv_path} has invalid latency {latency_text!r}"
                ) from exc

            deps = tuple(token.strip() for token in deps_text.split("|") if token.strip())
            instructions.append(
                Instruction(
                    name=name,
                    opcode=opcode,
                    latency=latency,
                    deps=deps,
                    comment=comment,
                )
            )

    if not instructions:
        raise ValueError(f"CSV file {csv_path} did not contain any instructions")

    resolved_name = workload_name or csv_path.stem
    resolved_description = description or f"CSV-defined workload loaded from {csv_path.name}"
    return Workload(name=resolved_name, instructions=instructions, description=resolved_description)


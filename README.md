# LLVM Temperature-Aware Instruction Scheduler

This repository is a full research prototype for a temperature-aware instruction scheduler inspired by LLVM's machine scheduling pipeline.

It ships in two layers:

1. A runnable Python simulator that models instruction DAG scheduling, power, temperature, and DVFS.
2. An LLVM integration scaffold that shows how to plug a custom `MachineSchedStrategy` into a real backend.

The Python prototype runs in this workspace today. The LLVM code is the bridge you would carry into an LLVM source tree or target backend once you have a local LLVM build.

## Quick start

Run the full synthetic benchmark suite:

```powershell
python -m thermal_scheduler.cli suite --output artifacts/latest
```

Run one workload:

```powershell
python -m thermal_scheduler.cli workload matrix_tile --output artifacts/latest
```

Run a workload from a CSV input file:

```powershell
python -m thermal_scheduler.cli csv benchmarks/csv/sample_51_instruction_workload.csv --output artifacts/csv-demo
```

List workloads:

```powershell
python -m thermal_scheduler.cli list
```

Run tests:

```powershell
python -m unittest discover -s tests -v
```

## What the prototype includes

- A discrete RC-style thermal model
- A DVFS controller with hysteresis
- A baseline scheduler that favors critical-path progress
- A temperature-aware scheduler that tries to warm into an inversion zone without crossing thermal limits
- Synthetic workloads that mimic matrix, reduction, and sort-like scheduling pressure
- CSV-defined workloads with instruction-level dependencies
- HTML, JSON, and CSV evaluation artifacts
- LLVM scheduler hook scaffolding for `MachineSchedStrategy`

## Repository layout

- [thermal_scheduler/cli.py](</C:/Users/monil/OneDrive/Documents/New project/thermal_scheduler/cli.py>) exposes the command-line interface.
- [thermal_scheduler/scheduler.py](</C:/Users/monil/OneDrive/Documents/New project/thermal_scheduler/scheduler.py>) contains the baseline and temperature-aware schedulers.
- [thermal_scheduler/thermal.py](</C:/Users/monil/OneDrive/Documents/New project/thermal_scheduler/thermal.py>) defines the thermal and DVFS models.
- [thermal_scheduler/benchmarks.py](</C:/Users/monil/OneDrive/Documents/New project/thermal_scheduler/benchmarks.py>) builds the benchmark suite.
- [thermal_scheduler/csv_io.py](</C:/Users/monil/OneDrive/Documents/New project/thermal_scheduler/csv_io.py>) loads workloads from CSV input files.
- [thermal_scheduler/visualization.py](</C:/Users/monil/OneDrive/Documents/New project/thermal_scheduler/visualization.py>) writes the HTML report.
- [llvm/ThermalMachineScheduler.h](</C:/Users/monil/OneDrive/Documents/New project/llvm/ThermalMachineScheduler.h>) and [llvm/ThermalMachineScheduler.cpp](</C:/Users/monil/OneDrive/Documents/New project/llvm/ThermalMachineScheduler.cpp>) show the LLVM-side scheduler hook.
- [docs/llvm-integration.md](</C:/Users/monil/OneDrive/Documents/New project/docs/llvm-integration.md>) explains how to port the scaffold into a real LLVM build.

## Research model

The core heuristic is:

```text
score = critical_path_priority + thermal_reward - thermal_penalty
```

The temperature-aware scheduler behaves like this:

- Below the inversion zone, it prefers hotter instructions to warm the core.
- Inside the inversion zone, it tries to stay near the center of the range.
- Near the DVFS or thermal limit, it backs off toward cooler instructions.

This is still a research prototype, so the thermal values are estimated rather than hardware-calibrated. The project is designed to make the scheduling logic easy to inspect and modify.

## CSV input format

You can define a workload in CSV with these columns:

- `name`
- `opcode`
- `latency`
- `deps`
- `comment`

Dependencies in `deps` are separated with `|`, for example:

```text
name,opcode,latency,deps,comment
mul0,MUL,4,load_a0|load_b0,hot multiply
```

The repository includes a ready-made input file with 51 instructions:

- [sample_51_instruction_workload.csv](</C:/Users/monil/OneDrive/Documents/New project/benchmarks/csv/sample_51_instruction_workload.csv>)

When you run the simulator on a CSV workload, it now writes:

- `summary.csv`: per-run results
- `averages.csv`: average output metrics per scheduler
- `summary.json`: per-run results plus averages
- `report.html`: visualization report

## LLVM path

The runnable Python model is the fast iteration layer.

The LLVM path is:

1. Build LLVM with assertions and debug symbols.
2. Add the scheduler files in `llvm/` to a backend or codegen library.
3. Hook `createMachineScheduler()` in your target.
4. Compare `-misched=converge` against the thermal scheduler on real MIR or codegen traces.

More detail lives in [docs/llvm-integration.md](</C:/Users/monil/OneDrive/Documents/New project/docs/llvm-integration.md>).

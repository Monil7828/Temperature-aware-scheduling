# Methodology

This prototype is intentionally split into a simulation layer and an LLVM integration layer.

## Why the simulation exists

LLVM backend work has a long edit-build-debug cycle. The Python simulator lets you iterate quickly on:

- opcode power assignments
- RC thermal parameters
- DVFS thresholds
- candidate scoring rules

That means you can debug the idea before you spend time fighting backend plumbing.

## Scheduling model

The simulator uses single-issue list scheduling over a dependency DAG.

Each cycle:

1. The scheduler computes the ready set.
2. It applies a heuristic to choose the next instruction.
3. The power of active instructions drives the thermal update.
4. A DVFS controller may reduce effective frequency when the temperature crosses the throttle threshold.

This is simple enough to reason about but rich enough to show:

- ordering changes
- temperature trajectory changes
- thermal-limit behavior
- cycle and energy tradeoffs

## Limits

This repo does not claim cycle-accurate hardware modeling.

It does not currently model:

- superscalar issue
- register pressure
- cache behavior
- target-specific execution resources
- calibrated power tables from silicon measurements

Those are exactly the places where the LLVM scaffold becomes useful.


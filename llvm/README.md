# LLVM Scheduler Scaffold

The files in this directory are not meant to replace LLVM's in-tree build. They are a reference scaffold showing how the research prototype maps onto the backend scheduler.

## Intended use

1. Copy these files into an LLVM backend or a local experiment branch.
2. Adjust includes and build rules to match your target.
3. Hook `createThermalMachineScheduler()` from your target machine.
4. Replace the placeholder opcode-power logic with target-aware values.

## Design choice

The scaffold implements a custom `MachineSchedStrategy` because that is the right layer for temperature-aware candidate selection. A separate IR pass would be too early and too detached from machine scheduling decisions.


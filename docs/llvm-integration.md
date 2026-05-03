# LLVM Integration Notes

This project's Python prototype is the fast iteration layer. The files in [llvm/](</C:/Users/monil/OneDrive/Documents/New project/llvm>) are the bridge into a real LLVM backend.

## Best hook point

Use a custom `MachineSchedStrategy` inside LLVM's machine scheduler rather than trying to reorder instructions in a late generic pass.

The key LLVM concepts are:

- `MachineScheduler`
- `MachineSchedStrategy`
- `ScheduleDAGMI`
- target hook `createMachineScheduler()`

## Files to study in LLVM

Inside a real LLVM tree, study these first:

- `llvm/include/llvm/CodeGen/MachineScheduler.h`
- `llvm/lib/CodeGen/MachineScheduler.cpp`
- `llvm/include/llvm/CodeGen/ScheduleDAGInstrs.h`
- `llvm/lib/CodeGen/ScheduleDAGInstrs.cpp`

## Recommended bring-up order

1. Build LLVM and Clang with assertions and debug info.
2. Start from pre-register-allocation scheduling only.
3. Add a target hook that returns the thermal scheduler.
4. Make the first version conservative: use coarse opcode power buckets and a small heuristic.
5. Validate with MIR traces before tuning the math.

## Typical target hook

In a target machine or subtarget hook, return a `ScheduleDAGMI` instance using the thermal strategy:

```cpp
std::unique_ptr<ScheduleDAGInstrs>
MyTargetMachine::createMachineScheduler(MachineSchedContext *C) const {
  return createThermalMachineScheduler(C);
}
```

## Suggested debug workflow

- use a debug build
- dump machine scheduling traces
- compare default scheduler against the thermal scheduler on the same MIR
- log ready-set choices, projected power, projected temperature, and throttle events

## What still needs real LLVM work

The scaffold in this repo is intentionally lightweight. In a full LLVM implementation you will still want to:

- pull opcode power data from a target-aware table
- account for resource pressure and register pressure
- decide whether to model top-down, bottom-up, or bidirectional scheduling
- plumb tuning flags for thermal thresholds
- benchmark on real workloads


#ifndef LLVM_EXPERIMENTAL_THERMALMACHINESCHEDULER_H
#define LLVM_EXPERIMENTAL_THERMALMACHINESCHEDULER_H

#include "llvm/CodeGen/MachineScheduler.h"
#include "llvm/CodeGen/ScheduleDAGInstrs.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/Support/MathExtras.h"

#include <memory>

namespace llvm {

struct ThermalSchedConfig {
  float AmbientTemperature = 35.0f;
  float InitialTemperature = 35.0f;
  float HeatingAlpha = 1.15f;
  float CoolingBeta = 0.09f;
  float InversionLow = 60.0f;
  float InversionHigh = 76.0f;
  float CriticalTemperature = 86.0f;
  float ThrottleTemperature = 82.0f;
  float RecoveryTemperature = 72.0f;
  float ThrottledFrequency = 0.65f;
};

class ThermalSchedStrategy final : public MachineSchedStrategy {
public:
  explicit ThermalSchedStrategy(MachineSchedContext *C,
                                ThermalSchedConfig Config = {});

  void initialize(ScheduleDAGMI *DAG) override;
  void registerRoots() override;
  SUnit *pickNode(bool &IsTopNode) override;
  void schedNode(SUnit *SU, bool IsTopNode) override;
  void releaseTopNode(SUnit *SU) override;
  void releaseBottomNode(SUnit *SU) override;

private:
  float basePriority(const SUnit *SU) const;
  float estimateOpcodePower(const MachineInstr &MI) const;
  float nextTemperature(float Current, float CyclePower) const;
  float effectiveFrequency() const;
  bool isSchedulable(const SUnit *SU) const;

  MachineSchedContext *Context;
  ScheduleDAGMI *Dag;
  SmallVector<SUnit *, 32> ReadyQ;
  ThermalSchedConfig Config;
  float CurrentTemperature;
  bool Throttled;
};

std::unique_ptr<ScheduleDAGInstrs>
createThermalMachineScheduler(MachineSchedContext *C);

} // namespace llvm

#endif


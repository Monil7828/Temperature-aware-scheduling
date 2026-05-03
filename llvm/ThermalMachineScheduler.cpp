#include "ThermalMachineScheduler.h"

#include "llvm/CodeGen/MachineInstr.h"
#include "llvm/CodeGen/TargetInstrInfo.h"

#include <algorithm>

using namespace llvm;

ThermalSchedStrategy::ThermalSchedStrategy(MachineSchedContext *C,
                                           ThermalSchedConfig Config)
    : Context(C), Dag(nullptr), Config(Config),
      CurrentTemperature(Config.InitialTemperature), Throttled(false) {}

void ThermalSchedStrategy::initialize(ScheduleDAGMI *SchedulerDag) {
  Dag = SchedulerDag;
  ReadyQ.clear();
  CurrentTemperature = Config.InitialTemperature;
  Throttled = false;
}

void ThermalSchedStrategy::registerRoots() {
  ReadyQ.clear();
}

SUnit *ThermalSchedStrategy::pickNode(bool &IsTopNode) {
  IsTopNode = false;
  if (ReadyQ.empty())
    return nullptr;

  auto Best = std::max_element(ReadyQ.begin(), ReadyQ.end(),
                               [&](const SUnit *Left, const SUnit *Right) {
    const float LeftPower = estimateOpcodePower(*Left->getInstr());
    const float RightPower = estimateOpcodePower(*Right->getInstr());
    const float LeftTemp = nextTemperature(CurrentTemperature, LeftPower);
    const float RightTemp = nextTemperature(CurrentTemperature, RightPower);

    auto Score = [&](const SUnit *SU, float ProjectedTemp,
                     float Power) -> float {
      float Result = basePriority(SU);
      if (ProjectedTemp < Config.InversionLow)
        Result += Power * 2.5f;
      else if (ProjectedTemp <= Config.InversionHigh)
        Result += 10.0f;
      else if (ProjectedTemp < Config.CriticalTemperature)
        Result -= (ProjectedTemp - Config.InversionHigh) * 2.0f;
      else
        Result -= 40.0f + (ProjectedTemp - Config.CriticalTemperature) * 6.0f;
      if (ProjectedTemp >= Config.ThrottleTemperature)
        Result -= 20.0f;
      return Result;
    };

    return Score(Left, LeftTemp, LeftPower) < Score(Right, RightTemp, RightPower);
  });

  SUnit *Selected = *Best;
  ReadyQ.erase(Best);
  return Selected;
}

void ThermalSchedStrategy::schedNode(SUnit *SU, bool IsTopNode) {
  const MachineInstr *MI = SU->getInstr();
  const float Power = estimateOpcodePower(*MI);
  CurrentTemperature = nextTemperature(CurrentTemperature, Power);

  if (Throttled) {
    if (CurrentTemperature <= Config.RecoveryTemperature)
      Throttled = false;
  } else if (CurrentTemperature >= Config.ThrottleTemperature) {
    Throttled = true;
  }
}

void ThermalSchedStrategy::releaseTopNode(SUnit *SU) {
  if (isSchedulable(SU))
    ReadyQ.push_back(SU);
}

void ThermalSchedStrategy::releaseBottomNode(SUnit *SU) {
  if (isSchedulable(SU))
    ReadyQ.push_back(SU);
}

float ThermalSchedStrategy::basePriority(const SUnit *SU) const {
  const float Height = static_cast<float>(SU->getHeight());
  const float Depth = static_cast<float>(SU->getDepth());
  const float Latency = static_cast<float>(SU->Latency);
  return Height * 10.0f + Depth * 2.0f + Latency * 2.0f;
}

float ThermalSchedStrategy::estimateOpcodePower(const MachineInstr &MI) const {
  const unsigned Opcode = MI.getOpcode();
  switch (Opcode) {
  default:
    return 1.0f;
  }
}

float ThermalSchedStrategy::nextTemperature(float Current,
                                            float CyclePower) const {
  const float Heating = CyclePower * Config.HeatingAlpha * effectiveFrequency();
  const float Cooling =
      (Current - Config.AmbientTemperature) * Config.CoolingBeta;
  const float Next = Current + Heating - Cooling;
  return std::max(Next, Config.AmbientTemperature);
}

float ThermalSchedStrategy::effectiveFrequency() const {
  return Throttled ? Config.ThrottledFrequency : 1.0f;
}

bool ThermalSchedStrategy::isSchedulable(const SUnit *SU) const {
  return SU && !SU->isScheduled;
}

std::unique_ptr<ScheduleDAGInstrs>
llvm::createThermalMachineScheduler(MachineSchedContext *C) {
  return std::make_unique<ScheduleDAGMILive>(
      C, std::make_unique<ThermalSchedStrategy>(C));
}


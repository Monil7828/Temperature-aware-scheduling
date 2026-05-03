from __future__ import annotations

import math
from dataclasses import dataclass

from .models import Instruction, ScheduleEntry, ScheduleResult, Workload
from .power import PowerModel
from .thermal import DvfsConfig, DvfsController, ThermalConfig, ThermalModel


@dataclass(slots=True)
class _ActiveInstruction:
    name: str
    remaining_cycles: int
    power: float


class BaseScheduler:
    def __init__(
        self,
        name: str,
        power_model: PowerModel | None = None,
        thermal_model: ThermalModel | None = None,
        dvfs_config: DvfsConfig | None = None,
    ) -> None:
        self.name = name
        self.power_model = power_model or PowerModel()
        self.thermal_model = thermal_model or ThermalModel()
        self.dvfs_config = dvfs_config or DvfsConfig()

    def schedule(self, workload: Workload) -> ScheduleResult:
        if workload.issue_width != 1:
            raise ValueError("this prototype currently models a single-issue machine")

        instruction_map = workload.instruction_map()
        successors = {instruction.name: [] for instruction in workload.instructions}
        for instruction in workload.instructions:
            for dependency in instruction.deps:
                successors[dependency].append(instruction.name)

        critical_path = self._compute_critical_path(instruction_map, successors)

        active: list[_ActiveInstruction] = []
        unscheduled = {instruction.name for instruction in workload.instructions}
        completed: set[str] = set()
        temperature = self.thermal_model.config.initial_temperature
        dvfs_controller = DvfsController(self.dvfs_config)

        entries: list[ScheduleEntry] = []
        temperature_trace: list[float] = []
        power_trace: list[float] = []
        frequency_trace: list[float] = []

        peak_temperature = temperature
        total_energy = 0.0
        throttle_events = 0
        previous_throttle_state = False
        current_cycle = 0

        while unscheduled or active:
            ready = [
                instruction_map[name]
                for name in sorted(unscheduled)
                if all(dependency in completed for dependency in instruction_map[name].deps)
            ]

            if not ready and not active:
                raise ValueError(f"workload {workload.name!r} contains a cycle in its dependency graph")

            frequency = dvfs_controller.frequency_for(temperature)
            if dvfs_controller.throttled and not previous_throttle_state:
                throttle_events += 1
            previous_throttle_state = dvfs_controller.throttled

            candidate = None
            candidate_score = 0.0
            active_power = sum(item.power for item in active)

            if ready:
                candidate, candidate_score = self._select_candidate(
                    ready=ready,
                    active_power=active_power,
                    current_temperature=temperature,
                    frequency=frequency,
                    critical_path=critical_path,
                    successors=successors,
                )
                base_power = self.power_model.power_for(candidate)
                scaled_power = base_power * frequency
                effective_latency = max(1, math.ceil(candidate.latency / frequency))
                active.append(
                    _ActiveInstruction(
                        name=candidate.name,
                        remaining_cycles=effective_latency,
                        power=scaled_power,
                    )
                )
                unscheduled.remove(candidate.name)
            else:
                scaled_power = 0.0
                effective_latency = 0

            cycle_power = max(sum(item.power for item in active), self.thermal_model.config.idle_power)
            next_temperature = self.thermal_model.next_temperature(temperature, cycle_power)
            total_energy += cycle_power

            if candidate is not None:
                entries.append(
                    ScheduleEntry(
                        name=candidate.name,
                        opcode=candidate.opcode,
                        issue_cycle=current_cycle,
                        finish_cycle=current_cycle + effective_latency,
                        base_latency=candidate.latency,
                        effective_latency=effective_latency,
                        power=scaled_power,
                        frequency=frequency,
                        temperature_before=temperature,
                        temperature_after=next_temperature,
                        score=candidate_score,
                    )
                )

            peak_temperature = max(peak_temperature, next_temperature)
            temperature_trace.append(next_temperature)
            power_trace.append(cycle_power)
            frequency_trace.append(frequency)

            remaining_active: list[_ActiveInstruction] = []
            for item in active:
                item.remaining_cycles -= 1
                if item.remaining_cycles == 0:
                    completed.add(item.name)
                else:
                    remaining_active.append(item)
            active = remaining_active

            temperature = next_temperature
            current_cycle += 1

        average_temperature = sum(temperature_trace) / max(len(temperature_trace), 1)
        return ScheduleResult(
            workload_name=workload.name,
            scheduler_name=self.name,
            entries=entries,
            total_cycles=current_cycle,
            peak_temperature=peak_temperature,
            average_temperature=average_temperature,
            total_energy=total_energy,
            throttle_events=throttle_events,
            final_temperature=temperature,
            temperature_trace=temperature_trace,
            power_trace=power_trace,
            frequency_trace=frequency_trace,
        )

    def _base_priority(
        self,
        instruction: Instruction,
        critical_path: dict[str, int],
        successors: dict[str, list[str]],
    ) -> float:
        return (
            critical_path[instruction.name] * 10.0
            + instruction.latency * 2.0
            + len(successors[instruction.name]) * 1.5
        )

    def _select_candidate(
        self,
        ready: list[Instruction],
        active_power: float,
        current_temperature: float,
        frequency: float,
        critical_path: dict[str, int],
        successors: dict[str, list[str]],
    ) -> tuple[Instruction, float]:
        raise NotImplementedError

    def _compute_critical_path(
        self,
        instruction_map: dict[str, Instruction],
        successors: dict[str, list[str]],
    ) -> dict[str, int]:
        memo: dict[str, int] = {}

        def visit(name: str) -> int:
            if name in memo:
                return memo[name]
            instruction = instruction_map[name]
            next_height = 0
            if successors[name]:
                next_height = max(visit(successor) for successor in successors[name])
            memo[name] = instruction.latency + next_height
            return memo[name]

        for name in instruction_map:
            visit(name)
        return memo

    def _forecast_temperature(
        self,
        current_temperature: float,
        cycle_power: float,
        steps: int,
    ) -> float:
        predicted = current_temperature
        for _ in range(max(steps, 1)):
            predicted = self.thermal_model.next_temperature(predicted, cycle_power)
        return predicted


class BaselineScheduler(BaseScheduler):
    def __init__(
        self,
        power_model: PowerModel | None = None,
        thermal_model: ThermalModel | None = None,
        dvfs_config: DvfsConfig | None = None,
    ) -> None:
        super().__init__(
            name="baseline",
            power_model=power_model,
            thermal_model=thermal_model,
            dvfs_config=dvfs_config,
        )

    def _select_candidate(
        self,
        ready: list[Instruction],
        active_power: float,
        current_temperature: float,
        frequency: float,
        critical_path: dict[str, int],
        successors: dict[str, list[str]],
    ) -> tuple[Instruction, float]:
        best_instruction = ready[0]
        best_score = float("-inf")
        for instruction in ready:
            score = self._base_priority(instruction, critical_path, successors)
            score += self.power_model.power_for(instruction) * 0.4
            if score > best_score or (score == best_score and instruction.name < best_instruction.name):
                best_instruction = instruction
                best_score = score
        return best_instruction, best_score


class TemperatureAwareScheduler(BaseScheduler):
    def __init__(
        self,
        power_model: PowerModel | None = None,
        thermal_model: ThermalModel | None = None,
        dvfs_config: DvfsConfig | None = None,
    ) -> None:
        super().__init__(
            name="temperature-aware",
            power_model=power_model,
            thermal_model=thermal_model,
            dvfs_config=dvfs_config,
        )

    def _select_candidate(
        self,
        ready: list[Instruction],
        active_power: float,
        current_temperature: float,
        frequency: float,
        critical_path: dict[str, int],
        successors: dict[str, list[str]],
    ) -> tuple[Instruction, float]:
        best_instruction = ready[0]
        best_score = float("-inf")
        config = self.thermal_model.config
        zone_center = self.thermal_model.zone_center()
        zone_half_width = max((config.inversion_high - config.inversion_low) / 2.0, 0.5)

        for instruction in ready:
            power = self.power_model.power_for(instruction) * frequency
            effective_latency = max(1, math.ceil(instruction.latency / frequency))
            projected_power = max(active_power + power, config.idle_power)
            projected_temperature = self.thermal_model.next_temperature(current_temperature, projected_power)
            forecast_temperature = self._forecast_temperature(
                current_temperature=current_temperature,
                cycle_power=projected_power,
                steps=min(effective_latency, 4),
            )

            score = self._base_priority(instruction, critical_path, successors)
            if forecast_temperature < config.inversion_low:
                score += power * 2.5
            elif forecast_temperature <= config.inversion_high:
                score += 12.0 - (abs(forecast_temperature - zone_center) / zone_half_width) * 6.0
            elif forecast_temperature < config.critical_temperature:
                score -= (forecast_temperature - config.inversion_high) * 3.2
            else:
                score -= 40.0 + (forecast_temperature - config.critical_temperature) * 8.0

            if projected_temperature >= self.dvfs_config.throttle_temperature:
                score -= 20.0
            if forecast_temperature >= self.dvfs_config.throttle_temperature:
                score -= 26.0
            if current_temperature >= zone_center:
                score -= power * 1.6
            if projected_temperature >= config.absolute_limit:
                score -= 60.0

            if score > best_score or (score == best_score and instruction.name < best_instruction.name):
                best_instruction = instruction
                best_score = score

        return best_instruction, best_score

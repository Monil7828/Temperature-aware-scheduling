from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Instruction:
    name: str
    opcode: str
    latency: int
    deps: tuple[str, ...] = ()
    comment: str = ""


@dataclass(slots=True)
class Workload:
    name: str
    instructions: list[Instruction]
    description: str
    issue_width: int = 1

    def instruction_map(self) -> dict[str, Instruction]:
        mapping = {instruction.name: instruction for instruction in self.instructions}
        if len(mapping) != len(self.instructions):
            raise ValueError(f"workload {self.name!r} contains duplicate instruction names")
        return mapping


@dataclass(slots=True)
class ScheduleEntry:
    name: str
    opcode: str
    issue_cycle: int
    finish_cycle: int
    base_latency: int
    effective_latency: int
    power: float
    frequency: float
    temperature_before: float
    temperature_after: float
    score: float


@dataclass(slots=True)
class ScheduleResult:
    workload_name: str
    scheduler_name: str
    entries: list[ScheduleEntry]
    total_cycles: int
    peak_temperature: float
    average_temperature: float
    total_energy: float
    throttle_events: int
    final_temperature: float
    temperature_trace: list[float] = field(default_factory=list)
    power_trace: list[float] = field(default_factory=list)
    frequency_trace: list[float] = field(default_factory=list)


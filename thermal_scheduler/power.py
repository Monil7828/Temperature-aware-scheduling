from __future__ import annotations

from dataclasses import dataclass, field

from .models import Instruction


@dataclass(slots=True)
class PowerModel:
    opcode_power: dict[str, float] = field(
        default_factory=lambda: {
            "ADD": 0.9,
            "SUB": 0.9,
            "CMP": 0.7,
            "SHIFT": 1.0,
            "LOAD": 1.4,
            "STORE": 1.2,
            "MUL": 2.4,
            "FMA": 2.8,
            "DIV": 3.8,
            "SELECT": 1.0,
            "MINMAX": 1.6,
        }
    )
    fallback_power: float = 1.0

    def power_for(self, instruction: Instruction) -> float:
        return self.opcode_power.get(instruction.opcode.upper(), self.fallback_power)


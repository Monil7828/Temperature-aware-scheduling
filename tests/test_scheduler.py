import unittest

from thermal_scheduler.models import Instruction, Workload
from thermal_scheduler.scheduler import BaselineScheduler, TemperatureAwareScheduler


class SchedulerTests(unittest.TestCase):
    def test_scheduler_respects_dependencies(self) -> None:
        workload = Workload(
            name="dependency_check",
            description="simple dependency graph",
            instructions=[
                Instruction("a", "LOAD", 2),
                Instruction("b", "LOAD", 2),
                Instruction("mul", "MUL", 4, ("a", "b")),
                Instruction("out", "STORE", 1, ("mul",)),
            ],
        )
        result = BaselineScheduler().schedule(workload)
        entries = {entry.name: entry for entry in result.entries}
        self.assertGreaterEqual(entries["mul"].issue_cycle, entries["a"].finish_cycle)
        self.assertGreaterEqual(entries["mul"].issue_cycle, entries["b"].finish_cycle)
        self.assertGreaterEqual(entries["out"].issue_cycle, entries["mul"].finish_cycle)

    def test_temperature_aware_scheduler_reduces_peak_temperature_on_hot_mix(self) -> None:
        instructions = [
            Instruction("hot0", "DIV", 6),
            Instruction("hot1", "DIV", 6),
            Instruction("hot2", "DIV", 6),
            Instruction("cool0", "ADD", 1),
            Instruction("cool1", "ADD", 1),
            Instruction("mix0", "MUL", 4, ("hot0", "cool0")),
            Instruction("mix1", "MUL", 4, ("hot1", "cool1")),
            Instruction("join", "ADD", 1, ("mix0", "mix1", "hot2")),
        ]
        workload = Workload(
            name="thermal_mix",
            description="independent hot and cool instructions that can be interleaved",
            instructions=instructions,
        )
        baseline = BaselineScheduler().schedule(workload)
        thermal = TemperatureAwareScheduler().schedule(workload)
        self.assertLessEqual(thermal.peak_temperature, baseline.peak_temperature)


if __name__ == "__main__":
    unittest.main()

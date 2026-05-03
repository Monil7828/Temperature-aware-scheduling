import unittest
from pathlib import Path

from thermal_scheduler.csv_io import load_workload_csv
from thermal_scheduler.evaluation import compute_scheduler_averages
from thermal_scheduler.models import ScheduleResult


class CsvIoTests(unittest.TestCase):
    def test_load_workload_csv(self) -> None:
        temp_root = Path("artifacts/test-temp")
        temp_root.mkdir(parents=True, exist_ok=True)
        csv_path = temp_root / "mini.csv"
        csv_path.write_text(
            "name,opcode,latency,deps,comment\n"
            "a,LOAD,2,,first\n"
            "b,LOAD,2,,second\n"
            "c,MUL,4,a|b,combine\n",
            encoding="utf-8",
        )
        workload = load_workload_csv(csv_path)
        self.assertEqual(workload.name, "mini")
        self.assertEqual(len(workload.instructions), 3)
        self.assertEqual(workload.instructions[2].deps, ("a", "b"))

    def test_compute_scheduler_averages(self) -> None:
        averages = compute_scheduler_averages(
            {
                "w0": [
                    ScheduleResult("w0", "baseline", [], 10, 50.0, 45.0, 20.0, 1, 48.0),
                    ScheduleResult("w0", "temperature-aware", [], 12, 47.0, 43.0, 19.0, 1, 46.0),
                ],
                "w1": [
                    ScheduleResult("w1", "baseline", [], 14, 54.0, 46.0, 24.0, 0, 49.0),
                    ScheduleResult("w1", "temperature-aware", [], 16, 48.0, 42.0, 21.0, 0, 45.0),
                ],
            }
        )
        baseline = next(row for row in averages if row["scheduler"] == "baseline")
        self.assertEqual(baseline["workload_count"], 2)
        self.assertEqual(baseline["average_cycles"], 12.0)
        self.assertEqual(baseline["average_peak_temperature"], 52.0)

    def test_sample_csv_has_at_least_50_instructions(self) -> None:
        sample_path = Path("benchmarks/csv/sample_51_instruction_workload.csv")
        workload = load_workload_csv(sample_path)
        self.assertGreaterEqual(len(workload.instructions), 50)


if __name__ == "__main__":
    unittest.main()

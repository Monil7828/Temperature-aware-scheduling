import unittest

from thermal_scheduler.thermal import DvfsConfig, DvfsController, ThermalModel


class ThermalModelTests(unittest.TestCase):
    def test_temperature_rises_with_power(self) -> None:
        model = ThermalModel()
        cool = model.next_temperature(40.0, 0.2)
        hot = model.next_temperature(40.0, 5.0)
        self.assertGreater(hot, cool)

    def test_temperature_does_not_drop_below_ambient(self) -> None:
        model = ThermalModel()
        self.assertGreaterEqual(model.next_temperature(35.0, 0.0), model.config.ambient_temperature)

    def test_dvfs_hysteresis(self) -> None:
        controller = DvfsController(DvfsConfig())
        self.assertEqual(controller.frequency_for(50.0), 1.0)
        self.assertLess(controller.frequency_for(85.0), 1.0)
        self.assertLess(controller.frequency_for(78.0), 1.0)
        self.assertEqual(controller.frequency_for(70.0), 1.0)


if __name__ == "__main__":
    unittest.main()


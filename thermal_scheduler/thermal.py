from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class ThermalConfig:
    ambient_temperature: float = 35.0
    initial_temperature: float = 35.0
    heating_alpha: float = 1.15
    cooling_beta: float = 0.09
    idle_power: float = 0.2
    inversion_low: float = 60.0
    inversion_high: float = 76.0
    critical_temperature: float = 86.0
    absolute_limit: float = 92.0


@dataclass(slots=True)
class DvfsConfig:
    nominal_frequency: float = 1.0
    throttled_frequency: float = 0.65
    throttle_temperature: float = 82.0
    recovery_temperature: float = 72.0


class DvfsController:
    def __init__(self, config: DvfsConfig) -> None:
        self.config = config
        self.throttled = False

    def frequency_for(self, temperature: float) -> float:
        if self.throttled:
            if temperature <= self.config.recovery_temperature:
                self.throttled = False
        elif temperature >= self.config.throttle_temperature:
            self.throttled = True
        if self.throttled:
            return self.config.throttled_frequency
        return self.config.nominal_frequency


class ThermalModel:
    def __init__(self, config: ThermalConfig | None = None) -> None:
        self.config = config or ThermalConfig()

    def next_temperature(self, current_temperature: float, cycle_power: float) -> float:
        effective_power = max(cycle_power, self.config.idle_power)
        heating = effective_power * self.config.heating_alpha
        cooling = (current_temperature - self.config.ambient_temperature) * self.config.cooling_beta
        next_temperature = current_temperature + heating - cooling
        if next_temperature < self.config.ambient_temperature:
            return self.config.ambient_temperature
        return next_temperature

    def zone_center(self) -> float:
        return (self.config.inversion_low + self.config.inversion_high) / 2.0


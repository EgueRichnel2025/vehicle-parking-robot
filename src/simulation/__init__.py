# SPDX-License-Identifier: Apache-2.0
"""Deterministic simulation components for mobility integration studies."""

from .platform_link import DualPlatformLinkEmulator, PlatformLinkEmulatorConfig

from .mecanum_plant import (
    DualMecanumPlant, ExternalPoseSensorConfig, ImuSensorConfig, MecanumPlantConfig, PlantFeedback,
)

__all__ = [
    "DualMecanumPlant", "MecanumPlantConfig", "PlantFeedback",
    "ImuSensorConfig", "ExternalPoseSensorConfig",
    "DualPlatformLinkEmulator", "PlatformLinkEmulatorConfig",
]

from .vehicle_support import (
    SupportPoint,
    SupportReaction,
    VehicleAcceleration,
    VehicleLoadCase,
    VehicleSupportResult,
    calculate_vehicle_support,
    four_corner_supports,
)

__all__ += [
    "SupportPoint", "SupportReaction", "VehicleAcceleration", "VehicleLoadCase",
    "VehicleSupportResult", "calculate_vehicle_support", "four_corner_supports",
]

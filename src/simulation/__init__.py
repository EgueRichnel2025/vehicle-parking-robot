# SPDX-License-Identifier: Apache-2.0
"""Deterministic simulation components for mobility integration studies."""

from .platform_link import DualPlatformLinkEmulator, PlatformLinkEmulatorConfig

from .mecanum_plant import (
    DualMecanumPlant, ExternalPoseSensorConfig, ImuSensorConfig, MecanumPlantConfig,
    PlanarBodyAcceleration, PlantFeedback,
)

__all__ = [
    "DualMecanumPlant", "MecanumPlantConfig", "PlantFeedback", "PlanarBodyAcceleration",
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

from .mecanum_traction import (
    MecanumTractionConfig,
    MecanumTractionResult,
    MecanumWheelTraction,
    calculate_mecanum_traction,
)

__all__ += [
    "MecanumTractionConfig", "MecanumTractionResult", "MecanumWheelTraction",
    "calculate_mecanum_traction",
]

from .mecanum_drive import (
    MecanumDriveConfig,
    MecanumDriveEnvelopeResult,
    MecanumWheelDrivePoint,
    calculate_mecanum_drive_envelope,
)

__all__ += [
    "MecanumDriveConfig", "MecanumDriveEnvelopeResult", "MecanumWheelDrivePoint",
    "calculate_mecanum_drive_envelope",
]

from .mecanum_drive import (
    MecanumDriveDutyAccumulator,
    MecanumDriveDutySummary,
    MecanumWheelDriveDuty,
)

__all__ += [
    "MecanumDriveDutyAccumulator", "MecanumDriveDutySummary", "MecanumWheelDriveDuty",
]

from .mecanum_roller_pin import (
    MecanumRollerPinConfig,
    MecanumRollerPinResult,
    calculate_mecanum_roller_pin_screen,
)

__all__ += [
    "MecanumRollerPinConfig", "MecanumRollerPinResult",
    "calculate_mecanum_roller_pin_screen",
]

from .pedestrian_motion import (
    PedestrianMotionState,
    PedestrianRoute,
    pedestrian_gait_angles,
    pedestrian_motion_state,
    sample_pedestrian_route,
)

__all__ += [
    "PedestrianMotionState", "PedestrianRoute",
    "pedestrian_motion_state", "sample_pedestrian_route", "pedestrian_gait_angles",
]

from .parking_geometry import (
    OrientedRectangle2D,
    rectangles_overlap,
    separating_axis_margin_m,
)

__all__ += ["OrientedRectangle2D", "rectangles_overlap", "separating_axis_margin_m"]

from .slow_parking_path import (
    PathReference,
    SlowParkingArc,
    SlowParkingLine,
    SlowParkingPath,
    quintic_blend,
    quintic_blend_rate,
    quintic_segment_duration,
)

__all__ += [
    "PathReference", "SlowParkingArc", "SlowParkingLine", "SlowParkingPath",
    "quintic_blend", "quintic_blend_rate", "quintic_segment_duration",
]

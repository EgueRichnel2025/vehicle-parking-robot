# SPDX-License-Identifier: Apache-2.0
"""Simulation-first mobility models for the parking platforms."""

from .layout import DEFAULT_ROLLER_HANDS, ROLLER_HAND_BY_WHEEL, WHEEL_ORDER
from .mecanum_kinematics import (
    BodyTwist,
    KinematicEstimate,
    MecanumGeometry,
    MecanumKinematics,
    WheelSpeeds,
    desaturate_wheel_speeds,
)

__all__ = [
    "DEFAULT_ROLLER_HANDS",
    "ROLLER_HAND_BY_WHEEL",
    "WHEEL_ORDER",
    "BodyTwist",
    "KinematicEstimate",
    "MecanumGeometry",
    "MecanumKinematics",
    "WheelSpeeds",
    "desaturate_wheel_speeds",
]
from .limits import TwistAccelerationLimits, TwistRateLimiter
from .odometry import MecanumOdometry, OdometryReading, Pose2D, wrap_angle

__all__ += [
    "TwistAccelerationLimits",
    "TwistRateLimiter",
    "MecanumOdometry",
    "OdometryReading",
    "Pose2D",
    "wrap_angle",
]


from .compact_v2_mecanum_geometry import (
    COMPACT_V2_MECANUM_HALF_LENGTH_M,
    COMPACT_V2_MECANUM_HALF_WIDTH_M,
    COMPACT_V2_MECANUM_TREAD_ENVELOPE_RADIUS_M,
    MECANUM_ROLLER_AXLE_BORE_MM,
    MECANUM_ROLLER_AXLE_PIN_MM,
    MECANUM_ROLLER_COUNT,
    MECANUM_ROLLER_RADIUS_AT_MIDSPAN_MM,
    MECANUM_ROLLER_SKEW_ANGLE_DEG,
    MECANUM_ROLLER_Y_HALF_SPAN_MM,
    MECANUM_SIDE_PLATE_OUTER_RADIUS_MM,
    MECANUM_SIDE_PLATE_THICKNESS_MM,
    compact_v2_mecanum_contact_geometry_audit,
    compact_v2_mecanum_flange_relocation_sweep,
    compact_v2_mecanum_axial_width_sweep,
)

__all__ += [
    "COMPACT_V2_MECANUM_HALF_LENGTH_M",
    "COMPACT_V2_MECANUM_HALF_WIDTH_M",
    "COMPACT_V2_MECANUM_TREAD_ENVELOPE_RADIUS_M",
    "MECANUM_ROLLER_AXLE_BORE_MM", "MECANUM_ROLLER_AXLE_PIN_MM",
    "MECANUM_ROLLER_COUNT", "MECANUM_ROLLER_RADIUS_AT_MIDSPAN_MM",
    "MECANUM_ROLLER_SKEW_ANGLE_DEG", "MECANUM_ROLLER_Y_HALF_SPAN_MM",
    "MECANUM_SIDE_PLATE_OUTER_RADIUS_MM", "MECANUM_SIDE_PLATE_THICKNESS_MM",
    "compact_v2_mecanum_contact_geometry_audit",
    "compact_v2_mecanum_flange_relocation_sweep",
    "compact_v2_mecanum_axial_width_sweep",
]

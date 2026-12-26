# SPDX-License-Identifier: Apache-2.0
"""Shared wheel order, corner coordinates and roller hands for compact V2."""

WHEEL_ORDER = ("front_left", "front_right", "rear_left", "rear_right")
WHEEL_POSITION_SIGNS = {
    "front_left": (+1, +1),
    "front_right": (+1, -1),
    "rear_left": (-1, +1),
    "rear_right": (-1, -1),
}

# Roller-axis hand signs, using the Mecanum generator's global +Y axis and
# tangent direction at the bottom contact point. This X arrangement gives the
# standard L+W yaw lever in the body-frame kinematic convention.
DEFAULT_ROLLER_HANDS = (+1, -1, -1, +1)
ROLLER_HAND_BY_WHEEL = dict(zip(WHEEL_ORDER, DEFAULT_ROLLER_HANDS, strict=True))

# SPDX-License-Identifier: Apache-2.0
import math

import pytest

from src.mobility.mecanum_kinematics import (
    BodyTwist,
    MecanumGeometry,
    MecanumKinematics,
    WheelSpeeds,
    desaturate_wheel_speeds,
)


@pytest.fixture
def kinematics() -> MecanumKinematics:
    geometry = MecanumGeometry(wheel_radius_m=0.045, half_length_m=0.31, half_width_m=0.22)
    return MecanumKinematics(geometry)


def test_forward_translation_commands_all_wheels_equally(kinematics):
    speeds = kinematics.inverse(BodyTwist(vx_m_s=0.6))
    assert list(speeds.as_dict().values()) == pytest.approx([0.6 / 0.045] * 4)


def test_lateral_translation_uses_x_roller_sign_pattern(kinematics):
    speeds = kinematics.inverse(BodyTwist(vy_m_s=0.3)).as_dict()
    expected = [-0.3 / 0.045, 0.3 / 0.045, 0.3 / 0.045, -0.3 / 0.045]
    assert list(speeds.values()) == pytest.approx(expected)


def test_yaw_uses_front_rear_opposed_sign_pattern(kinematics):
    speeds = kinematics.inverse(BodyTwist(yaw_rate_rad_s=0.5)).as_dict()
    lever = 0.31 + 0.22
    expected = [-0.5 * lever / 0.045, 0.5 * lever / 0.045,
                -0.5 * lever / 0.045, 0.5 * lever / 0.045]
    assert list(speeds.values()) == pytest.approx(expected)


@pytest.mark.parametrize(
    "twist",
    [
        BodyTwist(),
        BodyTwist(0.6, 0.0, 0.0),
        BodyTwist(0.0, -0.25, 0.0),
        BodyTwist(0.0, 0.0, 0.8),
        BodyTwist(0.32, -0.18, 0.42),
        BodyTwist(-0.4, 0.24, -0.65),
    ],
)
def test_inverse_forward_round_trip(kinematics, twist):
    estimate = kinematics.forward(kinematics.inverse(twist))
    assert estimate.twist.vx_m_s == pytest.approx(twist.vx_m_s, abs=1e-12)
    assert estimate.twist.vy_m_s == pytest.approx(twist.vy_m_s, abs=1e-12)
    assert estimate.twist.yaw_rate_rad_s == pytest.approx(twist.yaw_rate_rad_s, abs=1e-12)
    assert estimate.rms_residual_m_s < 1e-12


def test_forward_kinematics_reports_inconsistent_wheel_residuals(kinematics):
    speeds = WheelSpeeds(10.0, 11.0, 12.0, 13.0)
    estimate = kinematics.forward(speeds)
    assert estimate.rms_residual_m_s > 0.0
    assert set(estimate.residuals_m_s) == {
        "front_left", "front_right", "rear_left", "rear_right"
    }


def test_desaturation_preserves_wheel_speed_ratios():
    requested = WheelSpeeds(20.0, -10.0, 5.0, -15.0)
    scaled, factor = desaturate_wheel_speeds(requested, maximum_speed_rad_s=8.0)
    assert factor == pytest.approx(0.4)
    assert list(scaled.as_dict().values()) == pytest.approx([8.0, -4.0, 2.0, -6.0])


def test_desaturation_does_not_change_commands_below_limit():
    requested = WheelSpeeds(1.0, -2.0, 0.5, 1.5)
    scaled, factor = desaturate_wheel_speeds(requested, maximum_speed_rad_s=3.0)
    assert factor == 1.0
    assert scaled == requested


def test_zero_twist_produces_zero_wheel_speeds(kinematics):
    assert kinematics.inverse(BodyTwist()) == WheelSpeeds(0.0, 0.0, 0.0, 0.0)


@pytest.mark.parametrize("values", [(0, 0.2, 0.2), (0.05, 0, 0.2), (0.05, 0.2, -0.1)])
def test_geometry_rejects_nonpositive_dimensions(values):
    with pytest.raises(ValueError):
        MecanumGeometry(*values)


def test_geometry_rejects_nonfinite_dimensions():
    with pytest.raises(ValueError, match="finite"):
        MecanumGeometry(math.inf, 0.2, 0.2)


def test_geometry_rejects_unsupported_roller_angle():
    with pytest.raises(ValueError, match="45-degree"):
        MecanumGeometry(0.05, 0.2, 0.2, roller_angle_deg=30.0)


def test_geometry_rejects_invalid_sign_maps():
    with pytest.raises(ValueError, match="roller_hands"):
        MecanumGeometry(0.05, 0.2, 0.2, roller_hands=(1, -1, 0, 1))


def test_default_roller_hand_pattern_has_full_l_plus_w_yaw_lever(kinematics):
    assert kinematics.geometry.roller_hands == (1, -1, -1, 1)
    assert kinematics.geometry.yaw_lever_m == pytest.approx(0.31 + 0.22)


def test_previous_cad_hand_pattern_would_collapse_yaw_lever():
    geometry = MecanumGeometry(0.045, 0.180, 0.170, roller_hands=(-1, 1, 1, -1))
    assert geometry.yaw_lever_m == pytest.approx(0.010)


def test_wheel_speed_mapping_requires_all_four_wheels():
    with pytest.raises(ValueError, match="missing wheel speeds"):
        WheelSpeeds.from_mapping({"front_left": 1.0})


def test_wheel_speed_mapping_rejects_nonfinite_values():
    with pytest.raises(ValueError, match="finite"):
        WheelSpeeds.from_mapping({
            "front_left": 1.0,
            "front_right": math.nan,
            "rear_left": 1.0,
            "rear_right": 1.0,
        })


@pytest.mark.parametrize("limit", [0.0, -1.0, math.inf])
def test_desaturation_rejects_invalid_limits(limit):
    with pytest.raises(ValueError):
        desaturate_wheel_speeds(WheelSpeeds(1.0, 1.0, 1.0, 1.0), limit)

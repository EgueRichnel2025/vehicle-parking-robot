# SPDX-License-Identifier: Apache-2.0
import math

import pytest

from src.mobility import BodyTwist, TwistAccelerationLimits, TwistRateLimiter


def make_limiter():
    return TwistRateLimiter(TwistAccelerationLimits(0.2, 0.5))


def test_linear_acceleration_is_bounded_from_rest():
    limiter = make_limiter()
    result = limiter.update(BodyTwist(vx_m_s=1.0), 0.1)
    assert result.vx_m_s == pytest.approx(0.02)
    assert result.vy_m_s == pytest.approx(0.0)


def test_diagonal_linear_acceleration_uses_vector_norm_limit():
    limiter = make_limiter()
    result = limiter.update(BodyTwist(vx_m_s=1.0, vy_m_s=1.0), 0.1)
    assert math.hypot(result.vx_m_s, result.vy_m_s) == pytest.approx(0.02)
    assert result.vx_m_s == pytest.approx(result.vy_m_s)


def test_yaw_acceleration_is_limited_separately():
    limiter = make_limiter()
    result = limiter.update(BodyTwist(yaw_rate_rad_s=2.0), 0.1)
    assert result.yaw_rate_rad_s == pytest.approx(0.05)


def test_acceleration_is_symmetric_when_decelerating():
    limiter = make_limiter()
    limiter.reset(BodyTwist(vx_m_s=0.1, vy_m_s=0.0, yaw_rate_rad_s=0.2))
    result = limiter.update(BodyTwist(), 0.1)
    assert result.vx_m_s == pytest.approx(0.08)
    assert result.yaw_rate_rad_s == pytest.approx(0.15)


def test_repeated_updates_converge_to_target_without_overshoot():
    limiter = make_limiter()
    for _ in range(100):
        result = limiter.update(BodyTwist(0.1, -0.05, 0.2), 0.05)
    assert result.vx_m_s == pytest.approx(0.1)
    assert result.vy_m_s == pytest.approx(-0.05)
    assert result.yaw_rate_rad_s == pytest.approx(0.2)


def test_update_rebases_from_reset_state():
    limiter = make_limiter()
    limiter.reset(BodyTwist(vy_m_s=-0.1))
    assert limiter.current == BodyTwist(0.0, -0.1, 0.0)
    result = limiter.update(BodyTwist(), 0.25)
    assert result.vy_m_s == pytest.approx(-0.05)


def test_invalid_acceleration_limits_are_rejected():
    for value in (0.0, -0.1, math.inf, math.nan):
        with pytest.raises(ValueError):
            TwistAccelerationLimits(value, 0.2)
        with pytest.raises(ValueError):
            TwistAccelerationLimits(0.2, value)


def test_invalid_dt_is_rejected():
    limiter = make_limiter()
    for dt in (0.0, -0.1, math.inf, math.nan):
        with pytest.raises(ValueError):
            limiter.update(BodyTwist(1.0), dt)

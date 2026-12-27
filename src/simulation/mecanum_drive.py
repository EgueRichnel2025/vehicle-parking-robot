# SPDX-License-Identifier: Apache-2.0
"""Motor-side operating-point screening for the eight Mecanum traction drives.

This converts wheel output torque and kinematic wheel speed through an explicit
reduction-ratio / efficiency scenario. It does not select hardware or model
motor thermal duty, current, voltage, controller limits, backlash or gearbox
strength. Candidate limits are optional and must come from real datasheets.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from ..mobility import BodyTwist, MecanumGeometry, MecanumKinematics, WHEEL_ORDER
from .mecanum_traction import MecanumTractionResult


_RPM_PER_RAD_S = 60.0 / (2.0 * math.pi)


def _finite(name: str, value: float) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


@dataclass(frozen=True, slots=True)
class MecanumDriveConfig:
    """One explicit gearbox scenario; optional limits are motor-side ceilings."""

    reduction_ratio: float
    gearbox_efficiency: float
    motor_torque_limit_nm: float | None = None
    motor_speed_limit_rpm: float | None = None
    motor_mechanical_power_limit_w: float | None = None

    def __post_init__(self) -> None:
        ratio = _finite("reduction_ratio", self.reduction_ratio)
        efficiency = _finite("gearbox_efficiency", self.gearbox_efficiency)
        if ratio <= 0.0:
            raise ValueError("reduction_ratio must be positive")
        if not 0.0 < efficiency <= 1.0:
            raise ValueError("gearbox_efficiency must be in (0, 1]")
        object.__setattr__(self, "reduction_ratio", ratio)
        object.__setattr__(self, "gearbox_efficiency", efficiency)
        for name in (
            "motor_torque_limit_nm",
            "motor_speed_limit_rpm",
            "motor_mechanical_power_limit_w",
        ):
            configured = getattr(self, name)
            if configured is not None:
                value = _finite(name, configured)
                if value <= 0.0:
                    raise ValueError(f"{name} must be positive when configured")
                object.__setattr__(self, name, value)

    @property
    def any_motor_limit_configured(self) -> bool:
        return any((
            self.motor_torque_limit_nm is not None,
            self.motor_speed_limit_rpm is not None,
            self.motor_mechanical_power_limit_w is not None,
        ))


@dataclass(frozen=True, slots=True)
class MecanumWheelDrivePoint:
    wheel_name: str
    wheel_position: str
    platform: str
    wheel_speed_rad_s: float
    motor_speed_rad_s: float
    motor_speed_rpm: float
    wheel_output_torque_nm: float
    required_motor_torque_nm: float
    wheel_mechanical_power_w: float
    required_motor_mechanical_power_w: float
    motor_torque_margin_nm: float | None
    motor_speed_margin_rpm: float | None
    motor_power_margin_w: float | None


@dataclass(frozen=True, slots=True)
class MecanumDriveEnvelopeResult:
    feasible: bool | None
    motor_limits_configured: bool
    maximum_required_motor_torque_nm: float
    maximum_motor_speed_rpm: float
    maximum_required_motor_mechanical_power_w: float
    torque_limiting_wheel: str
    speed_limiting_wheel: str
    power_limiting_wheel: str
    wheels: tuple[MecanumWheelDrivePoint, ...]
    reason: str


def calculate_mecanum_drive_envelope(
    traction: MecanumTractionResult,
    front_body_twist: BodyTwist,
    rear_body_twist: BodyTwist,
    geometry: MecanumGeometry,
    config: MecanumDriveConfig,
) -> MecanumDriveEnvelopeResult:
    """Translate the eight wheel operating points to hypothetical motor shafts.

    ``motor_speed = wheel_speed * ratio`` and
    ``motor_torque = wheel_output_torque / (ratio * efficiency)``.
    Mechanical power is checked independently using ``P_motor = P_wheel / eta``.
    All torque and power values are magnitudes: direction and regenerative
    operation are intentionally not inferred from the force-allocation model.
    """
    if not isinstance(traction, MecanumTractionResult):
        raise TypeError("traction must be MecanumTractionResult")
    if not isinstance(front_body_twist, BodyTwist) or not isinstance(rear_body_twist, BodyTwist):
        raise TypeError("front_body_twist and rear_body_twist must be BodyTwist")
    if not isinstance(geometry, MecanumGeometry):
        raise TypeError("geometry must be MecanumGeometry")
    if not isinstance(config, MecanumDriveConfig):
        raise TypeError("config must be MecanumDriveConfig")

    kinematics = MecanumKinematics(geometry)
    speeds_by_platform = {
        "front": kinematics.inverse(front_body_twist).as_dict(),
        "rear": kinematics.inverse(rear_body_twist).as_dict(),
    }
    wheels_by_platform: dict[str, dict[str, object]] = {"front": {}, "rear": {}}
    for wheel in traction.wheels:
        if wheel.platform not in wheels_by_platform or wheel.wheel_position not in WHEEL_ORDER:
            raise ValueError("traction result contains an unknown platform or wheel position")
        if wheel.wheel_position in wheels_by_platform[wheel.platform]:
            raise ValueError("traction result contains a duplicate platform wheel")
        wheels_by_platform[wheel.platform][wheel.wheel_position] = wheel
    if any(len(items) != len(WHEEL_ORDER) for items in wheels_by_platform.values()):
        raise ValueError("traction result must contain all four wheels on both platforms")

    points: list[MecanumWheelDrivePoint] = []
    for platform in ("front", "rear"):
        for index, wheel_position in enumerate(WHEEL_ORDER, start=1):
            wheel = wheels_by_platform[platform][wheel_position]
            wheel_speed = _finite(
                f"{platform}_{wheel_position}_speed_rad_s",
                speeds_by_platform[platform][wheel_position],
            )
            output_torque = abs(_finite(
                f"{platform}_{wheel_position}_output_torque_nm",
                wheel.wheel_output_torque_nm,
            ))
            motor_speed = wheel_speed * config.reduction_ratio
            motor_speed_rpm = abs(motor_speed) * _RPM_PER_RAD_S
            motor_torque = output_torque / (
                config.reduction_ratio * config.gearbox_efficiency
            )
            wheel_power = output_torque * abs(wheel_speed)
            motor_power = wheel_power / config.gearbox_efficiency
            points.append(MecanumWheelDrivePoint(
                wheel_name=f"{platform}_platform_W{index}",
                wheel_position=wheel_position,
                platform=platform,
                wheel_speed_rad_s=wheel_speed,
                motor_speed_rad_s=motor_speed,
                motor_speed_rpm=motor_speed_rpm,
                wheel_output_torque_nm=output_torque,
                required_motor_torque_nm=motor_torque,
                wheel_mechanical_power_w=wheel_power,
                required_motor_mechanical_power_w=motor_power,
                motor_torque_margin_nm=(
                    None if config.motor_torque_limit_nm is None
                    else config.motor_torque_limit_nm - motor_torque
                ),
                motor_speed_margin_rpm=(
                    None if config.motor_speed_limit_rpm is None
                    else config.motor_speed_limit_rpm - motor_speed_rpm
                ),
                motor_power_margin_w=(
                    None if config.motor_mechanical_power_limit_w is None
                    else config.motor_mechanical_power_limit_w - motor_power
                ),
            ))

    torque_peak = max(points, key=lambda item: item.required_motor_torque_nm)
    speed_peak = max(points, key=lambda item: item.motor_speed_rpm)
    power_peak = max(points, key=lambda item: item.required_motor_mechanical_power_w)
    violations: list[str] = []
    if (
        config.motor_torque_limit_nm is not None
        and torque_peak.required_motor_torque_nm > config.motor_torque_limit_nm + 1e-12
    ):
        violations.append(f"motor torque exceeded at {torque_peak.wheel_name}")
    if (
        config.motor_speed_limit_rpm is not None
        and speed_peak.motor_speed_rpm > config.motor_speed_limit_rpm + 1e-12
    ):
        violations.append(f"motor speed exceeded at {speed_peak.wheel_name}")
    if (
        config.motor_mechanical_power_limit_w is not None
        and power_peak.required_motor_mechanical_power_w
        > config.motor_mechanical_power_limit_w + 1e-12
    ):
        violations.append(f"motor mechanical power exceeded at {power_peak.wheel_name}")
    feasible = None if not config.any_motor_limit_configured else not violations
    reason = (
        "; ".join(violations) if violations
        else "no motor rating configured; operating points are parametric estimates"
        if feasible is None
        else "all configured motor-side screening limits are satisfied"
    )
    return MecanumDriveEnvelopeResult(
        feasible=feasible,
        motor_limits_configured=config.any_motor_limit_configured,
        maximum_required_motor_torque_nm=torque_peak.required_motor_torque_nm,
        maximum_motor_speed_rpm=speed_peak.motor_speed_rpm,
        maximum_required_motor_mechanical_power_w=power_peak.required_motor_mechanical_power_w,
        torque_limiting_wheel=torque_peak.wheel_name,
        speed_limiting_wheel=speed_peak.wheel_name,
        power_limiting_wheel=power_peak.wheel_name,
        wheels=tuple(points),
        reason=reason,
    )


@dataclass(frozen=True, slots=True)
class MecanumWheelDriveDuty:
    """Time-weighted motor-side duty metrics for one wheel drive."""

    wheel_name: str
    sample_count: int
    duration_s: float
    peak_motor_torque_nm: float
    rms_motor_torque_nm: float
    mean_absolute_motor_torque_nm: float
    peak_motor_speed_rpm: float
    mean_absolute_motor_speed_rpm: float
    peak_motor_mechanical_power_w: float
    mechanical_energy_j: float


@dataclass(frozen=True, slots=True)
class MecanumDriveDutySummary:
    """Mission-window duty statistics for all observed wheel drives."""

    sample_count: int
    duration_s: float
    wheels: tuple[MecanumWheelDriveDuty, ...]


class MecanumDriveDutyAccumulator:
    """Stream time-weighted motor duty metrics without retaining every sample.

    Add one eight-wheel operating-point envelope per simulation interval. The
    resulting RMS torque is a load-profile statistic, not a winding-temperature
    prediction: motor constants, thermal impedances, cooling and current limits
    are deliberately outside this model.
    """

    def __init__(self) -> None:
        self._sample_count = 0
        self._duration_s = 0.0
        self._wheel_metadata: dict[str, tuple[str, str]] = {}
        self._wheel_stats: dict[str, dict[str, float]] = {}

    def add(self, envelope: MecanumDriveEnvelopeResult, dt_s: float) -> None:
        if not isinstance(envelope, MecanumDriveEnvelopeResult):
            raise TypeError("envelope must be MecanumDriveEnvelopeResult")
        dt = _finite("dt_s", dt_s)
        if dt <= 0.0:
            raise ValueError("dt_s must be positive")
        if len(envelope.wheels) != 8:
            raise ValueError("drive duty samples must contain eight wheel operating points")
        names = [wheel.wheel_name for wheel in envelope.wheels]
        if len(set(names)) != 8:
            raise ValueError("drive duty sample contains duplicate wheel names")
        metadata = {
            wheel.wheel_name: (wheel.platform, wheel.wheel_position)
            for wheel in envelope.wheels
        }
        if self._wheel_metadata and metadata != self._wheel_metadata:
            raise ValueError("drive duty samples must preserve the same eight wheel identities")
        if not self._wheel_metadata:
            self._wheel_metadata = metadata
            self._wheel_stats = {
                name: {
                    "torque_squared_time": 0.0,
                    "absolute_torque_time": 0.0,
                    "absolute_speed_time": 0.0,
                    "energy_j": 0.0,
                    "peak_torque_nm": 0.0,
                    "peak_speed_rpm": 0.0,
                    "peak_power_w": 0.0,
                }
                for name in names
            }
        for wheel in envelope.wheels:
            torque = abs(_finite(
                f"{wheel.wheel_name}_motor_torque_nm",
                wheel.required_motor_torque_nm,
            ))
            speed = abs(_finite(
                f"{wheel.wheel_name}_motor_speed_rpm",
                wheel.motor_speed_rpm,
            ))
            power = abs(_finite(
                f"{wheel.wheel_name}_motor_power_w",
                wheel.required_motor_mechanical_power_w,
            ))
            stats = self._wheel_stats[wheel.wheel_name]
            stats["torque_squared_time"] += torque * torque * dt
            stats["absolute_torque_time"] += torque * dt
            stats["absolute_speed_time"] += speed * dt
            stats["energy_j"] += power * dt
            stats["peak_torque_nm"] = max(stats["peak_torque_nm"], torque)
            stats["peak_speed_rpm"] = max(stats["peak_speed_rpm"], speed)
            stats["peak_power_w"] = max(stats["peak_power_w"], power)
        self._sample_count += 1
        self._duration_s += dt

    def summary(self) -> MecanumDriveDutySummary:
        if self._duration_s <= 0.0:
            return MecanumDriveDutySummary(0, 0.0, ())
        wheels = tuple(
            MecanumWheelDriveDuty(
                wheel_name=name,
                sample_count=self._sample_count,
                duration_s=self._duration_s,
                peak_motor_torque_nm=stats["peak_torque_nm"],
                rms_motor_torque_nm=math.sqrt(
                    stats["torque_squared_time"] / self._duration_s
                ),
                mean_absolute_motor_torque_nm=(
                    stats["absolute_torque_time"] / self._duration_s
                ),
                peak_motor_speed_rpm=stats["peak_speed_rpm"],
                mean_absolute_motor_speed_rpm=(
                    stats["absolute_speed_time"] / self._duration_s
                ),
                peak_motor_mechanical_power_w=stats["peak_power_w"],
                mechanical_energy_j=stats["energy_j"],
            )
            for name, stats in self._wheel_stats.items()
        )
        return MecanumDriveDutySummary(
            sample_count=self._sample_count,
            duration_s=self._duration_s,
            wheels=wheels,
        )

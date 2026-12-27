# SPDX-License-Identifier: Apache-2.0
"""Sensor freshness, consistency and covariance supervision for localization."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math

from .localization import LocalizationReading


class LocalizationHealthLevel(str, Enum):
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    FAULT = "FAULT"


def _finite(value: float, name: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _positive(value: float, name: str) -> float:
    result = _finite(value, name)
    if result <= 0.0:
        raise ValueError(f"{name} must be greater than zero")
    return result


@dataclass(frozen=True, slots=True)
class LocalizationHealthConfig:
    imu_degraded_after_s: float = 0.20
    external_degraded_after_s: float = 0.75
    external_fault_after_s: float = 1.80
    maximum_external_rejection_streak: int = 3
    external_rejection_fault_streak: int = 8
    position_std_degraded_m: float = 0.05
    heading_std_degraded_rad: float = 0.10
    position_std_fault_m: float = 0.15
    heading_std_fault_rad: float = 0.30
    gyro_bias_degraded_rad_s: float = 0.08
    degraded_speed_scale: float = 0.50

    def __post_init__(self) -> None:
        positive = (
            "imu_degraded_after_s", "external_degraded_after_s", "external_fault_after_s",
            "position_std_degraded_m", "heading_std_degraded_rad",
            "position_std_fault_m", "heading_std_fault_rad", "gyro_bias_degraded_rad_s",
        )
        for name in positive:
            object.__setattr__(self, name, _positive(getattr(self, name), name))
        scale = _finite(self.degraded_speed_scale, "degraded_speed_scale")
        if not 0.0 < scale <= 1.0:
            raise ValueError("degraded_speed_scale must be in (0, 1]")
        object.__setattr__(self, "degraded_speed_scale", scale)
        for name in ("maximum_external_rejection_streak", "external_rejection_fault_streak"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"{name} must be a positive integer")
        if self.maximum_external_rejection_streak >= self.external_rejection_fault_streak:
            raise ValueError("fault rejection streak must exceed the degraded rejection streak")
        if self.external_fault_after_s <= self.external_degraded_after_s:
            raise ValueError("external fault timeout must exceed degraded timeout")
        if self.position_std_fault_m <= self.position_std_degraded_m:
            raise ValueError("position fault threshold must exceed degraded threshold")
        if self.heading_std_fault_rad <= self.heading_std_degraded_rad:
            raise ValueError("heading fault threshold must exceed degraded threshold")


@dataclass(frozen=True, slots=True)
class LocalizationHealthStatus:
    level: LocalizationHealthLevel
    reasons: tuple[str, ...]
    imu_age_s: float
    external_pose_age_s: float
    external_rejection_streak: int
    position_std_m: float
    heading_std_rad: float
    speed_scale: float

    @property
    def healthy(self) -> bool:
        return self.level == LocalizationHealthLevel.HEALTHY

    @property
    def degraded(self) -> bool:
        return self.level == LocalizationHealthLevel.DEGRADED

    @property
    def faulted(self) -> bool:
        return self.level == LocalizationHealthLevel.FAULT


class LocalizationHealthMonitor:
    """Evaluate sensor freshness and estimator confidence each update interval.

    A degraded state is recoverable and reduces commanded translational and
    angular speed. A fault state asks the owning trajectory controller to
    latch a coordinated stop. The monitor itself is not a safety-rated device.
    """

    def __init__(self, config: LocalizationHealthConfig = LocalizationHealthConfig()) -> None:
        self.config = config
        # Start at zero so power-up grace is measured from the first update,
        # not treated as an immediate multi-second sensor outage.
        self._imu_age_s = 0.0
        self._external_age_s = 0.0
        self._external_rejection_streak = 0
        self._last_status = LocalizationHealthStatus(
            LocalizationHealthLevel.DEGRADED,
            ("aucune mesure IMU ou référence externe reçue",),
            math.inf, math.inf, 0, math.inf, math.inf,
            config.degraded_speed_scale,
        )

    @property
    def last_status(self) -> LocalizationHealthStatus:
        return self._last_status

    def reset(self) -> None:
        # Start at zero so power-up grace is measured from the first update,
        # not treated as an immediate multi-second sensor outage.
        self._imu_age_s = 0.0
        self._external_age_s = 0.0
        self._external_rejection_streak = 0
        self._last_status = LocalizationHealthStatus(
            LocalizationHealthLevel.DEGRADED,
            ("supervision réinitialisée; attente des capteurs",),
            math.inf, math.inf, 0, math.inf, math.inf,
            self.config.degraded_speed_scale,
        )

    def update(self, reading: LocalizationReading, dt_s: float,
               *, imu_available: bool, external_pose_available: bool) -> LocalizationHealthStatus:
        dt = _positive(dt_s, "dt_s")
        self._imu_age_s = 0.0 if imu_available and reading.imu_used else self._imu_age_s + dt
        if external_pose_available and reading.external_pose_used:
            self._external_age_s = 0.0
            self._external_rejection_streak = 0
        else:
            self._external_age_s += dt
            if external_pose_available and reading.external_pose_rejected:
                self._external_rejection_streak += 1

        reasons: list[str] = []
        level = LocalizationHealthLevel.HEALTHY
        cfg = self.config

        def degrade(reason: str) -> None:
            nonlocal level
            reasons.append(reason)
            if level == LocalizationHealthLevel.HEALTHY:
                level = LocalizationHealthLevel.DEGRADED

        def fault(reason: str) -> None:
            nonlocal level
            reasons.append(reason)
            level = LocalizationHealthLevel.FAULT

        if self._imu_age_s > cfg.imu_degraded_after_s:
            degrade("IMU indisponible ou périmée; lacet estimé par les roues")
        if self._external_age_s > cfg.external_degraded_after_s:
            degrade("référence de pose externe indisponible ou rejetée")
        if self._external_rejection_streak >= cfg.maximum_external_rejection_streak:
            degrade("rejets consécutifs de la référence externe")
        if reading.position_std_m > cfg.position_std_degraded_m:
            degrade("incertitude de position élevée")
        if reading.heading_std_rad > cfg.heading_std_degraded_rad:
            degrade("incertitude de cap élevée")
        if abs(reading.estimated_gyro_bias_rad_s) > cfg.gyro_bias_degraded_rad_s:
            degrade("biais du gyroscope inhabituellement élevé")

        if self._external_age_s > cfg.external_fault_after_s:
            fault("perte prolongée de la référence externe")
        if self._external_rejection_streak >= cfg.external_rejection_fault_streak:
            fault("référence externe incohérente de façon persistante")
        if reading.position_std_m > cfg.position_std_fault_m:
            fault("incertitude de position au-delà de la limite")
        if reading.heading_std_rad > cfg.heading_std_fault_rad:
            fault("incertitude de cap au-delà de la limite")

        if not reasons:
            reasons.append("capteurs et covariance dans les limites configurées")
        self._last_status = LocalizationHealthStatus(
            level=level,
            reasons=tuple(reasons),
            imu_age_s=self._imu_age_s,
            external_pose_age_s=self._external_age_s,
            external_rejection_streak=self._external_rejection_streak,
            position_std_m=reading.position_std_m,
            heading_std_rad=reading.heading_std_rad,
            speed_scale=1.0 if level == LocalizationHealthLevel.HEALTHY else (
                0.0 if level == LocalizationHealthLevel.FAULT else cfg.degraded_speed_scale
            ),
        )
        return self._last_status

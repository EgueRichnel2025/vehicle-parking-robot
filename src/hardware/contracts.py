# SPDX-License-Identifier: Apache-2.0
"""Hardware-neutral value contracts for the vehicle-parking robot.

All timestamps are monotonic seconds. Quantities use the SI units encoded in
field names; cassette travel remains millimetres to match the lift supervisor.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Generic, TypeVar

T = TypeVar("T")


class PlatformId(str, Enum):
    FRONT = "front"
    REAR = "rear"


class CassetteId(str, Enum):
    FL = "FL"
    FR = "FR"
    RL = "RL"
    RR = "RR"


@dataclass(frozen=True, slots=True)
class TimedReading(Generic[T]):
    """One sensor value and its source timestamp/sequence metadata."""

    value: T
    sequence: int
    captured_at_s: float
    valid: bool = True

    def __post_init__(self) -> None:
        if (isinstance(self.sequence, bool) or not isinstance(self.sequence, int)
                or self.sequence < 0):
            raise ValueError("reading sequence must be a nonnegative integer")
        timestamp = float(self.captured_at_s)
        if not math.isfinite(timestamp) or timestamp < 0.0:
            raise ValueError("captured_at_s must be finite and nonnegative")
        if type(self.valid) is not bool:
            raise ValueError("valid must be a bool")
        object.__setattr__(self, "captured_at_s", timestamp)


@dataclass(frozen=True, slots=True)
class CommandHeader:
    """Monotonic command identity and its validity window."""

    sequence: int
    epoch: int
    issued_at_s: float
    expires_at_s: float

    def __post_init__(self) -> None:
        for name in ("sequence", "epoch"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        issued = float(self.issued_at_s)
        expires = float(self.expires_at_s)
        if not math.isfinite(issued) or issued < 0.0:
            raise ValueError("issued_at_s must be finite and nonnegative")
        if not math.isfinite(expires) or expires <= issued:
            raise ValueError("expires_at_s must be finite and greater than issued_at_s")
        object.__setattr__(self, "issued_at_s", issued)
        object.__setattr__(self, "expires_at_s", expires)


@dataclass(frozen=True, slots=True)
class ActuatorCommand(Generic[T]):
    header: CommandHeader
    payload: T


@dataclass(frozen=True, slots=True)
class CommandAcknowledgement:
    """An actuator-side acceptance/rejection response, not proof of motion."""

    sequence: int
    epoch: int
    accepted: bool
    acknowledged_at_s: float
    detail: str = ""

    def __post_init__(self) -> None:
        for name in ("sequence", "epoch"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        if type(self.accepted) is not bool:
            raise ValueError("accepted must be a bool")
        timestamp = float(self.acknowledged_at_s)
        if not math.isfinite(timestamp) or timestamp < 0.0:
            raise ValueError("acknowledged_at_s must be finite and nonnegative")
        object.__setattr__(self, "acknowledged_at_s", timestamp)


@dataclass(frozen=True, slots=True)
class ImuSample:
    gyro_z_rad_s: float
    accel_x_m_s2: float
    accel_y_m_s2: float

    def __post_init__(self) -> None:
        for name in ("gyro_z_rad_s", "accel_x_m_s2", "accel_y_m_s2"):
            value = float(getattr(self, name))
            if not math.isfinite(value):
                raise ValueError(f"{name} must be finite")
            object.__setattr__(self, name, value)


@dataclass(frozen=True, slots=True)
class ExternalPoseSample:
    x_m: float
    y_m: float
    yaw_rad: float

    def __post_init__(self) -> None:
        for name in ("x_m", "y_m", "yaw_rad"):
            value = float(getattr(self, name))
            if not math.isfinite(value):
                raise ValueError(f"{name} must be finite")
            object.__setattr__(self, name, value)

# SPDX-License-Identifier: Apache-2.0
"""Structural interfaces implemented by future hardware-specific adapters."""
from __future__ import annotations

from typing import Mapping, Protocol, runtime_checkable

from src.coordination.dual_platform_sync import PlatformLinkPacket
from src.mobility.mecanum_kinematics import WheelSpeeds

from .contracts import (
    ActuatorCommand,
    CassetteId,
    CommandAcknowledgement,
    ExternalPoseSample,
    ImuSample,
    PlatformId,
    TimedReading,
)


@runtime_checkable
class MonotonicClockPort(Protocol):
    def now_s(self) -> float: ...


@runtime_checkable
class WheelActuatorPort(Protocol):
    def write_wheel_speeds(
        self, platform: PlatformId, command: ActuatorCommand[WheelSpeeds]
    ) -> CommandAcknowledgement: ...


@runtime_checkable
class LiftActuatorPort(Protocol):
    def set_height_mm(
        self, cassette: CassetteId, command: ActuatorCommand[float]
    ) -> CommandAcknowledgement: ...


@runtime_checkable
class CassetteDeploymentPort(Protocol):
    def set_deployed(
        self, cassette: CassetteId, command: ActuatorCommand[bool]
    ) -> CommandAcknowledgement: ...


@runtime_checkable
class MechanicalLockActuatorPort(Protocol):
    def set_engaged(
        self, cassette: CassetteId, command: ActuatorCommand[bool]
    ) -> CommandAcknowledgement: ...


@runtime_checkable
class HoldingBrakeActuatorPort(Protocol):
    def set_applied(
        self, cassette: CassetteId, command: ActuatorCommand[bool]
    ) -> CommandAcknowledgement: ...


@runtime_checkable
class CassetteMotionStopPort(Protocol):
    """Request a controlled software stop for one cassette axis."""

    def set_motion_stop(
        self, cassette: CassetteId, command: ActuatorCommand[bool]
    ) -> CommandAcknowledgement: ...


@runtime_checkable
class CassetteDeploymentFeedbackPort(Protocol):
    def read_deployment_states(self) -> Mapping[CassetteId, TimedReading[bool]]: ...


@runtime_checkable
class CassetteContactSensorPort(Protocol):
    def read_contact_states(self) -> Mapping[CassetteId, TimedReading[bool]]: ...


@runtime_checkable
class WheelEncoderPort(Protocol):
    def read_wheel_speeds(self, platform: PlatformId) -> TimedReading[WheelSpeeds]: ...


@runtime_checkable
class ImuPort(Protocol):
    def read_imu(self) -> TimedReading[ImuSample]: ...


@runtime_checkable
class ExternalPosePort(Protocol):
    def read_pose(self) -> TimedReading[ExternalPoseSample]: ...


@runtime_checkable
class LoadSensorPort(Protocol):
    def read_loads_n(self) -> Mapping[CassetteId, TimedReading[float]]: ...


@runtime_checkable
class HeightSensorPort(Protocol):
    def read_heights_mm(self) -> Mapping[CassetteId, TimedReading[float]]: ...


@runtime_checkable
class MechanicalLockFeedbackPort(Protocol):
    def read_lock_states(self) -> Mapping[CassetteId, TimedReading[bool]]: ...


@runtime_checkable
class BrakeFeedbackPort(Protocol):
    def read_brake_states(self) -> Mapping[CassetteId, TimedReading[bool]]: ...


@runtime_checkable
class EmergencyStopInputPort(Protocol):
    def read_emergency_stop(self) -> TimedReading[bool]: ...


@runtime_checkable
class GroundSupportSensorPort(Protocol):
    def read_ground_support(self) -> Mapping[CassetteId, TimedReading[bool]]: ...


@runtime_checkable
class PlatformLinkTransportPort(Protocol):
    def send_packet(self, packet: PlatformLinkPacket) -> None: ...

    def receive_packets(self, platform: PlatformId) -> tuple[PlatformLinkPacket, ...]: ...

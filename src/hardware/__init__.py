# SPDX-License-Identifier: Apache-2.0
"""Hardware-neutral contracts and adapters for future physical integration."""
from .contracts import (
    ActuatorCommand,
    CassetteId,
    CommandAcknowledgement,
    CommandHeader,
    ExternalPoseSample,
    ImuSample,
    PlatformId,
    TimedReading,
)
from .ports import (
    BrakeFeedbackPort,
    CassetteDeploymentPort,
    EmergencyStopInputPort,
    ExternalPosePort,
    GroundSupportSensorPort,
    HeightSensorPort,
    HoldingBrakeActuatorPort,
    ImuPort,
    LiftActuatorPort,
    LoadSensorPort,
    MechanicalLockActuatorPort,
    MechanicalLockFeedbackPort,
    MonotonicClockPort,
    PlatformLinkTransportPort,
    WheelActuatorPort,
    WheelEncoderPort,
)

__all__ = [
    "ActuatorCommand", "CassetteId", "CommandAcknowledgement", "CommandHeader",
    "ExternalPoseSample", "ImuSample", "PlatformId", "TimedReading",
    "BrakeFeedbackPort", "CassetteDeploymentPort", "EmergencyStopInputPort",
    "ExternalPosePort", "GroundSupportSensorPort", "HeightSensorPort",
    "HoldingBrakeActuatorPort", "ImuPort", "LiftActuatorPort", "LoadSensorPort",
    "MechanicalLockActuatorPort", "MechanicalLockFeedbackPort", "MonotonicClockPort",
    "PlatformLinkTransportPort", "WheelActuatorPort", "WheelEncoderPort",
]

from .gateway import (
    DriveDispatchResult,
    DualPlatformDriveGateway,
    FeedbackFreshnessGate,
    FeedbackStatus,
)

__all__ += [
    "DriveDispatchResult", "DualPlatformDriveGateway", "FeedbackFreshnessGate",
    "FeedbackStatus",
]

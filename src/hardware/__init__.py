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
    CassetteDeploymentFeedbackPort,
    CassetteContactSensorPort,
    CassetteMotionStopPort,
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
    "BrakeFeedbackPort", "CassetteDeploymentPort", "CassetteDeploymentFeedbackPort",
    "CassetteContactSensorPort", "CassetteMotionStopPort", "EmergencyStopInputPort",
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
    CassetteDispatchResult,
    FourCassetteActuatorGateway,
)

__all__ += [
    "DriveDispatchResult", "DualPlatformDriveGateway", "FeedbackFreshnessGate",
    "FeedbackStatus", "CassetteDispatchResult", "FourCassetteActuatorGateway",
]

from .telemetry import (
    MissionTelemetryCollector,
    MissionTelemetryPorts,
    TelemetryCollectionResult,
)

__all__ += [
    "MissionTelemetryCollector", "MissionTelemetryPorts", "TelemetryCollectionResult",
]

from .runtime import RuntimeStatus, RuntimeStep, VehicleMissionRuntime

__all__ += ["RuntimeStatus", "RuntimeStep", "VehicleMissionRuntime"]

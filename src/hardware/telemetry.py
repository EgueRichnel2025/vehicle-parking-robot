# SPDX-License-Identifier: Apache-2.0
"""Collect and validate hardware telemetry into one mission feedback snapshot."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping

from src.control.lift_supervisor import Sensors as LiftSensors, WHEELS
from src.control.mission_supervisor import MissionFeedback
from src.coordination import PlatformLinkPacket
from src.mobility import Pose2D, WheelSpeeds

from .contracts import (
    CassetteId,
    ExternalPoseSample,
    ImuSample,
    PlatformId,
    TimedReading,
)
from .gateway import FeedbackFreshnessGate
from .ports import (
    BrakeFeedbackPort,
    CassetteContactSensorPort,
    CassetteDeploymentFeedbackPort,
    EmergencyStopInputPort,
    ExternalPosePort,
    GroundSupportSensorPort,
    HeightSensorPort,
    ImuPort,
    LoadSensorPort,
    MechanicalLockFeedbackPort,
    MonotonicClockPort,
    PlatformLinkTransportPort,
    WheelEncoderPort,
)


@dataclass(frozen=True, slots=True)
class MissionTelemetryPorts:
    clock: MonotonicClockPort
    wheel_encoders: WheelEncoderPort
    imu: ImuPort
    external_pose: ExternalPosePort
    loads: LoadSensorPort
    heights: HeightSensorPort
    deployment: CassetteDeploymentFeedbackPort
    contacts: CassetteContactSensorPort
    locks: MechanicalLockFeedbackPort
    brakes: BrakeFeedbackPort
    emergency_stop: EmergencyStopInputPort
    ground_support: GroundSupportSensorPort
    platform_links: PlatformLinkTransportPort


@dataclass(frozen=True, slots=True)
class TelemetryCollectionResult:
    healthy: bool
    sampled_at_s: float | None
    feedback: MissionFeedback | None
    reasons: tuple[str, ...]
    channels_checked: int


class MissionTelemetryCollector:
    """Build MissionFeedback only from a complete, fresh and valid sensor set.

    On any collection, validity, freshness, timestamp or value-contract error,
    ``feedback`` is None. The caller must hold/stop the system and must not
    advance the mission using a previous snapshot as though it were current.
    """

    def __init__(
        self,
        ports: MissionTelemetryPorts,
        *,
        max_sensor_age_s: float = 0.1,
        channel_max_age_s: Mapping[str, float] | None = None,
    ) -> None:
        if not isinstance(ports, MissionTelemetryPorts):
            raise TypeError("ports must be a MissionTelemetryPorts bundle")
        self.ports = ports
        required = ["front_encoder", "rear_encoder", "imu", "external_pose", "emergency_stop"]
        for cassette in CassetteId:
            for signal in (
                "load", "height", "deployed", "contact", "lock", "brake", "ground_support"
            ):
                required.append(f"{signal}:{cassette.value}")
        self._freshness = FeedbackFreshnessGate(
            tuple(required), max_sensor_age_s, channel_max_age_s=channel_max_age_s
        )

    @staticmethod
    def _failure(reason: str, channels_checked: int = 0) -> TelemetryCollectionResult:
        return TelemetryCollectionResult(False, None, None, (reason,), channels_checked)

    @staticmethod
    def _read_mapping(
        name: str,
        mapping: object,
        *,
        reasons: list[str],
        readings: dict[str, TimedReading[object]],
    ) -> dict[CassetteId, TimedReading[object]]:
        result: dict[CassetteId, TimedReading[object]] = {}
        if not isinstance(mapping, Mapping):
            reasons.append(f"{name}: adapter did not return a mapping")
            return result
        for cassette in CassetteId:
            reading = mapping.get(cassette)
            if reading is None:
                reading = mapping.get(cassette.value)
            channel = f"{name}:{cassette.value}"
            if not isinstance(reading, TimedReading):
                reasons.append(f"{channel}: missing or invalid reading contract")
                continue
            result[cassette] = reading
            readings[channel] = reading
        extra_keys = set(mapping.keys()) - set(CassetteId) - {cassette.value for cassette in CassetteId}
        if extra_keys:
            reasons.append(f"{name}: unexpected cassette keys {sorted(map(str, extra_keys))}")
        return result

    @staticmethod
    def _numeric_values(
        name: str,
        mapped: Mapping[CassetteId, TimedReading[object]],
        *,
        reasons: list[str],
        nonnegative: bool,
    ) -> dict[str, float]:
        values: dict[str, float] = {}
        for cassette, reading in mapped.items():
            try:
                if isinstance(reading.value, bool):
                    raise ValueError("boolean is not a numeric measurement")
                value = float(reading.value)
            except (TypeError, ValueError, OverflowError):
                reasons.append(f"{name}:{cassette.value}: non-numeric measurement")
                continue
            if not math.isfinite(value) or (nonnegative and value < 0.0):
                reasons.append(f"{name}:{cassette.value}: measurement out of range")
                continue
            values[cassette.value] = value
        return values

    @staticmethod
    def _boolean_values(
        name: str,
        mapped: Mapping[CassetteId, TimedReading[object]],
        *,
        reasons: list[str],
    ) -> dict[str, bool]:
        values: dict[str, bool] = {}
        for cassette, reading in mapped.items():
            if type(reading.value) is not bool:
                reasons.append(f"{name}:{cassette.value}: expected bool state")
                continue
            values[cassette.value] = reading.value
        return values

    def collect(
        self,
        *,
        insertion_clearance_verified: bool = False,
        parking_surface_verified: bool = False,
    ) -> TelemetryCollectionResult:
        if type(insertion_clearance_verified) is not bool or type(parking_surface_verified) is not bool:
            raise ValueError("independent mission verification flags must be bool values")
        reasons: list[str] = []
        readings: dict[str, TimedReading[object]] = {}
        try:
            started_at_s = float(self.ports.clock.now_s())
        except Exception as exc:
            return self._failure(f"monotonic clock read failed: {type(exc).__name__}: {exc}")
        if not math.isfinite(started_at_s) or started_at_s < 0.0:
            return self._failure("monotonic clock returned an invalid timestamp")

        def read_one(channel: str, operation):
            try:
                value = operation()
            except Exception as exc:
                reasons.append(f"{channel}: read failed: {type(exc).__name__}: {exc}")
                return None
            if not isinstance(value, TimedReading):
                reasons.append(f"{channel}: missing or invalid reading contract")
                return None
            readings[channel] = value
            return value

        front = read_one("front_encoder", lambda: self.ports.wheel_encoders.read_wheel_speeds(PlatformId.FRONT))
        rear = read_one("rear_encoder", lambda: self.ports.wheel_encoders.read_wheel_speeds(PlatformId.REAR))
        imu = read_one("imu", self.ports.imu.read_imu)
        external = read_one("external_pose", self.ports.external_pose.read_pose)
        emergency = read_one("emergency_stop", self.ports.emergency_stop.read_emergency_stop)

        load_map = self._read_mapping(
            "load", self._safe_mapping_read("load", self.ports.loads.read_loads_n, reasons),
            reasons=reasons, readings=readings,
        )
        height_map = self._read_mapping(
            "height", self._safe_mapping_read("height", self.ports.heights.read_heights_mm, reasons),
            reasons=reasons, readings=readings,
        )
        deployed_map = self._read_mapping(
            "deployed", self._safe_mapping_read("deployed", self.ports.deployment.read_deployment_states, reasons),
            reasons=reasons, readings=readings,
        )
        contact_map = self._read_mapping(
            "contact", self._safe_mapping_read("contact", self.ports.contacts.read_contact_states, reasons),
            reasons=reasons, readings=readings,
        )
        lock_map = self._read_mapping(
            "lock", self._safe_mapping_read("lock", self.ports.locks.read_lock_states, reasons),
            reasons=reasons, readings=readings,
        )
        brake_map = self._read_mapping(
            "brake", self._safe_mapping_read("brake", self.ports.brakes.read_brake_states, reasons),
            reasons=reasons, readings=readings,
        )
        support_map = self._read_mapping(
            "ground_support", self._safe_mapping_read(
                "ground_support", self.ports.ground_support.read_ground_support, reasons
            ),
            reasons=reasons, readings=readings,
        )

        link_packets: dict[PlatformId, tuple[PlatformLinkPacket, ...]] = {}
        for platform in (PlatformId.FRONT, PlatformId.REAR):
            try:
                packets = self.ports.platform_links.receive_packets(platform)
            except Exception as exc:
                reasons.append(f"{platform.value}_link: receive failed: {type(exc).__name__}: {exc}")
                continue
            if not isinstance(packets, tuple) or any(
                not isinstance(packet, PlatformLinkPacket) or packet.platform_id != platform.value
                for packet in packets
            ):
                reasons.append(f"{platform.value}_link: invalid packet collection")
                continue
            link_packets[platform] = packets

        try:
            completed_at_s = float(self.ports.clock.now_s())
        except Exception as exc:
            reasons.append(f"monotonic clock read after collection failed: {type(exc).__name__}: {exc}")
            completed_at_s = float("nan")
        if not math.isfinite(completed_at_s) or completed_at_s < started_at_s:
            reasons.append("monotonic clock moved backwards or became invalid during collection")

        freshness = self._freshness.assess(readings, now_s=completed_at_s) if math.isfinite(completed_at_s) and completed_at_s >= 0.0 else None
        if freshness is not None and not freshness.healthy:
            reasons.extend(freshness.reasons)

        if front is not None and not isinstance(front.value, WheelSpeeds):
            reasons.append("front_encoder: expected WheelSpeeds")
        if rear is not None and not isinstance(rear.value, WheelSpeeds):
            reasons.append("rear_encoder: expected WheelSpeeds")
        if imu is not None and not isinstance(imu.value, ImuSample):
            reasons.append("imu: expected ImuSample")
        if external is not None and not isinstance(external.value, ExternalPoseSample):
            reasons.append("external_pose: expected ExternalPoseSample")
        if emergency is not None and type(emergency.value) is not bool:
            reasons.append("emergency_stop: expected bool state")

        loads = self._numeric_values("load", load_map, reasons=reasons, nonnegative=True)
        heights = self._numeric_values("height", height_map, reasons=reasons, nonnegative=True)
        deployed = self._boolean_values("deployed", deployed_map, reasons=reasons)
        contacts = self._boolean_values("contact", contact_map, reasons=reasons)
        locks = self._boolean_values("lock", lock_map, reasons=reasons)
        brakes = self._boolean_values("brake", brake_map, reasons=reasons)
        support = self._boolean_values("ground_support", support_map, reasons=reasons)

        if not reasons:
            assert front is not None and rear is not None and imu is not None
            assert external is not None and emergency is not None
            sensors = LiftSensors(
                deployed=deployed,
                contact=contacts,
                height_mm=heights,
                load_n=loads,
                lock_engaged=locks,
                ground_support_confirmed=support,
                height_valid={wheel: True for wheel in WHEELS},
                load_valid={wheel: True for wheel in WHEELS},
                brakes_applied=all(brakes.values()),
                emergency_stop=emergency.value,
            )
            feedback = MissionFeedback(
                front_encoder_wheels=front.value,
                rear_encoder_wheels=rear.value,
                lift_sensors=sensors,
                imu_yaw_rate_rad_s=imu.value.gyro_z_rad_s,
                external_pose=Pose2D(external.value.x_m, external.value.y_m, external.value.yaw_rad),
                front_link_packets=link_packets[PlatformId.FRONT],
                rear_link_packets=link_packets[PlatformId.REAR],
                insertion_clearance_verified=insertion_clearance_verified,
                parking_surface_verified=parking_surface_verified,
            )
            return TelemetryCollectionResult(
                True, completed_at_s, feedback, (), len(self._freshness.required_channels)
            )
        return TelemetryCollectionResult(
            False, completed_at_s if math.isfinite(completed_at_s) else None,
            None, tuple(dict.fromkeys(reasons)), len(readings),
        )

    @staticmethod
    def _safe_mapping_read(name: str, operation, reasons: list[str]):
        try:
            return operation()
        except Exception as exc:
            reasons.append(f"{name}: read failed: {type(exc).__name__}: {exc}")
            return None

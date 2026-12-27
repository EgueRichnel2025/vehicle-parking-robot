# SPDX-License-Identifier: Apache-2.0
"""Communication and motion synchronisation supervision for paired platforms."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import TYPE_CHECKING, Iterable

if TYPE_CHECKING:
    from src.control.dual_platform_mobility import DualPlatformOdometry


class SynchronizationHealthLevel(str, Enum):
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    FAULT = "FAULT"


@dataclass(frozen=True, slots=True)
class PlatformLinkPacket:
    """Heartbeat carrying the latest command accepted by one platform."""

    platform_id: str
    heartbeat_sequence: int
    command_sequence: int
    command_epoch: int
    sent_at_s: float

    def __post_init__(self) -> None:
        if self.platform_id not in {"front", "rear"}:
            raise ValueError("platform_id must be 'front' or 'rear'")
        for name in ("heartbeat_sequence", "command_sequence", "command_epoch"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        sent = float(self.sent_at_s)
        if not math.isfinite(sent) or sent < 0.0:
            raise ValueError("sent_at_s must be finite and nonnegative")
        object.__setattr__(self, "sent_at_s", sent)


@dataclass(frozen=True, slots=True)
class DualPlatformSyncConfig:
    heartbeat_degraded_after_s: float = 0.15
    heartbeat_fault_after_s: float = 0.45
    command_progress_degraded_after_s: float = 0.15
    command_progress_fault_after_s: float = 0.45
    maximum_command_sequence_skew_degraded: int = 2
    maximum_command_sequence_skew_fault: int = 6
    duplicate_packet_degraded_streak: int = 3
    duplicate_packet_fault_streak: int = 8
    position_disagreement_degraded_m: float = 0.025
    position_disagreement_fault_m: float = 0.08
    heading_disagreement_degraded_rad: float = 0.04
    heading_disagreement_fault_rad: float = 0.12
    twist_disagreement_degraded_m_s: float = 0.05
    twist_disagreement_fault_m_s: float = 0.16
    yaw_rate_disagreement_degraded_rad_s: float = 0.06
    yaw_rate_disagreement_fault_rad_s: float = 0.18
    degraded_speed_scale: float = 0.5
    healthy_recovery_samples: int = 5

    def __post_init__(self) -> None:
        positive = (
            "heartbeat_degraded_after_s", "heartbeat_fault_after_s",
            "command_progress_degraded_after_s", "command_progress_fault_after_s",
            "position_disagreement_degraded_m", "position_disagreement_fault_m",
            "heading_disagreement_degraded_rad", "heading_disagreement_fault_rad",
            "twist_disagreement_degraded_m_s", "twist_disagreement_fault_m_s",
            "yaw_rate_disagreement_degraded_rad_s", "yaw_rate_disagreement_fault_rad_s",
        )
        for name in positive:
            value = float(getattr(self, name))
            if not math.isfinite(value) or value <= 0.0:
                raise ValueError(f"{name} must be finite and greater than zero")
            object.__setattr__(self, name, value)
        if self.heartbeat_fault_after_s <= self.heartbeat_degraded_after_s:
            raise ValueError("heartbeat fault timeout must exceed degraded timeout")
        if self.command_progress_fault_after_s <= self.command_progress_degraded_after_s:
            raise ValueError("command progress fault timeout must exceed degraded timeout")
        ordered = (
            (self.maximum_command_sequence_skew_degraded,
             self.maximum_command_sequence_skew_fault, "command sequence skew"),
            (self.duplicate_packet_degraded_streak,
             self.duplicate_packet_fault_streak, "duplicate packet streak"),
        )
        for degraded, fault, name in ordered:
            if (isinstance(degraded, bool) or isinstance(fault, bool)
                    or not isinstance(degraded, int) or not isinstance(fault, int)
                    or degraded < 0 or fault <= degraded):
                raise ValueError(f"fault {name} threshold must exceed its nonnegative degraded threshold")
        pairs = (
            (self.position_disagreement_degraded_m, self.position_disagreement_fault_m),
            (self.heading_disagreement_degraded_rad, self.heading_disagreement_fault_rad),
            (self.twist_disagreement_degraded_m_s, self.twist_disagreement_fault_m_s),
            (self.yaw_rate_disagreement_degraded_rad_s, self.yaw_rate_disagreement_fault_rad_s),
        )
        if any(fault <= degraded for degraded, fault in pairs):
            raise ValueError("each disagreement fault threshold must exceed its degraded threshold")
        scale = float(self.degraded_speed_scale)
        if not math.isfinite(scale) or not 0.0 < scale < 1.0:
            raise ValueError("degraded_speed_scale must be between zero and one")
        object.__setattr__(self, "degraded_speed_scale", scale)
        if (isinstance(self.healthy_recovery_samples, bool)
                or not isinstance(self.healthy_recovery_samples, int)
                or self.healthy_recovery_samples < 1):
            raise ValueError("healthy_recovery_samples must be a positive integer")


@dataclass(frozen=True, slots=True)
class DualPlatformSyncStatus:
    level: SynchronizationHealthLevel
    reasons: tuple[str, ...]
    front_heartbeat_age_s: float
    rear_heartbeat_age_s: float
    front_command_age_s: float
    rear_command_age_s: float
    front_command_sequence: int | None
    rear_command_sequence: int | None
    command_sequence_skew: int | None
    duplicate_packet_streak: int
    position_disagreement_m: float | None
    heading_disagreement_rad: float | None
    twist_disagreement_m_s: float | None
    yaw_rate_disagreement_rad_s: float | None
    speed_scale: float

    @property
    def healthy(self) -> bool:
        return self.level == SynchronizationHealthLevel.HEALTHY

    @property
    def degraded(self) -> bool:
        return self.level == SynchronizationHealthLevel.DEGRADED

    @property
    def faulted(self) -> bool:
        return self.level == SynchronizationHealthLevel.FAULT


class DualPlatformSyncSupervisor:
    """Latch communication or relative-motion faults until a new epoch is armed.

    Heartbeats are expected to carry the newest command sequence accepted by
    each platform. Duplicate/out-of-order packets never refresh freshness.
    Re-arming clears packet history and requires a strictly newer command
    epoch, so pre-fault packets cannot silently restart either platform.
    """

    def __init__(self, expected_command_epoch: int = 0,
                 config: DualPlatformSyncConfig = DualPlatformSyncConfig()) -> None:
        if isinstance(expected_command_epoch, bool) or not isinstance(expected_command_epoch, int) or expected_command_epoch < 0:
            raise ValueError("expected_command_epoch must be a nonnegative integer")
        self.config = config
        self.expected_command_epoch = expected_command_epoch
        self.time_s = 0.0
        self._epoch_start_time_s = 0.0
        self._last_packets: dict[str, PlatformLinkPacket | None] = {"front": None, "rear": None}
        self._last_receive_time: dict[str, float | None] = {"front": None, "rear": None}
        self._last_command_progress_time: dict[str, float | None] = {"front": None, "rear": None}
        self._duplicate_streaks = {"front": 0, "rear": 0}
        self._duplicate_packet_streak = 0
        self._fault_reason = ""
        self._healthy_streak = 0
        self.last_status = self._make_status(SynchronizationHealthLevel.DEGRADED,
                                              ("en attente des premiers heartbeats des deux plateformes",), None)

    @property
    def faulted(self) -> bool:
        return bool(self._fault_reason)

    @property
    def fault_reason(self) -> str:
        return self._fault_reason

    def _latch_fault(self, reason: str) -> None:
        if not self._fault_reason:
            self._fault_reason = reason

    def _receive(self, platform_id: str, packets: Iterable[PlatformLinkPacket]) -> None:
        for packet in packets:
            if packet.platform_id != platform_id:
                raise ValueError(f"{platform_id} link received a {packet.platform_id} packet")
            if packet.command_epoch < self.expected_command_epoch:
                # A packet already in flight before a verified re-arm is stale,
                # not a new fault and never a freshness/sequence refresh.
                continue
            if packet.command_epoch > self.expected_command_epoch:
                self._latch_fault(
                    f"epoch de commande futur sur {platform_id}: "
                    f"{packet.command_epoch} attendu {self.expected_command_epoch}"
                )
                continue
            previous = self._last_packets[platform_id]
            if previous is not None and packet.heartbeat_sequence <= previous.heartbeat_sequence:
                self._duplicate_streaks[platform_id] += 1
                continue
            if previous is not None and packet.command_sequence < previous.command_sequence:
                self._duplicate_streaks[platform_id] += 1
                continue
            self._last_packets[platform_id] = packet
            self._last_receive_time[platform_id] = self.time_s
            if previous is None or packet.command_sequence > previous.command_sequence:
                self._last_command_progress_time[platform_id] = self.time_s
            self._duplicate_streaks[platform_id] = 0

    def update(self, dt_s: float, *,
               front_packets: Iterable[PlatformLinkPacket] = (),
               rear_packets: Iterable[PlatformLinkPacket] = (),
               odometry: DualPlatformOdometry | None = None) -> DualPlatformSyncStatus:
        dt = float(dt_s)
        if not math.isfinite(dt) or dt <= 0.0:
            raise ValueError("dt_s must be finite and greater than zero")
        self.time_s += dt
        self._receive("front", front_packets)
        self._receive("rear", rear_packets)
        self._duplicate_packet_streak = max(self._duplicate_streaks.values())

        ages = {
            key: (self.time_s - self._epoch_start_time_s if self._last_receive_time[key] is None
                  else self.time_s - self._last_receive_time[key])
            for key in ("front", "rear")
        }
        command_ages = {
            key: (self.time_s - self._epoch_start_time_s if self._last_command_progress_time[key] is None
                  else self.time_s - self._last_command_progress_time[key])
            for key in ("front", "rear")
        }
        front = self._last_packets["front"]
        rear = self._last_packets["rear"]
        front_seq = front.command_sequence if front else None
        rear_seq = rear.command_sequence if rear else None
        skew = abs(front_seq - rear_seq) if front_seq is not None and rear_seq is not None else None
        reasons: list[str] = []
        fault_reasons: list[str] = []

        for platform_id, age in ages.items():
            if age >= self.config.heartbeat_fault_after_s:
                fault_reasons.append(f"heartbeat {platform_id} absent depuis {age:.3f} s")
            elif age >= self.config.heartbeat_degraded_after_s:
                reasons.append(f"heartbeat {platform_id} vieillissant ({age:.3f} s)")
        for platform_id, age in command_ages.items():
            if age >= self.config.command_progress_fault_after_s:
                fault_reasons.append(f"commande {platform_id} non renouvelée depuis {age:.3f} s")
            elif age >= self.config.command_progress_degraded_after_s:
                reasons.append(f"commande {platform_id} non renouvelée ({age:.3f} s)")
        if front is None or rear is None:
            reasons.append("télémétrie manquante pour une plateforme")
        if skew is not None:
            if skew >= self.config.maximum_command_sequence_skew_fault:
                fault_reasons.append(f"désalignement des commandes: {skew} séquences")
            elif skew > self.config.maximum_command_sequence_skew_degraded:
                reasons.append(f"retard de commande entre plateformes: {skew} séquences")
        if self._duplicate_packet_streak >= self.config.duplicate_packet_fault_streak:
            fault_reasons.append(f"paquets répétés ou réordonnés: {self._duplicate_packet_streak} consécutifs")
        elif self._duplicate_packet_streak >= self.config.duplicate_packet_degraded_streak:
            reasons.append(f"paquets répétés ou réordonnés: {self._duplicate_packet_streak} consécutifs")

        metrics: dict[str, float | None] = {
            "position_disagreement_m": None,
            "heading_disagreement_rad": None,
            "twist_disagreement_m_s": None,
            "yaw_rate_disagreement_rad_s": None,
        }
        if odometry is not None:
            metrics = {
                "position_disagreement_m": odometry.displacement_disagreement_m,
                "heading_disagreement_rad": odometry.heading_disagreement_rad,
                "twist_disagreement_m_s": odometry.twist_disagreement_m_s,
                "yaw_rate_disagreement_rad_s": odometry.yaw_rate_disagreement_rad_s,
            }
            thresholds = (
                ("position_disagreement_m", self.config.position_disagreement_degraded_m,
                 self.config.position_disagreement_fault_m),
                ("heading_disagreement_rad", self.config.heading_disagreement_degraded_rad,
                 self.config.heading_disagreement_fault_rad),
                ("twist_disagreement_m_s", self.config.twist_disagreement_degraded_m_s,
                 self.config.twist_disagreement_fault_m_s),
                ("yaw_rate_disagreement_rad_s", self.config.yaw_rate_disagreement_degraded_rad_s,
                 self.config.yaw_rate_disagreement_fault_rad_s),
            )
            for name, degraded_limit, fault_limit in thresholds:
                measured = metrics[name]
                if measured is None or not math.isfinite(measured):
                    fault_reasons.append(f"mesure de synchronisation invalide: {name}")
                elif measured >= fault_limit:
                    fault_reasons.append(f"{name} critique: {measured:.4f}")
                elif measured > degraded_limit:
                    reasons.append(f"{name} élevé: {measured:.4f}")

        if fault_reasons:
            self._latch_fault("; ".join(fault_reasons))
        if self.faulted:
            level = SynchronizationHealthLevel.FAULT
            reasons_out = (self._fault_reason,)
            speed_scale = 0.0
        elif reasons:
            level = SynchronizationHealthLevel.DEGRADED
            self._healthy_streak = 0
            reasons_out = tuple(reasons)
            speed_scale = self.config.degraded_speed_scale
        elif self.last_status.level == SynchronizationHealthLevel.DEGRADED:
            self._healthy_streak += 1
            if self._healthy_streak < self.config.healthy_recovery_samples:
                level = SynchronizationHealthLevel.DEGRADED
                reasons_out = (f"stabilisation de la synchronisation ({self._healthy_streak}/"
                               f"{self.config.healthy_recovery_samples})",)
                speed_scale = self.config.degraded_speed_scale
            else:
                level = SynchronizationHealthLevel.HEALTHY
                reasons_out = ()
                speed_scale = 1.0
        else:
            level = SynchronizationHealthLevel.HEALTHY
            reasons_out = ()
            speed_scale = 1.0
        self.last_status = self._make_status(level, reasons_out, skew, ages, command_ages,
                                             front_seq, rear_seq, metrics, speed_scale)
        return self.last_status

    def _make_status(self, level: SynchronizationHealthLevel, reasons: tuple[str, ...],
                     skew: int | None, ages: dict[str, float] | None = None,
                     command_ages: dict[str, float] | None = None,
                     front_seq: int | None = None, rear_seq: int | None = None,
                     metrics: dict[str, float | None] | None = None,
                     speed_scale: float | None = None) -> DualPlatformSyncStatus:
        ages = ages or {"front": math.inf, "rear": math.inf}
        command_ages = command_ages or {"front": math.inf, "rear": math.inf}
        metrics = metrics or {}
        return DualPlatformSyncStatus(
            level, reasons, ages["front"], ages["rear"],
            command_ages["front"], command_ages["rear"], front_seq, rear_seq, skew,
            self._duplicate_packet_streak,
            metrics.get("position_disagreement_m"), metrics.get("heading_disagreement_rad"),
            metrics.get("twist_disagreement_m_s"), metrics.get("yaw_rate_disagreement_rad_s"),
            (self.config.degraded_speed_scale if speed_scale is None else speed_scale),
        )

    def reset_fault(self, *, feedback_verified: bool = False,
                    new_command_epoch: int | None = None) -> None:
        if not feedback_verified:
            raise RuntimeError("réarmement refusé sans vérification explicite des deux plateformes")
        if (isinstance(new_command_epoch, bool) or not isinstance(new_command_epoch, int)
                or new_command_epoch <= self.expected_command_epoch):
            raise RuntimeError("un nouvel epoch de commande strictement supérieur est requis")
        self.expected_command_epoch = new_command_epoch
        self._epoch_start_time_s = self.time_s
        self._last_packets = {"front": None, "rear": None}
        self._last_receive_time = {"front": None, "rear": None}
        self._last_command_progress_time = {"front": None, "rear": None}
        self._duplicate_streaks = {"front": 0, "rear": 0}
        self._duplicate_packet_streak = 0
        self._fault_reason = ""
        self._healthy_streak = 0
        self.last_status = self._make_status(
            SynchronizationHealthLevel.DEGRADED,
            ("réarmé; attente des heartbeats du nouvel epoch",), None,
        )

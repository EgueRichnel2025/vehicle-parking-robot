# SPDX-License-Identifier: Apache-2.0
"""Deterministic packet transport emulator for paired platform links."""
from __future__ import annotations

from dataclasses import dataclass
import heapq
import math
import random

from src.coordination import PlatformLinkPacket


@dataclass(frozen=True, slots=True)
class PlatformLinkEmulatorConfig:
    latency_s: float = 0.02
    jitter_s: float = 0.0
    packet_loss_probability: float = 0.0
    duplicate_probability: float = 0.0

    def __post_init__(self) -> None:
        for name in ("latency_s", "jitter_s", "packet_loss_probability", "duplicate_probability"):
            value = float(getattr(self, name))
            if not math.isfinite(value) or value < 0.0:
                raise ValueError(f"{name} must be finite and nonnegative")
            if name.endswith("_probability") and value >= 1.0:
                raise ValueError(f"{name} must be less than one")
            object.__setattr__(self, name, value)


class DualPlatformLinkEmulator:
    """Emulate per-platform latency, jitter, packet loss and duplicate delivery.

    Random delivery jitter naturally reorders packets. The receiver, not this
    transport, decides whether a late packet is still useful. This component
    models packet transport only; it is not a model of a specific radio or bus.
    """

    def __init__(self, front_config: PlatformLinkEmulatorConfig = PlatformLinkEmulatorConfig(),
                 rear_config: PlatformLinkEmulatorConfig = PlatformLinkEmulatorConfig(),
                 seed: int = 20261227) -> None:
        self.configs = {"front": front_config, "rear": rear_config}
        self.randomizer = random.Random(seed)
        self._available = {"front": True, "rear": True}
        self._heartbeat_sequence = {"front": 0, "rear": 0}
        self._queue: list[tuple[float, int, PlatformLinkPacket]] = []
        self._order = 0
        self._last_time_s = -math.inf

    def set_availability(self, *, front: bool | None = None,
                          rear: bool | None = None) -> None:
        """Inject or clear a persistent communication outage."""
        if front is not None:
            self._available["front"] = bool(front)
        if rear is not None:
            self._available["rear"] = bool(rear)

    def _enqueue(self, platform_id: str, now_s: float,
                 command_sequence: int, command_epoch: int) -> None:
        if not self._available[platform_id]:
            return
        config = self.configs[platform_id]
        self._heartbeat_sequence[platform_id] += 1
        if self.randomizer.random() < config.packet_loss_probability:
            return
        packet = PlatformLinkPacket(
            platform_id, self._heartbeat_sequence[platform_id],
            command_sequence, command_epoch, now_s,
        )
        copies = 2 if self.randomizer.random() < config.duplicate_probability else 1
        for _ in range(copies):
            jitter = self.randomizer.uniform(-config.jitter_s, config.jitter_s)
            delivery_time = now_s + max(0.0, config.latency_s + jitter)
            self._order += 1
            heapq.heappush(self._queue, (delivery_time, self._order, packet))

    def step(self, now_s: float, *, command_sequence: int,
             command_epoch: int = 0) -> tuple[tuple[PlatformLinkPacket, ...], tuple[PlatformLinkPacket, ...]]:
        now = float(now_s)
        if not math.isfinite(now) or now < 0.0 or now < self._last_time_s:
            raise ValueError("now_s must be finite, nonnegative and monotonic")
        if (isinstance(command_sequence, bool) or not isinstance(command_sequence, int)
                or command_sequence < 0):
            raise ValueError("command_sequence must be a nonnegative integer")
        if isinstance(command_epoch, bool) or not isinstance(command_epoch, int) or command_epoch < 0:
            raise ValueError("command_epoch must be a nonnegative integer")
        self._last_time_s = now
        self._enqueue("front", now, command_sequence, command_epoch)
        self._enqueue("rear", now, command_sequence, command_epoch)
        delivered: dict[str, list[PlatformLinkPacket]] = {"front": [], "rear": []}
        while self._queue and self._queue[0][0] <= now + 1e-12:
            _, _, packet = heapq.heappop(self._queue)
            delivered[packet.platform_id].append(packet)
        return tuple(delivered["front"]), tuple(delivered["rear"])

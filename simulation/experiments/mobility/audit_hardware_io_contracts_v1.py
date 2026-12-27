#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Deterministic fake-HAL audit of the V1 hardware I/O boundary."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.control.dual_platform_mobility import DualPlatformDriveCommand, PlatformDriveCommand
from src.hardware import (
    ActuatorCommand,
    CommandAcknowledgement,
    DualPlatformDriveGateway,
    FeedbackFreshnessGate,
    PlatformId,
    TimedReading,
)
from src.mobility import BodyTwist, WheelSpeeds

OUTPUT_CSV = ROOT / "simulation/results/hardware_io_contracts_v1.csv"
OUTPUT_JSON = ROOT / "simulation/results/hardware_io_contracts_v1.json"


class FakeClock:
    def __init__(self, now_s: float = 10.0) -> None:
        self.now = now_s

    def now_s(self) -> float:
        return self.now


class FakeWheelActuator:
    def __init__(self, clock: FakeClock, reject: PlatformId | None = None) -> None:
        self.clock = clock
        self.reject = reject
        self.writes: list[str] = []

    def write_wheel_speeds(
        self, platform: PlatformId, command: ActuatorCommand[WheelSpeeds]
    ) -> CommandAcknowledgement:
        self.writes.append(platform.value)
        return CommandAcknowledgement(
            sequence=command.header.sequence,
            epoch=command.header.epoch,
            accepted=platform != self.reject,
            acknowledged_at_s=self.clock.now,
        )


def _drive_command() -> DualPlatformDriveCommand:
    twist = BodyTwist(0.15, -0.02, 0.03)
    front = PlatformDriveCommand(
        twist, twist, twist, WheelSpeeds(1.0, 1.1, 0.9, 1.2), 1.0
    )
    rear = PlatformDriveCommand(
        twist, twist, twist, WheelSpeeds(1.0, 1.1, 0.9, 1.2), 1.0
    )
    return DualPlatformDriveCommand(front, rear, 0.0, 0.0)


def _row(name: str, accepted: bool, faulted: bool, writes: list[str], detail: str):
    return {
        "scenario": name,
        "accepted": accepted,
        "faulted": faulted,
        "actuator_writes": len(writes),
        "write_order": ";".join(writes),
        "detail": detail,
    }


def run_audit() -> dict[str, object]:
    rows: list[dict[str, object]] = []

    clock = FakeClock()
    actuator = FakeWheelActuator(clock)
    gateway = DualPlatformDriveGateway(actuator, clock)
    nominal = gateway.dispatch(_drive_command(), sequence=1, epoch=0, drive_permit=True)
    rows.append(_row("paired_nominal", nominal.accepted, nominal.faulted,
                     actuator.writes, nominal.reason))

    clock = FakeClock()
    actuator = FakeWheelActuator(clock)
    gateway = DualPlatformDriveGateway(actuator, clock)
    denied = gateway.dispatch(_drive_command(), sequence=1, epoch=0, drive_permit=False)
    missing_permit_blocked = not denied.accepted and not actuator.writes
    rows.append(_row("drive_permit_missing", denied.accepted, denied.faulted,
                     actuator.writes, denied.reason))

    freshness = FeedbackFreshnessGate(("front_encoder", "rear_encoder", "estop"), 0.1)
    stale = freshness.assess({
        "front_encoder": TimedReading("ok", 3, 9.98),
        "rear_encoder": TimedReading("ok", 4, 9.70),
        "estop": TimedReading(False, 8, 9.99),
    }, now_s=10.0)
    rows.append(_row("stale_required_feedback", stale.healthy, False, [], "; ".join(stale.reasons)))

    clock = FakeClock()
    actuator = FakeWheelActuator(clock, reject=PlatformId.REAR)
    gateway = DualPlatformDriveGateway(actuator, clock)
    rejected = gateway.dispatch(_drive_command(), sequence=1, epoch=0, drive_permit=True)
    after_fault = gateway.dispatch(_drive_command(), sequence=2, epoch=0, drive_permit=True)
    rear_ack_fault_latched = (
        rejected.faulted and after_fault.faulted and len(actuator.writes) == 2
    )
    details = f"{rejected.reason}; subsequent write blocked={not after_fault.accepted}"
    rows.append(_row("rear_ack_rejected_latches", rejected.accepted, rejected.faulted,
                     actuator.writes, details))

    clock = FakeClock(10.2)
    actuator = FakeWheelActuator(clock)
    gateway = DualPlatformDriveGateway(actuator, clock, command_ttl_s=0.1, max_issue_age_s=1.0)
    expired = gateway.dispatch(
        _drive_command(), sequence=1, epoch=0, drive_permit=True, issued_at_s=10.0
    )
    expired_blocked = not expired.accepted and not actuator.writes
    rows.append(_row("expired_command", expired.accepted, expired.faulted,
                     actuator.writes, expired.reason))

    return {
        "audit": "hardware_io_contracts_v1",
        "model": "deterministic_fake_hal_only",
        "scenario_count": len(rows),
        "nominal_pair_accepted": nominal.accepted,
        "missing_permit_blocked_without_writes": missing_permit_blocked,
        "stale_feedback_rejected": not stale.healthy,
        "rear_ack_fault_latched": rear_ack_fault_latched,
        "expired_command_blocked_without_writes": expired_blocked,
        "rows": rows,
        "physical_hardware_validation": False,
    }


def main() -> None:
    result = run_audit()
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=list(result["rows"][0].keys()), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["rows"])
    OUTPUT_JSON.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps({key: value for key, value in result.items() if key != "rows"},
                     indent=2, ensure_ascii=False))
    print(f"CSV: {OUTPUT_CSV.relative_to(ROOT)}")
    print(f"JSON: {OUTPUT_JSON.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

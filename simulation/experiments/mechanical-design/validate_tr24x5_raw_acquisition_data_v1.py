#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Validate raw TR24x5 synchronized acquisition CSV integrity; never validate safety."""
from __future__ import annotations

import argparse
import csv
import json
import math
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_INPUT = ROOT / "simulation/inputs/mechanical-design/tr24x5_drive_cycle_measurements_template_v2.csv"
DEFAULT_OUTPUT = ROOT / "simulation/results/tr24x5_raw_data_quality_v1/tr24x5_raw_data_quality_report_v1.json"
REQUIRED = ("sample_counter", "time_monotonic_s", "daq_clock_id", "test_id", "timestamp_iso", "cycle_id", "configuration_id", "quality_flag")
NUMERIC = (
    "position_mm", "motor_speed_rpm", "gearbox_output_speed_rpm",
    "left_screw_speed_rpm", "right_screw_speed_rpm", "motor_shaft_torque_Nm",
    "gearbox_output_torque_Nm", "left_screw_torque_Nm", "right_screw_torque_Nm",
    "dc_bus_voltage_V", "dc_bus_current_A", "phase_current_rms_A",
    "phase_current_peak_A", "motor_case_temperature_C", "motor_winding_temperature_C",
    "drive_temperature_C", "gearbox_temperature_C", "left_bearing_temperature_C",
    "right_bearing_temperature_C", "load_mass_kg", "load_eccentricity_mm",
    "ambient_temperature_C",
)
BAD_FLAGS = {"SATURATED", "CLIPPED", "DROPPED", "INVALID", "OVERRANGE", "CLOCK_ERROR"}


def _float(value: str, line: int, field: str) -> float | None:
    value = (value or "").strip()
    if not value:
        return None
    try:
        number = float(value)
    except ValueError as exc:
        raise ValueError(f"line {line}: {field} is not numeric: {value!r}") from exc
    if not math.isfinite(number):
        raise ValueError(f"line {line}: {field} is not finite")
    return number


def validate(path: Path, output: Path | None = DEFAULT_OUTPUT) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(path)
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        headers = list(reader.fieldnames or [])
        missing = sorted(set(REQUIRED) - set(headers))
        if missing:
            raise ValueError(f"missing required columns: {missing}")
        rows = [row for row in reader if any((v or "").strip() for v in row.values())]

    if not rows:
        report = {
            "schema": "tr24x5_raw_data_quality_report_v1",
            "status": "EMPTY_NO_MEASUREMENTS",
            "quality_gate_pass": False,
            "source": str(path),
            "sample_rows": 0,
            "checks": {"schema_valid": True, "data_present": False},
            "limitations": ["Empty templates are not measurements.", "No test, calibration, safety, or engineering release is implied."],
        }
    else:
        counters: list[int] = []
        times: list[float] = []
        clocks: set[str] = set()
        tests: set[str] = set()
        invalid_flags: list[dict[str, Any]] = []
        parsed_timestamps = 0
        missing_calibration_rows = 0
        calibration_fields = (
            "motor_calibration_id", "torque_calibration_id", "speed_calibration_id",
            "voltage_current_calibration_id", "temperature_calibration_id",
        )
        for line, row in enumerate(rows, start=2):
            for field in ("sample_counter", "time_monotonic_s", "daq_clock_id", "test_id", "timestamp_iso", "cycle_id", "configuration_id"):
                if not (row.get(field) or "").strip():
                    raise ValueError(f"line {line}: required value missing in {field}")
            try:
                counter = int(row["sample_counter"])
            except ValueError as exc:
                raise ValueError(f"line {line}: sample_counter must be an integer") from exc
            if counter < 0:
                raise ValueError(f"line {line}: sample_counter must be non-negative")
            t = _float(row["time_monotonic_s"], line, "time_monotonic_s")
            if t is None or t < 0:
                raise ValueError(f"line {line}: time_monotonic_s must be non-negative")
            counters.append(counter)
            times.append(t)
            clocks.add(row["daq_clock_id"].strip())
            tests.add(row["test_id"].strip())
            try:
                stamp = datetime.fromisoformat(row["timestamp_iso"].replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValueError(f"line {line}: timestamp_iso is not ISO-8601") from exc
            if stamp.tzinfo is None or stamp.utcoffset().total_seconds() != 0:
                raise ValueError(f"line {line}: timestamp_iso must be UTC (Z or +00:00)")
            parsed_timestamps += 1
            for field in NUMERIC:
                if field in headers:
                    _float(row.get(field, ""), line, field)
            missing_calibration = [field for field in calibration_fields if field in headers and not (row.get(field) or "").strip()]
            if missing_calibration:
                missing_calibration_rows += 1
            flags = {item.strip().upper() for item in (row.get("quality_flag") or "").replace("|", ";").split(";") if item.strip()}
            if flags & BAD_FLAGS:
                invalid_flags.append({"line": line, "flags": sorted(flags & BAD_FLAGS)})

        if len(clocks) != 1:
            raise ValueError(f"DAQ clock ID changes within file: {sorted(clocks)}")
        if len(tests) != 1:
            raise ValueError(f"test_id changes within file: {sorted(tests)}")
        if any(b <= a for a, b in zip(counters, counters[1:])):
            raise ValueError("sample_counter must be strictly increasing; duplicate or reordered samples found")
        if any(b <= a for a, b in zip(times, times[1:])):
            raise ValueError("time_monotonic_s must be strictly increasing")
        gaps = sum(max(0, b - a - 1) for a, b in zip(counters, counters[1:]))
        intervals = [b - a for a, b in zip(times, times[1:])]
        median_dt = sorted(intervals)[len(intervals) // 2] if intervals else None
        irregular = 0
        if median_dt and median_dt > 0:
            irregular = sum(abs(dt - median_dt) > max(0.00005, median_dt * 0.05) for dt in intervals)
        checks = {
            "schema_valid": True,
            "single_test_and_clock": True,
            "sample_counter_monotonic": True,
            "monotonic_time": True,
            "timezone_aware_utc_timestamps": parsed_timestamps == len(rows),
            "numeric_fields_finite": True,
            "no_flagged_invalid_samples": not invalid_flags,
            "no_sample_counter_gaps": gaps == 0,
            "regular_sample_interval": irregular == 0,
            "calibration_metadata_complete": missing_calibration_rows == 0,
        }
        report = {
            "schema": "tr24x5_raw_data_quality_report_v1",
            "status": "RAW_DATA_INTEGRITY_PASS" if all(checks.values()) else "RAW_DATA_REVIEW_REQUIRED",
            "quality_gate_pass": all(checks.values()),
            "source": str(path),
            "sample_rows": len(rows),
            "daq_clock_ids": sorted(clocks),
            "test_ids": sorted(tests),
            "sample_counter_start": counters[0],
            "sample_counter_end": counters[-1],
            "sample_counter_gaps": gaps,
            "median_sample_interval_s": median_dt,
            "irregular_intervals": irregular,
            "invalid_quality_flags": invalid_flags,
            "rows_missing_calibration_metadata": missing_calibration_rows,
            "checks": checks,
            "limitations": [
                "A data-integrity pass does not establish sensor calibration validity, measurement uncertainty, mechanical safety, or engineering acceptance.",
                "Saturation and dropped-sample detection depends on DAQ quality flags; channel-specific electrical full-scale limits must be supplied by the selected hardware configuration.",
                "No physical measurement is generated by this validator.",
            ],
        }
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    report = validate(args.input, args.output)
    print(f"{report['status']}: rows={report['sample_rows']} quality_gate_pass={report['quality_gate_pass']}")


if __name__ == "__main__":
    main()

# SPDX-License-Identifier: Apache-2.0
"""Tests for raw synchronized acquisition data integrity validation."""
from __future__ import annotations

import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/validate_tr24x5_raw_acquisition_data_v1.py"
TEMPLATE = ROOT / "simulation/inputs/mechanical-design/tr24x5_drive_cycle_measurements_template_v2.csv"


def module():
    spec = importlib.util.spec_from_file_location("tr24x5_raw_data_validator", SCRIPT)
    result = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(result)
    return result


def write_csv(path: Path, rows):
    with TEMPLATE.open(encoding="utf-8", newline="") as stream:
        fields = next(csv.reader(stream))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return fields


def sample(counter=0, t=0.0, **changes):
    row = {
        "sample_counter": str(counter), "time_monotonic_s": str(t),
        "daq_clock_id": "DAQ-A", "test_id": "TEST-001",
        "timestamp_iso": f"2026-12-23T05:00:{counter:02d}.000Z",
        "cycle_id": "CYCLE-01", "segment_id": "RAISE",
        "configuration_id": "RIG-REV-A", "quality_flag": "OK",
        "motor_calibration_id": "CAL-M", "torque_calibration_id": "CAL-T",
        "speed_calibration_id": "CAL-S", "voltage_current_calibration_id": "CAL-E",
        "temperature_calibration_id": "CAL-TEMP",
        "motor_speed_rpm": "1200.0", "left_screw_torque_Nm": "1.2",
    }
    row.update(changes)
    return row


def test_empty_template_is_not_misreported_as_valid_measurement(tmp_path):
    path = tmp_path / "empty.csv"
    write_csv(path, [])
    report = module().validate(path, None)
    assert report["status"] == "EMPTY_NO_MEASUREMENTS"
    assert report["quality_gate_pass"] is False


def test_valid_synthetic_fixture_passes_integrity_only(tmp_path):
    path = tmp_path / "valid.csv"
    write_csv(path, [sample(0, 0.0), sample(1, 0.001), sample(2, 0.002)])
    report = module().validate(path, None)
    assert report["status"] == "RAW_DATA_INTEGRITY_PASS"
    assert report["quality_gate_pass"] is True
    assert report["sample_rows"] == 3


def test_counter_gap_is_reported_and_fails_gate(tmp_path):
    path = tmp_path / "gap.csv"
    write_csv(path, [sample(0, 0.0), sample(2, 0.001)])
    report = module().validate(path, None)
    assert report["sample_counter_gaps"] == 1
    assert report["checks"]["no_sample_counter_gaps"] is False


def test_bad_quality_flags_fail_gate(tmp_path):
    path = tmp_path / "flagged.csv"
    write_csv(path, [sample(0, 0.0, quality_flag="OK;SATURATED")])
    report = module().validate(path, None)
    assert report["checks"]["no_flagged_invalid_samples"] is False
    assert report["invalid_quality_flags"][0]["flags"] == ["SATURATED"]


def test_duplicate_or_reordered_counter_is_rejected(tmp_path):
    path = tmp_path / "duplicate.csv"
    write_csv(path, [sample(1, 0.0), sample(1, 0.001)])
    try:
        module().validate(path, None)
    except ValueError as exc:
        assert "strictly increasing" in str(exc)
    else:
        raise AssertionError("duplicate sample counter was accepted")


def test_mixed_hardware_clocks_are_rejected(tmp_path):
    path = tmp_path / "clocks.csv"
    write_csv(path, [sample(0, 0.0), sample(1, 0.001, daq_clock_id="DAQ-B")])
    try:
        module().validate(path, None)
    except ValueError as exc:
        assert "clock ID changes" in str(exc)
    else:
        raise AssertionError("mixed DAQ clocks were accepted")


def test_nonfinite_measurement_is_rejected(tmp_path):
    path = tmp_path / "nan.csv"
    write_csv(path, [sample(0, 0.0, motor_speed_rpm="nan")])
    try:
        module().validate(path, None)
    except ValueError as exc:
        assert "not finite" in str(exc)
    else:
        raise AssertionError("non-finite value was accepted")


def test_timezone_naive_timestamp_is_rejected(tmp_path):
    path = tmp_path / "naive.csv"
    write_csv(path, [sample(0, 0.0, timestamp_iso="2026-12-23T05:00:00")])
    try:
        module().validate(path, None)
    except ValueError as exc:
        assert "UTC" in str(exc)
    else:
        raise AssertionError("timezone-naive timestamp was accepted")


def test_missing_calibration_metadata_fails_gate_without_fabricating_it(tmp_path):
    path = tmp_path / "uncalibrated.csv"
    write_csv(path, [sample(0, 0.0, torque_calibration_id="")])
    report = module().validate(path, None)
    assert report["checks"]["calibration_metadata_complete"] is False
    assert report["rows_missing_calibration_metadata"] == 1


def test_output_report_is_written_to_requested_path(tmp_path):
    path = tmp_path / "valid.csv"
    write_csv(path, [sample(0, 0.0)])
    output = tmp_path / "report.json"
    module().validate(path, output)
    assert output.exists()
    assert '"schema": "tr24x5_raw_data_quality_report_v1"' in output.read_text()


def test_non_utc_offset_timestamp_is_rejected(tmp_path):
    path = tmp_path / "offset.csv"
    write_csv(path, [sample(0, 0.0, timestamp_iso="2026-12-23T07:00:00+02:00")])
    try:
        module().validate(path, None)
    except ValueError as exc:
        assert "must be UTC" in str(exc)
    else:
        raise AssertionError("non-UTC timestamp was accepted")

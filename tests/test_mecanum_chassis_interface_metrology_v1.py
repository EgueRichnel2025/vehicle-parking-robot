"""Tests for the empty Mecanum chassis metrology capture contract."""
from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "simulation/experiments/mechanical-design/validate_compact_v2_mecanum_chassis_interface_metrology_v1.py"
SPEC = importlib.util.spec_from_file_location("mecanum_chassis_metrology", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def _valid_measurement(unit: str, base: float) -> dict:
    return {
        "status": "measured",
        "unit": unit,
        "readings": [base, base + 0.001, base - 0.001],
        "method": "test fixture only",
        "instrument_id": "TEST-INSTRUMENT",
        "instrument_resolution": 0.001,
        "expanded_uncertainty": 0.01,
        "calibration_certificate_ref": "TEST-CALIBRATION-ONLY",
        "datum_ref": "TEST-DATUM",
        "photo_refs": ["TEST-PHOTO-ONLY"],
        "not_applicable_reason": None,
        "not_applicable_reviewed_by": None,
        "not_applicable_reviewed_on": None,
    }


def _complete_test_fixture() -> dict:
    record = MODULE.build_template()
    record["record_status"] = "TEST_FIXTURE_NOT_PHYSICAL_EVIDENCE"
    record["survey_context"] = {
        "vehicle_build_id": "TEST-ONLY",
        "robot_assembly_id": "TEST-ONLY",
        "robot_revision": "TEST-ONLY",
        "configuration_revision": "TEST-ONLY",
        "survey_date": "2026-12-31",
        "operator_id": "TEST-ONLY",
        "measurement_condition": "synthetic unit-test fixture, not field data",
    }
    for index, station in enumerate(record["stations"]):
        station["host_member_id"] = "TEST-ONLY"
        station["host_member_revision"] = "TEST-ONLY"
        station["datum_scheme"] = {
            "A": "TEST ONLY", "B": "TEST ONLY", "C": "TEST ONLY",
            "photo_refs": ["TEST-PHOTO-ONLY"],
        }
        station["obstruction_map"] = {
            "description": "synthetic test fixture only",
            "observed_features": [],
            "photo_refs": ["TEST-PHOTO-ONLY"],
        }
        counter = 1.0 + index
        for field, unit in MODULE.MEASUREMENT_FIELDS.items():
            station[field] = _valid_measurement(unit, counter)
            counter += 1
        for direction in MODULE.CLEARANCE_DIRECTIONS:
            station["clearance_envelope"][direction] = _valid_measurement("mm", counter)
            counter += 1
    return record


def test_template_has_eight_stations_and_seventeen_fields_each():
    template = MODULE.build_template()
    assert len(template["stations"]) == 8
    assert all(set(station) == MODULE.REQUIRED_STATION_FIELDS for station in template["stations"])


def test_empty_template_is_reported_as_template_empty():
    report = MODULE.validate_record(MODULE.build_template())
    assert report["status"] == "TEMPLATE_EMPTY"
    assert report["numeric_characteristics_expected"] == 120
    assert report["numeric_characteristics_complete"] == 0
    assert report["independent_readings_expected_if_all_measured"] == 360
    assert report["physical_acceptance"] is False


def test_complete_synthetic_fixture_remains_pending_engineering_review():
    report = MODULE.validate_record(_complete_test_fixture())
    assert report["status"] == "MEASUREMENTS_COMPLETE_PENDING_REVIEW"
    assert report["numeric_characteristics_complete"] == 120
    assert report["numeric_characteristics_measured"] == 120
    assert report["physical_acceptance"] is False
    assert report["engineering_review_required"] is True


def test_missing_repeat_reading_keeps_record_incomplete():
    record = _complete_test_fixture()
    record["stations"][0]["interface_origin_x_mm"]["readings"][2] = None
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert any("exactly three finite numeric readings" in issue for issue in report["issues"])


def test_not_applicable_requires_reason_reviewer_and_date():
    record = MODULE.build_template()
    record["stations"][0]["interface_origin_x_mm"].update({
        "status": "not_applicable",
        "not_applicable_reason": "not applicable in a synthetic test",
    })
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert any("N/A requires a rationale, reviewer and review date" in issue for issue in report["issues"])


def test_duplicate_or_missing_station_is_rejected():
    record = MODULE.build_template()
    record["stations"].pop()
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert any("exactly the eight named candidate capture stations" in issue for issue in report["issues"])


def test_reviewed_not_applicable_field_can_complete_capture_but_not_accept_design():
    record = _complete_test_fixture()
    record["stations"][0]["interface_origin_x_mm"].update({
        "status": "not_applicable",
        "readings": [None, None, None],
        "not_applicable_reason": "No separate interface origin exists in this test-only fixture.",
        "not_applicable_reviewed_by": "TEST-REVIEWER",
        "not_applicable_reviewed_on": "2026-12-31",
    })
    report = MODULE.validate_record(record)
    assert report["status"] == "MEASUREMENTS_COMPLETE_PENDING_REVIEW"
    assert report["numeric_characteristics_complete"] == 120
    assert report["numeric_characteristics_measured"] == 119
    assert report["physical_acceptance"] is False

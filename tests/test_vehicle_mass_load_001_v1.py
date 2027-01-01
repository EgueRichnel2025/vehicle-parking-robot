import importlib.util
from copy import deepcopy
from pathlib import Path

MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "simulation/experiments/mechanical-design/validate_vehicle_mass_load_001_v1.py"
)
SPEC = importlib.util.spec_from_file_location("load001_mass", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def empty_record():
    path = (
        Path(__file__).resolve().parents[1]
        / "cad/reports/robot/vehicle_mass_load_001_capture_template_v1.json"
    )
    import json

    return json.loads(path.read_text(encoding="utf-8"))


def completed_mass_record(record_id, state, mass_kg):
    record = {
        "record_id": record_id,
        "mass_state": state,
        "state_definition": "Controlled state definition",
        "payload_state_ref": f"payload/{record_id}.json",
        "status": "captured",
        "reported_mass_kg": mass_kg,
        "source": {
            "method": "oem_build_record",
            "evidence_ref": f"oem/{record_id}.pdf",
            "issuer": "Vehicle manufacturer",
            "document_date": "2026-12-01",
            "mass_definition_as_published_or_measured": "OEM stated curb/operating mass definition",
            "build_match_rationale": (
                "Build and installed options matched to the controlled source."
            ),
            "uncertainty_or_tolerance_basis": "OEM source uncertainty statement retained.",
        },
        "weighbridge": {
            "instrument_id": None,
            "calibration_certificate_ref": None,
            "calibration_valid_on_measurement_date": None,
            "capacity_kg": None,
            "resolution_kg": None,
            "zero_check_evidence_ref": None,
            "measurement_date": None,
            "location_ref": None,
            "platform_setup_method": None,
            "entire_vehicle_supported_by_platform": None,
            "readings_kg": [None, None, None],
            "expanded_uncertainty_kg": None,
            "measurement_evidence_refs": [],
        },
        "vehicle_state": {
            "fuel_or_battery_state": "Documented fuel/battery state",
            "fluid_state_and_definition": "Documented fluid state",
            "occupant_count": 0,
            "cargo_and_payload_description": "Documented cargo/payload state",
            "installed_accessories_and_options": "Documented installed options",
            "robot_attachment_state": "No robot attachment; documented state",
            "tire_configuration_and_pressure_ref": "Documented tire configuration evidence",
            "other_mass_affecting_conditions": "No other unrecorded condition",
        },
    }
    return record


def complete_record():
    data = empty_record()
    data["vehicle_context"] = {
        "vehicle_build_id": "BUILD-REF-001",
        "configuration_revision": "REV-A",
        "vehicle_identity_evidence_ref": "identity/build-record.pdf",
        "installed_options_configuration_ref": "identity/options-record.pdf",
    }
    data["mass_records"] = [
        completed_mass_record("CURB-001", "curb_mass", 1250.0),
        completed_mass_record("OPERATING-001", "operating_payload_mass", 1410.0),
    ]
    return data


def test_blank_template_is_not_measured_or_accepted():
    result = MODULE.validate(empty_record())
    assert result["status"] == "TEMPLATE_EMPTY"
    assert not result["load_001_evidence_accepted"]
    assert not result["wheel_sizing_authorized"] and not result["design_authorized"]


def test_both_curb_and_operating_mass_states_are_required():
    data = complete_record()
    data["mass_records"] = data["mass_records"][:1]
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("operating_payload_mass record required" in issue for issue in result["issues"])


def test_oem_mass_requires_build_match_and_source_definition():
    data = complete_record()
    data["mass_records"][0]["source"]["build_match_rationale"] = None
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("build_match_rationale" in issue for issue in result["issues"])


def test_weighbridge_uses_mean_of_three_readings_and_not_manual_mass():
    data = complete_record()
    record = data["mass_records"][0]
    record["reported_mass_kg"] = None
    record["source"]["method"] = "calibrated_weighbridge"
    record["source"]["document_date"] = None
    record["weighbridge"] = {
        "instrument_id": "WB-01",
        "calibration_certificate_ref": "calibration/WB-01.pdf",
        "calibration_valid_on_measurement_date": True,
        "capacity_kg": 3000,
        "resolution_kg": 1,
        "zero_check_evidence_ref": "weighing/zero-check.pdf",
        "measurement_date": "2027-01-01",
        "location_ref": "site/weighbridge-location.pdf",
        "platform_setup_method": "Whole vehicle positioned fully on the weighbridge",
        "entire_vehicle_supported_by_platform": True,
        "readings_kg": [1248, 1250, 1252],
        "expanded_uncertainty_kg": 3.0,
        "measurement_evidence_refs": ["weighing/photos.pdf"],
    }
    result = MODULE.validate(data)
    assert result["status"] == "COMPLETE_PENDING_INDEPENDENT_REVIEW"
    assert result["derived_mass_records"][0]["mass_kg"] == 1250
    assert result["derived_mass_records"][0]["reading_count"] == 3


def test_weighbridge_rejects_invalid_calibration_and_insufficient_readings():
    data = complete_record()
    record = data["mass_records"][0]
    record["reported_mass_kg"] = None
    record["source"]["method"] = "calibrated_weighbridge"
    record["source"]["document_date"] = None
    record["weighbridge"].update({
        "instrument_id": "WB-01",
        "calibration_certificate_ref": "calibration/WB-01.pdf",
        "calibration_valid_on_measurement_date": False,
        "capacity_kg": 3000,
        "resolution_kg": 1,
        "zero_check_evidence_ref": "weighing/zero.pdf",
        "measurement_date": "2027-01-01",
        "location_ref": "site/location.pdf",
        "platform_setup_method": "Whole vehicle on platform",
        "entire_vehicle_supported_by_platform": True,
        "readings_kg": [1249, 1251],
        "expanded_uncertainty_kg": 2,
        "measurement_evidence_refs": ["weighing/photos.pdf"],
    })
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("calibration_valid_on_measurement_date" in issue for issue in result["issues"])
    assert any("three positive independent readings" in issue for issue in result["issues"])


def test_complete_mass_capture_never_derives_corner_reactions_or_design_authority():
    result = MODULE.validate(complete_record())
    assert result["status"] == "COMPLETE_PENDING_INDEPENDENT_REVIEW"
    assert result["captured_record_count"] == 2
    assert not result["load_001_evidence_accepted"]
    assert result["load_002_four_corner_reactions_accepted"] is False
    assert result["load_003_centre_of_gravity_accepted"] is False
    assert result["load_004_load_cases_approved"] is False
    assert not result["wheel_sizing_authorized"]
    assert not result["component_sizing_authorized"]
    assert not result["structural_fea_authorized"]
    assert not result["fabrication_authorized"]
    assert not result["physical_operation_authorized"]
    assert not result["design_authorized"]


def test_independent_evidence_acceptance_still_does_not_authorize_design():
    data = complete_record()
    data["review"] = {
        "state": "accepted",
        "reviewer_name": "Qualified reviewer",
        "reviewer_qualification": "Mechanical engineering qualification",
        "organization": "Review organization",
        "review_date": "2027-01-01",
        "review_record_ref": "reviews/load-001-review.pdf",
        "discrepancy_resolution_notes": "Source/build match verified.",
    }
    result = MODULE.validate(data)
    assert result["status"] == "EVIDENCE_REVIEWED_NOT_DESIGN_APPROVED"
    assert result["load_001_evidence_accepted"]
    assert not result["wheel_sizing_authorized"] and not result["design_authorized"]


def test_duplicate_mass_record_ids_are_rejected():
    data = complete_record()
    data["mass_records"][1]["record_id"] = data["mass_records"][0]["record_id"]
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("record_id: duplicate" in issue for issue in result["issues"])


def test_overloaded_weighbridge_capacity_is_rejected():
    data = complete_record()
    record = data["mass_records"][0]
    record["reported_mass_kg"] = None
    record["source"]["method"] = "calibrated_weighbridge"
    record["source"]["document_date"] = None
    record["weighbridge"].update({
        "instrument_id": "WB-01",
        "calibration_certificate_ref": "calibration/WB-01.pdf",
        "calibration_valid_on_measurement_date": True,
        "capacity_kg": 1200,
        "resolution_kg": 1,
        "zero_check_evidence_ref": "weighing/zero.pdf",
        "measurement_date": "2027-01-01",
        "location_ref": "site/location.pdf",
        "platform_setup_method": "Whole vehicle on platform",
        "entire_vehicle_supported_by_platform": True,
        "readings_kg": [1249, 1251, 1250],
        "expanded_uncertainty_kg": 2,
        "measurement_evidence_refs": ["weighing/photos.pdf"],
    })
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("scale capacity exceeded" in issue for issue in result["issues"])


def test_missing_vehicle_build_context_prevents_complete_pending_status():
    data = complete_record()
    data["vehicle_context"]["vehicle_identity_evidence_ref"] = None
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("vehicle_identity_evidence_ref" in issue for issue in result["issues"])


def test_template_with_changed_placeholder_identity_is_not_silently_empty():
    data = empty_record()
    data["mass_records"][0]["record_id"] = "UNKNOWN-RECORD"
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"


def test_malformed_weighbridge_section_is_rejected_cleanly():
    data = complete_record()
    data["mass_records"][0]["weighbridge"] = None
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("weighbridge: object required" in issue for issue in result["issues"])

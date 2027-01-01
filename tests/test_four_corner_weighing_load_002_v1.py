import importlib.util
from pathlib import Path

MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "simulation/experiments/mechanical-design/validate_four_corner_weighing_load_002_v1.py"
)
SPEC = importlib.util.spec_from_file_location("load002", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def complete():
    data = MODULE.build_template()
    data["record_status"] = "MEASURED"
    data["context"] = {key: "TEST" for key in MODULE.CONTEXT}
    data["context"]["weighing_date"] = "2027-01-01"
    setup = data["scale_setup"]
    setup["leveling_method"] = "Recorded leveling procedure"
    setup["simultaneous_setup_evidence_ref"] = "evidence/setup-photo.pdf"
    for corner in MODULE.CORNERS:
        setup["scale_ids"][corner] = f"SCALE-{corner}"
        setup["calibration_certificate_refs"][corner] = f"CAL-{corner}.pdf"
        setup["calibration_valid_on_weighing_date"][corner] = True
        setup["capacity_per_scale_kg"][corner] = 1000.0
        setup["resolution_kg"][corner] = 0.1
        setup["zero_check_evidence_refs"][corner] = f"ZERO-{corner}.pdf"
        data["corner_reactions"][corner] = {
            "status": "measured",
            "unit": "kg",
            "readings": [100.0, 100.1, 99.9],
            "instrument_id": f"SCALE-{corner}",
            "calibration_certificate_ref": f"CAL-{corner}.pdf",
            "expanded_uncertainty_kg": 0.2,
            "position_evidence_ref": f"POSITION-{corner}.pdf",
            "readings_evidence_ref": f"READINGS-{corner}.pdf",
            "reading_round_ids": ["ROUND-001", "ROUND-002", "ROUND-003"],
        }
    return data


def test_empty_template_is_not_accepted_and_has_no_false_errors():
    result = MODULE.validate(MODULE.build_template())
    assert result["status"] == "TEMPLATE_EMPTY"
    assert result["issues"] == []
    assert not result["physical_acceptance"]
    assert result["total_measured_mass_kg"] is None


def test_complete_record_reports_only_measured_means():
    result = MODULE.validate(complete())
    assert result["status"] == "COMPLETE_PENDING_ENGINEERING_REVIEW"
    assert result["mean_corner_reactions_kg"]["front_left"] == 100.0
    assert result["total_measured_mass_kg"] == 400.0
    assert result["front_share_fraction"] == 0.5
    assert result["synchronized_reading_round_ids"] == [
        "ROUND-001", "ROUND-002", "ROUND-003"
    ]
    assert not result["wheel_sizing_authorized"]


def test_missing_corner_reading_blocks_completion():
    data = complete()
    data["corner_reactions"]["rear_right"]["readings"][2] = None
    assert MODULE.validate(data)["status"] == "INCOMPLETE"


def test_calibration_certificate_must_match_assigned_scale():
    data = complete()
    data["corner_reactions"]["front_left"]["calibration_certificate_ref"] = "OTHER.pdf"
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("calibration reference must match" in issue for issue in result["issues"])


def test_scale_overload_is_rejected():
    data = complete()
    data["corner_reactions"]["front_left"]["readings"] = [1001.0, 100.0, 99.0]
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("reading exceeds scale capacity" in issue for issue in result["issues"])


def test_four_distinct_scale_ids_are_required():
    data = complete()
    data["scale_setup"]["scale_ids"]["rear_right"] = data["scale_setup"]["scale_ids"]["front_left"]
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("four distinct scale IDs" in issue for issue in result["issues"])


def test_calibration_must_be_valid_on_weighing_date():
    data = complete()
    data["scale_setup"]["calibration_valid_on_weighing_date"]["rear_left"] = False
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any(
        "calibration_valid_on_weighing_date.rear_left" in issue
        for issue in result["issues"]
    )


def test_zero_check_and_simultaneous_setup_evidence_are_required():
    data = complete()
    data["scale_setup"]["zero_check_evidence_refs"]["front_right"] = None
    data["scale_setup"]["simultaneous_setup_evidence_ref"] = None
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("zero_check_evidence_refs.front_right" in issue for issue in result["issues"])
    assert any("simultaneous_setup_evidence_ref" in issue for issue in result["issues"])


def test_weighing_date_must_be_iso_date():
    data = complete()
    data["context"]["weighing_date"] = "01/01/2027"
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("valid ISO date" in issue for issue in result["issues"])


def test_unit_must_be_kg_and_readings_evidence_is_required():
    data = complete()
    data["corner_reactions"]["front_left"]["unit"] = "lb"
    data["corner_reactions"]["front_left"]["readings_evidence_ref"] = None
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("unit must be kg" in issue for issue in result["issues"])
    assert any("readings evidence required" in issue for issue in result["issues"])


def test_optional_mass_comparison_reports_delta_without_acceptance_threshold():
    data = complete()
    data["mass_reference_comparison"] = {
        "reference_record_ref": "LOAD-001/accepted-mass-record.json",
        "reference_mass_kg": 398.0,
        "configuration_and_payload_match_evidence_ref": "evidence/state-match.pdf",
        "comparison_note": "Exact vehicle and payload state correspondence documented.",
    }
    result = MODULE.validate(data)
    comparison = result["independent_mass_reference_comparison"]
    assert result["status"] == "COMPLETE_PENDING_ENGINEERING_REVIEW"
    assert comparison["status"] == "REVIEW_REQUIRED"
    assert comparison["measured_minus_reference_kg"] == 2.0
    assert comparison["absolute_difference_kg"] == 2.0
    assert comparison["disposition"] == "NO_TOLERANCE_OR_ACCEPTANCE_CRITERION_APPLIED"


def test_partial_mass_comparison_reference_is_rejected():
    data = complete()
    data["mass_reference_comparison"]["reference_mass_kg"] = 398.0
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("reference_record_ref" in issue for issue in result["issues"])
    assert any(
        "configuration_and_payload_match_evidence_ref" in issue
        for issue in result["issues"]
    )


def test_malformed_nested_records_return_incomplete_not_exception():
    data = complete()
    data["corner_reactions"]["front_left"] = None
    data["scale_setup"]["scale_ids"] = None
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("front_left: object required" in issue for issue in result["issues"])
    assert any("scale_ids: corner mapping required" in issue for issue in result["issues"])


def test_complete_capture_never_authorizes_physical_acceptance_or_design():
    result = MODULE.validate(complete())
    assert result["status"] == "COMPLETE_PENDING_ENGINEERING_REVIEW"
    assert not result["physical_acceptance"]
    assert not result["load_case_approval"]
    assert not result["wheel_sizing_authorized"]
    assert not result["design_authorized"]


def test_unexpected_corner_key_is_rejected():
    data = complete()
    data["corner_reactions"]["spare"] = data["corner_reactions"]["rear_right"]
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("exactly four expected corner keys" in issue for issue in result["issues"])


def test_template_factory_matches_checked_in_capture_template():
    import json

    template_path = (
        Path(__file__).resolve().parents[1]
        / "cad/reports/robot/four_corner_weighing_load_002_template_v1.json"
    )
    stored = json.loads(template_path.read_text(encoding="utf-8"))
    assert stored == MODULE.build_template()


def test_measured_data_requires_measured_record_status():
    data = complete()
    data["record_status"] = "NOT_MEASURED"
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("set to MEASURED" in issue for issue in result["issues"])


def test_empty_record_with_unexpected_scale_mapping_key_is_not_empty_template():
    data = MODULE.build_template()
    data["scale_setup"]["scale_ids"]["spare"] = None
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("exactly four expected corner keys" in issue for issue in result["issues"])


def test_reading_round_ids_must_match_across_all_four_corners():
    data = complete()
    data["corner_reactions"]["rear_left"]["reading_round_ids"] = [
        "ROUND-001", "ROUND-ALT", "ROUND-003"
    ]
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("reading round IDs must match" in issue for issue in result["issues"])


def test_each_reading_requires_a_round_id():
    data = complete()
    data["corner_reactions"]["front_right"]["reading_round_ids"] = [
        "ROUND-001", None, "ROUND-003"
    ]
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("one nonempty reading round ID" in issue for issue in result["issues"])


def test_compact_date_not_accepted_when_extended_iso_is_required():
    data = complete()
    data["context"]["weighing_date"] = "20270101"
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("valid ISO date" in issue for issue in result["issues"])

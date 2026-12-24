import copy
import importlib.util
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_v3_geometric_measurement_quality_v1.py"
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_geometric_measurement_quality_input_template_v1.json"


def module():
    spec = importlib.util.spec_from_file_location("tr24x5_v3_measurement_quality", SCRIPT)
    result = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(result)
    return result


def valid_batch():
    return {
        "schema": "tr24x5_v3_geometric_measurement_batch_v1",
        "measurement_batch_id": "SURVEY-001",
        "unit": "mm",
        "survey_metadata": {
            "survey_date": "2026-12-24",
            "surveyed_by": "Metrology team",
            "site_name": "Test facility",
            "coordinate_frame": "V3_PORTAL_GLOBAL",
            "survey_method": "Portable coordinate measurement",
            "general_evidence_reference": "survey/report-001",
        },
        "instruments": [{
            "instrument_id": "INSTR-001",
            "instrument_type": "Laser tracker",
            "manufacturer": "Example manufacturer",
            "model": "LT-Model",
            "serial_number": "LT-0001",
            "calibration_date": "2026-12-01",
            "calibration_valid_until": "2027-12-01",
            "calibration_certificate_reference": "calibration/certificate-001",
            "resolution_mm": 0.001,
            "resolution_source_reference": "instrument/manual/page-12",
        }],
        "acceptance_criteria": {
            "minimum_repetitions_per_point": 2,
            "maximum_estimated_uncertainty_mm": 0.2,
            "maximum_estimated_uncertainty_type": "STANDARD_UNCERTAINTY",
            "uncertainty_limit_source_reference": "procedure/uncertainty-limit",
            "maximum_repeatability_range_mm": 0.5,
            "repeatability_limit_source_reference": "procedure/repeatability-limit",
        },
        "measurements": [
            {
                "measurement_id": "M-001", "point_id": "DATUM-A", "feature_id": "LEFT-FOOT-DATUM",
                "measured_at": "2026-12-24", "measured_by": "Operator A", "instrument_id": "INSTR-001",
                "measurement_method": "Target-centre observation", "xyz_mm": [100.0, 200.0, 300.0],
                "estimated_uncertainty_mm": 0.1, "uncertainty_basis": "CALIBRATION_CERTIFICATE",
                "uncertainty_type": "STANDARD_UNCERTAINTY", "uncertainty_coverage_factor": None,
                "uncertainty_evidence_reference": "calibration/certificate-001/page-2",
                "evidence_reference": "survey/photo-001",
            },
            {
                "measurement_id": "M-002", "point_id": "DATUM-A", "feature_id": "LEFT-FOOT-DATUM",
                "measured_at": "2026-12-24", "measured_by": "Operator A", "instrument_id": "INSTR-001",
                "measurement_method": "Target-centre observation", "xyz_mm": [100.1, 200.0, 300.0],
                "estimated_uncertainty_mm": 0.1, "uncertainty_basis": "CALIBRATION_CERTIFICATE",
                "uncertainty_type": "STANDARD_UNCERTAINTY", "uncertainty_coverage_factor": None,
                "uncertainty_evidence_reference": "calibration/certificate-001/page-2",
                "evidence_reference": "survey/photo-002",
            },
        ],
    }


def test_blank_template_is_blocked_without_inventing_measurements():
    result = module().audit(json.loads(SOURCE.read_text(encoding="utf-8")))
    assert result["batch_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"
    assert result["measurement_count"] == 0
    assert result["metrology_certification"] is False
    assert result["engineering_release_authorized"] is False


def test_complete_measurements_meeting_declared_limits_remain_review_required():
    result = module().audit(valid_batch())
    assert result["batch_status"] == "MEETS_DECLARED_QUALITY_LIMITS_REVIEW_REQUIRED"
    assert result["complete_measurement_count"] == 2
    assert result["point_count"] == 1
    assert math.isclose(result["point_results"][0]["repeatability_range_mm"], 0.1)
    assert result["point_results"][0]["pairwise_comparison_count"] == 1
    assert result["metrology_certification"] is False


def test_unit_must_be_explicitly_millimetres():
    data = valid_batch()
    data["unit"] = "m"
    result = module().audit(data)
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"
    assert "UNSUPPORTED_OR_UNDECLARED_COORDINATE_UNIT" in result["batch_issues"]


def test_coordinate_frame_is_required_for_batch():
    data = valid_batch()
    data["survey_metadata"]["coordinate_frame"] = None
    result = module().audit(data)
    assert "survey_metadata.coordinate_frame" in result["batch_missing_fields"]
    assert result["batch_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"


def test_calibration_must_be_valid_on_each_measurement_date():
    data = valid_batch()
    data["instruments"][0]["calibration_valid_until"] = "2026-12-23"
    result = module().audit(data)
    assert result["invalid_measurement_count"] == 2
    assert all(record["calibration_status"] == "CALIBRATION_EXPIRED_ON_MEASUREMENT_DATE" for record in result["measurement_results"])
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_measurement_before_calibration_date_is_rejected():
    data = valid_batch()
    data["measurements"][0]["measured_at"] = "2026-11-30"
    result = module().audit(data)
    assert "MEASUREMENT_PRECEDES_CALIBRATION_DATE" in result["measurement_results"][0]["issues"]


def test_measurement_date_must_be_strict_iso_calendar_date():
    data = valid_batch()
    data["measurements"][0]["measured_at"] = "2026-02-30"
    result = module().audit(data)
    assert "INVALID_MEASUREMENT_DATE" in result["measurement_results"][0]["issues"]


def test_instrument_calibration_interval_must_be_ordered():
    data = valid_batch()
    data["instruments"][0]["calibration_valid_until"] = "2026-11-30"
    result = module().audit(data)
    assert result["invalid_instrument_count"] == 1
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_instrument_resolution_must_be_positive_finite_and_non_boolean():
    for value in (0, -0.1, True, float("inf"), "0.01"):
        data = valid_batch()
        data["instruments"][0]["resolution_mm"] = value
        result = module().audit(data)
        assert result["invalid_instrument_count"] == 1
        assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_unregistered_instrument_blocks_measurement_record():
    data = valid_batch()
    data["measurements"][0]["instrument_id"] = "UNKNOWN"
    result = module().audit(data)
    assert result["measurement_results"][0]["record_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_RECORD"
    assert result["batch_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"


def test_coordinate_values_reject_boolean_nonfinite_and_wrong_shapes():
    for point in ([1, True, 3], [1, float("nan"), 3], [1, float("inf"), 3], [1, 2], "1,2,3"):
        data = valid_batch()
        data["measurements"][0]["xyz_mm"] = point
        result = module().audit(data)
        assert "INVALID_XYZ_MM" in result["measurement_results"][0]["issues"]
        assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_duplicate_measurement_ids_are_rejected():
    data = valid_batch()
    data["measurements"][1]["measurement_id"] = data["measurements"][0]["measurement_id"]
    result = module().audit(data)
    assert "DUPLICATE_MEASUREMENT_ID" in result["measurement_results"][1]["issues"]
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_incomplete_uncertainty_basis_or_evidence_blocks_record():
    data = valid_batch()
    data["measurements"][0]["uncertainty_basis"] = None
    data["measurements"][0]["uncertainty_evidence_reference"] = ""
    result = module().audit(data)
    assert result["measurement_results"][0]["record_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_RECORD"


def test_unknown_uncertainty_basis_is_invalid():
    data = valid_batch()
    data["measurements"][0]["uncertainty_basis"] = "GUESSED"
    result = module().audit(data)
    assert "UNKNOWN_UNCERTAINTY_BASIS" in result["measurement_results"][0]["issues"]
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_uncertainty_must_be_nonnegative_finite_and_non_boolean():
    for value in (-0.01, True, float("inf"), float("nan"), "0.1"):
        data = valid_batch()
        data["measurements"][0]["estimated_uncertainty_mm"] = value
        result = module().audit(data)
        assert "INVALID_ESTIMATED_UNCERTAINTY_MM" in result["measurement_results"][0]["issues"]
        assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_uncertainty_exceeding_declared_limit_fails_batch():
    data = valid_batch()
    data["measurements"][0]["estimated_uncertainty_mm"] = 0.25
    result = module().audit(data)
    assert result["records_exceeding_uncertainty_limit"] == 1
    assert result["batch_status"] == "FAILS_DECLARED_QUALITY_LIMITS"


def test_missing_source_for_declared_uncertainty_limit_blocks_batch():
    data = valid_batch()
    data["acceptance_criteria"]["uncertainty_limit_source_reference"] = None
    result = module().audit(data)
    assert "acceptance_criteria.uncertainty_limit_source_reference" in result["batch_missing_fields"]
    assert result["batch_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"


def test_repeatability_exceeding_declared_limit_fails_batch():
    data = valid_batch()
    data["measurements"][1]["xyz_mm"] = [101.0, 200.0, 300.0]
    result = module().audit(data)
    assert result["points_exceeding_repeatability_limit"] == 1
    assert result["batch_status"] == "FAILS_DECLARED_QUALITY_LIMITS"


def test_repeatability_threshold_requires_at_least_two_repetitions():
    data = valid_batch()
    data["acceptance_criteria"]["minimum_repetitions_per_point"] = 1
    result = module().audit(data)
    assert "REPEATABILITY_LIMIT_REQUIRES_AT_LEAST_TWO_REPETITIONS" in result["batch_issues"]
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_minimum_repetitions_counts_only_complete_records():
    data = valid_batch()
    data["measurements"][1]["evidence_reference"] = None
    result = module().audit(data)
    point = result["point_results"][0]
    assert point["measurement_count"] == 2
    assert point["complete_coordinate_count"] == 1
    assert point["repetition_requirement_met"] is False
    assert result["batch_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"


def test_repeatability_is_not_assessed_without_a_declared_threshold():
    data = valid_batch()
    data["acceptance_criteria"]["maximum_repeatability_range_mm"] = None
    data["acceptance_criteria"]["repeatability_limit_source_reference"] = None
    data["acceptance_criteria"]["minimum_repetitions_per_point"] = 1
    result = module().audit(data)
    assert result["batch_status"] == "MEETS_DECLARED_QUALITY_LIMITS_REVIEW_REQUIRED"
    assert result["point_results"][0]["repeatability_range_mm"] is not None


def test_without_numeric_quality_limits_status_remains_review_required():
    data = valid_batch()
    data["acceptance_criteria"]["maximum_estimated_uncertainty_mm"] = None
    data["acceptance_criteria"]["maximum_estimated_uncertainty_type"] = None
    data["acceptance_criteria"]["uncertainty_limit_source_reference"] = None
    data["acceptance_criteria"]["maximum_repeatability_range_mm"] = None
    data["acceptance_criteria"]["repeatability_limit_source_reference"] = None
    result = module().audit(data)
    assert result["batch_status"] == "COMPLETE_RECORDS_REVIEW_REQUIRED_NO_ACCEPTANCE_LIMITS"


def test_duplicate_instrument_serial_numbers_are_reported():
    data = valid_batch()
    second = copy.deepcopy(data["instruments"][0])
    second["instrument_id"] = "INSTR-002"
    data["instruments"].append(second)
    result = module().audit(data)
    assert result["invalid_instrument_count"] == 1
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_invalid_batch_schema_is_rejected():
    data = valid_batch()
    data["schema"] = "wrong"
    result = module().audit(data)
    assert "UNKNOWN_MEASUREMENT_BATCH_SCHEMA" in result["batch_issues"]
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_audit_acceptance_criteria_rejects_boolean_thresholds():
    data = valid_batch()
    data["acceptance_criteria"]["maximum_repeatability_range_mm"] = True
    result = module().audit(data)
    assert "INVALID_MAXIMUM_REPEATABILITY_RANGE_MM" in result["batch_issues"]


def test_json_export_is_strict_and_csv_has_traceability_columns(tmp_path, monkeypatch):
    audit = module()
    source = tmp_path / "input.json"
    output_json = tmp_path / "audit.json"
    output_csv = tmp_path / "audit.csv"
    source.write_text(json.dumps(valid_batch()), encoding="utf-8")
    monkeypatch.setattr(audit, "SOURCE", source)
    monkeypatch.setattr(audit, "OUT_DIR", tmp_path)
    monkeypatch.setattr(audit, "OUT_JSON", output_json)
    monkeypatch.setattr(audit, "OUT_CSV", output_csv)
    result = audit.build()
    exported = json.loads(output_json.read_text(encoding="utf-8"))
    assert exported["batch_status"] == result["batch_status"]
    header = output_csv.read_text(encoding="utf-8").splitlines()[0]
    assert "calibration_status" in header
    assert "uncertainty_evidence_reference" in header
    assert "uncertainty_type" in header
    assert "uncertainty_coverage_factor" in header
    assert "calibration_certificate_reference" in header
    assert "instrument_resolution_mm" in header
    assert "record_status" in header



def test_instrument_resolution_requires_its_own_source_reference():
    data = valid_batch()
    data["instruments"][0]["resolution_source_reference"] = None
    result = module().audit(data)
    assert result["incomplete_instrument_count"] == 1
    assert result["batch_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"


def test_survey_method_is_required():
    data = valid_batch()
    data["survey_metadata"]["survey_method"] = " "
    result = module().audit(data)
    assert "survey_metadata.survey_method" in result["batch_missing_fields"]
    assert result["batch_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"


def test_calibration_validity_interval_is_rejected_when_start_is_after_end():
    data = valid_batch()
    data["instruments"][0]["calibration_date"] = "2027-01-01"
    data["instruments"][0]["calibration_valid_until"] = "2026-12-31"
    result = module().audit(data)
    assert result["invalid_instrument_count"] == 1
    assert "CALIBRATION_VALIDITY_INTERVAL_INVERTED" in result["instrument_issues"][0]["issues"]
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_repeatability_at_declared_limit_is_inclusive():
    data = valid_batch()
    data["measurements"][1]["xyz_mm"] = [100.5, 200.0, 300.0]
    result = module().audit(data)
    assert result["point_results"][0]["repeatability_range_mm"] == 0.5
    assert result["batch_status"] == "MEETS_DECLARED_QUALITY_LIMITS_REVIEW_REQUIRED"


def test_uncertainty_at_declared_limit_is_inclusive():
    data = valid_batch()
    data["measurements"][0]["estimated_uncertainty_mm"] = 0.2
    result = module().audit(data)
    assert result["records_exceeding_uncertainty_limit"] == 0
    assert result["batch_status"] == "MEETS_DECLARED_QUALITY_LIMITS_REVIEW_REQUIRED"


def test_duplicate_instrument_ids_are_reported():
    data = valid_batch()
    second = copy.deepcopy(data["instruments"][0])
    data["instruments"].append(second)
    result = module().audit(data)
    assert result["invalid_instrument_count"] == 1
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"



def test_coordinates_outside_sourced_bounds_fail_declared_quality_limits():
    data = valid_batch()
    data["coordinate_bounds"] = {
        "bounds_min_xyz_mm": [0, 0, 0],
        "bounds_max_xyz_mm": [500, 500, 500],
        "source_reference": "survey/approved-work-envelope",
    }
    data["measurements"][0]["xyz_mm"] = [501, 200, 300]
    result = module().audit(data)
    assert result["records_outside_declared_coordinate_bounds"] == 1
    assert "COORDINATE_OUTSIDE_DECLARED_BOUNDS" in result["measurement_results"][0]["quality_limit_failures"]
    assert result["batch_status"] == "FAILS_DECLARED_QUALITY_LIMITS"


def test_coordinates_on_declared_bounds_are_inclusive():
    data = valid_batch()
    data["coordinate_bounds"] = {
        "bounds_min_xyz_mm": [100, 200, 300],
        "bounds_max_xyz_mm": [100.1, 200, 300],
        "source_reference": "survey/approved-work-envelope",
    }
    result = module().audit(data)
    assert result["records_outside_declared_coordinate_bounds"] == 0
    assert result["batch_status"] == "MEETS_DECLARED_QUALITY_LIMITS_REVIEW_REQUIRED"


def test_partial_or_unreferenced_coordinate_bounds_block_batch():
    data = valid_batch()
    data["coordinate_bounds"] = {
        "bounds_min_xyz_mm": [0, 0, 0],
        "bounds_max_xyz_mm": None,
        "source_reference": None,
    }
    result = module().audit(data)
    assert result["batch_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"
    assert "coordinate_bounds.bounds_max_xyz_mm" in result["batch_missing_fields"]
    assert "coordinate_bounds.source_reference" in result["batch_missing_fields"]


def test_inverted_coordinate_bounds_are_rejected():
    data = valid_batch()
    data["coordinate_bounds"] = {
        "bounds_min_xyz_mm": [10, 0, 0],
        "bounds_max_xyz_mm": [0, 10, 10],
        "source_reference": "survey/invalid-bounds",
    }
    result = module().audit(data)
    assert "COORDINATE_BOUNDS_MIN_EXCEEDS_MAX" in result["batch_issues"]
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"



def test_invalid_instrument_register_structure_invalidates_batch():
    data = valid_batch()
    data["instruments"] = "not-a-list"
    result = module().audit(data)
    assert result["invalid_instrument_count"] == 1
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_non_object_measurement_record_is_reported_and_exportable(tmp_path, monkeypatch):
    audit = module()
    data = valid_batch()
    data["measurements"] = ["bad-record"]
    source = tmp_path / "input.json"
    output_json = tmp_path / "audit.json"
    output_csv = tmp_path / "audit.csv"
    source.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(audit, "SOURCE", source)
    monkeypatch.setattr(audit, "OUT_DIR", tmp_path)
    monkeypatch.setattr(audit, "OUT_JSON", output_json)
    monkeypatch.setattr(audit, "OUT_CSV", output_csv)
    result = audit.build()
    assert result["invalid_measurement_count"] == 1
    assert "MEASUREMENT_NOT_AN_OBJECT" in result["measurement_results"][0]["issues"]
    assert output_csv.exists()


def test_coordinate_bounds_count_as_declared_quality_gate_without_other_limits():
    data = valid_batch()
    data["acceptance_criteria"]["maximum_estimated_uncertainty_mm"] = None
    data["acceptance_criteria"]["maximum_estimated_uncertainty_type"] = None
    data["acceptance_criteria"]["uncertainty_limit_source_reference"] = None
    data["acceptance_criteria"]["maximum_repeatability_range_mm"] = None
    data["acceptance_criteria"]["repeatability_limit_source_reference"] = None
    data["acceptance_criteria"]["minimum_repetitions_per_point"] = 1
    data["coordinate_bounds"] = {
        "bounds_min_xyz_mm": [0, 0, 0],
        "bounds_max_xyz_mm": [500, 500, 500],
        "source_reference": "survey/approved-envelope",
    }
    result = module().audit(data)
    assert result["acceptance_criteria_declared"] is True
    assert result["batch_status"] == "MEETS_DECLARED_QUALITY_LIMITS_REVIEW_REQUIRED"



def test_non_list_measurements_structure_is_invalid_even_when_empty():
    data = valid_batch()
    data["measurements"] = "not-a-list"
    result = module().audit(data)
    assert "MEASUREMENTS_NOT_A_LIST" in result["batch_issues"]
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_invalid_schema_is_not_hidden_by_empty_measurement_list():
    data = valid_batch()
    data["schema"] = "wrong"
    data["measurements"] = []
    result = module().audit(data)
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_calibration_interval_endpoints_are_inclusive():
    data = valid_batch()
    data["instruments"][0]["calibration_date"] = "2026-12-24"
    data["instruments"][0]["calibration_valid_until"] = "2026-12-24"
    result = module().audit(data)
    assert all(record["calibration_status"] == "DOCUMENTED_CALIBRATION_INTERVAL_COVERS_MEASUREMENT_DATE" for record in result["measurement_results"])
    assert result["batch_status"] == "MEETS_DECLARED_QUALITY_LIMITS_REVIEW_REQUIRED"



def test_measurement_traceability_fields_must_be_nonempty_strings():
    data = valid_batch()
    data["measurements"][0]["evidence_reference"] = {"path": "proof.pdf"}
    result = module().audit(data)
    assert "INVALID_EVIDENCE_REFERENCE_TYPE" in result["measurement_results"][0]["issues"]
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_instrument_identity_fields_must_be_strings():
    data = valid_batch()
    data["instruments"][0]["manufacturer"] = 123
    result = module().audit(data)
    assert result["invalid_instrument_count"] == 1
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_uncertainty_source_reference_must_be_a_string():
    data = valid_batch()
    data["measurements"][0]["uncertainty_evidence_reference"] = ["report.pdf"]
    result = module().audit(data)
    assert "INVALID_UNCERTAINTY_EVIDENCE_REFERENCE_TYPE" in result["measurement_results"][0]["issues"]
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_batch_identifiers_and_metadata_must_be_strings():
    data = valid_batch()
    data["measurement_batch_id"] = 27
    result = module().audit(data)
    assert "INVALID_MEASUREMENT_BATCH_ID_TYPE" in result["batch_issues"]
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_coordinate_bounds_source_reference_must_be_a_string():
    data = valid_batch()
    data["coordinate_bounds"] = {
        "bounds_min_xyz_mm": [0, 0, 0],
        "bounds_max_xyz_mm": [500, 500, 500],
        "source_reference": 123,
    }
    result = module().audit(data)
    assert "INVALID_COORDINATE_BOUNDS_SOURCE_REFERENCE_TYPE" in result["batch_issues"]
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"



def test_non_object_survey_metadata_is_invalid_not_merely_missing():
    data = valid_batch()
    data["survey_metadata"] = []
    result = module().audit(data)
    assert "SURVEY_METADATA_NOT_AN_OBJECT" in result["batch_issues"]
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_blank_measurement_id_is_incomplete_not_a_malformed_numeric_identifier():
    data = valid_batch()
    data["measurements"][0]["measurement_id"] = " "
    result = module().audit(data)
    assert "measurement_id" in result["measurement_results"][0]["missing_fields"]
    assert result["measurement_results"][0]["record_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_RECORD"



def test_nonfinite_repeatability_distance_invalidates_the_point():
    data = valid_batch()
    data["measurements"][0]["xyz_mm"] = [1.7e308, 0, 0]
    data["measurements"][1]["xyz_mm"] = [-1.7e308, 0, 0]
    result = module().audit(data)
    assert result["invalid_repeatability_point_count"] == 1
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"



def test_expanded_uncertainty_requires_positive_coverage_factor():
    data = valid_batch()
    data["measurements"][0]["uncertainty_type"] = "EXPANDED_UNCERTAINTY"
    data["measurements"][0]["uncertainty_coverage_factor"] = None
    result = module().audit(data)
    assert "uncertainty_coverage_factor" in result["measurement_results"][0]["missing_fields"]
    assert result["batch_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"


def test_expanded_uncertainty_accepts_documented_positive_coverage_factor():
    data = valid_batch()
    data["measurements"][0]["uncertainty_type"] = "EXPANDED_UNCERTAINTY"
    data["measurements"][0]["uncertainty_coverage_factor"] = 2.0
    data["measurements"][1]["uncertainty_type"] = "EXPANDED_UNCERTAINTY"
    data["measurements"][1]["uncertainty_coverage_factor"] = 2.0
    data["acceptance_criteria"]["maximum_estimated_uncertainty_type"] = "EXPANDED_UNCERTAINTY"
    result = module().audit(data)
    assert result["batch_status"] == "MEETS_DECLARED_QUALITY_LIMITS_REVIEW_REQUIRED"
    assert result["measurement_results"][0]["uncertainty_coverage_factor"] == 2.0


def test_coverage_factor_is_not_accepted_for_standard_uncertainty():
    data = valid_batch()
    data["measurements"][0]["uncertainty_coverage_factor"] = 2.0
    result = module().audit(data)
    assert "COVERAGE_FACTOR_ONLY_ALLOWED_FOR_EXPANDED_UNCERTAINTY" in result["measurement_results"][0]["issues"]
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_uncertainty_measurement_type_must_match_declared_limit_type():
    data = valid_batch()
    data["measurements"][0]["uncertainty_type"] = "EXPANDED_UNCERTAINTY"
    data["measurements"][0]["uncertainty_coverage_factor"] = 2.0
    result = module().audit(data)
    assert "uncertainty_type_comparable_to_declared_limit" in result["measurement_results"][0]["missing_fields"]
    assert result["records_exceeding_uncertainty_limit"] == 0
    assert result["batch_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"


def test_declared_uncertainty_limit_requires_its_uncertainty_type():
    data = valid_batch()
    data["acceptance_criteria"]["maximum_estimated_uncertainty_type"] = None
    result = module().audit(data)
    assert "acceptance_criteria.maximum_estimated_uncertainty_type" in result["batch_missing_fields"]
    assert result["batch_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"


def test_coverage_factor_must_be_finite_positive_and_non_boolean():
    for value in (0, -1, True, float("inf"), float("nan")):
        data = valid_batch()
        data["measurements"][0]["uncertainty_type"] = "EXPANDED_UNCERTAINTY"
        data["measurements"][0]["uncertainty_coverage_factor"] = value
        result = module().audit(data)
        assert "INVALID_UNCERTAINTY_COVERAGE_FACTOR" in result["measurement_results"][0]["issues"]
        assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"



def test_minimum_repetition_policy_must_be_explicit():
    data = valid_batch()
    del data["acceptance_criteria"]["minimum_repetitions_per_point"]
    result = module().audit(data)
    assert "acceptance_criteria.minimum_repetitions_per_point" in result["batch_missing_fields"]
    assert result["batch_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"


def test_limit_source_reference_without_numeric_limit_is_rejected():
    data = valid_batch()
    data["acceptance_criteria"]["maximum_repeatability_range_mm"] = None
    data["acceptance_criteria"]["repeatability_limit_source_reference"] = "procedure/orphan-reference"
    result = module().audit(data)
    assert "REPEATABILITY_LIMIT_SOURCE_REFERENCE_WITHOUT_NUMERIC_LIMIT" in result["batch_issues"]
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"


def test_uncertainty_type_must_be_a_known_string():
    data = valid_batch()
    data["measurements"][0]["uncertainty_type"] = ["STANDARD_UNCERTAINTY"]
    result = module().audit(data)
    assert result["batch_status"] == "INVALID_MEASUREMENT_DATA"
    assert "UNKNOWN_UNCERTAINTY_TYPE" in result["measurement_results"][0]["issues"]



def test_instrument_calibration_and_resolution_evidence_are_exported():
    result = module().audit(valid_batch())
    instrument = result["instrument_results"][0]
    assert instrument["instrument_id"] == "INSTR-001"
    assert instrument["resolution_mm"] == 0.001
    assert instrument["resolution_source_reference"] == "instrument/manual/page-12"
    assert instrument["calibration_certificate_reference"] == "calibration/certificate-001"
    record = result["measurement_results"][0]
    assert record["calibration_status"] == "DOCUMENTED_CALIBRATION_INTERVAL_COVERS_MEASUREMENT_DATE"
    assert record["calibration_certificate_reference"] == "calibration/certificate-001"



def test_missing_survey_metadata_object_is_incomplete_not_malformed():
    data = valid_batch()
    data["survey_metadata"] = None
    result = module().audit(data)
    assert result["batch_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"
    assert "survey_metadata.coordinate_frame" in result["batch_missing_fields"]


def test_missing_measurements_array_is_incomplete_not_malformed():
    data = valid_batch()
    del data["measurements"]
    result = module().audit(data)
    assert "measurements" in result["batch_missing_fields"]
    assert result["batch_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"


def test_audit_non_object_result_keeps_summary_shape():
    result = module().audit(None)
    assert result["batch_status"] == "INVALID_MEASUREMENT_BATCH"
    assert result["complete_measurement_count"] == 0
    assert result["instrument_results"] == []
    assert result["engineering_release_authorized"] is False



def test_nonfinite_values_in_invalid_metadata_and_references_still_export_strict_json():
    data = valid_batch()
    data["survey_metadata"]["site_name"] = float("nan")
    data["measurements"][0]["evidence_reference"] = float("inf")
    data["instruments"][0]["manufacturer"] = float("nan")
    result = module().audit(data)
    serialized = json.dumps(result, allow_nan=False)
    decoded = json.loads(serialized)
    assert decoded["batch_status"] == "INVALID_MEASUREMENT_DATA"
    assert decoded["site_name"] is None
    assert decoded["measurement_results"][0]["evidence_reference"] is None
    assert decoded["instrument_results"][0]["manufacturer"] is None

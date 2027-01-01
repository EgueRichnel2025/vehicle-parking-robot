"""Tests for Elantra SE underbody geometry capture completeness."""
from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / (
    "simulation/experiments/mechanical-design/"
    "validate_elantra_se_2025_underbody_metrology_capture_v1.py"
)
SPEC = importlib.util.spec_from_file_location("elantra_underbody_capture", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def measured_scalar(feature_id="F-01", dimension_type="actual_linear"):
    item = MODULE.feature_template()
    item.update({
        "feature_id": feature_id, "description": "synthetic test distance",
        "feature_kind": "scalar", "dimension_type": dimension_type,
        "unit": "mm", "capture_status": "measured",
        "readings": [100.0, 100.1, 99.9],
        "method": "synthetic fixture only", "instrument_id": "TEST-INSTRUMENT",
        "instrument_resolution": 0.01, "expanded_uncertainty": 0.1,
        "calibration_certificate_ref": "TEST-CALIBRATION", "datum_ref": "TEST-DATUM",
        "evidence_refs": ["TEST-PHOTO-01"],
        "endpoint_refs": ["TEST-POINT-A", "TEST-POINT-B"] if dimension_type in {"actual_linear", "projected"} else [],
    })
    return item


def complete_record():
    record = MODULE.build_template()
    record["vehicle_identity"] = {
        "identity_status": "confirmed", "model_year": "TEST",
        "trim": "TEST", "market": "TEST", "powertrain": "TEST",
        "transmission": "TEST", "body_code": "TEST",
        "production_date": "2026-12-31", "build_id_or_restricted_reference": "TEST-BUILD",
        "identity_evidence_refs": ["TEST-VEHICLE-BUILD-RECORD"],
    }
    record["survey_state"] = {key: "synthetic test fixture only" for key in MODULE.SURVEY_FIELDS}
    record["survey_state"]["survey_date"] = "2026-12-31"
    record["frame_registration"] = {
        "frame_id": "TEST-FRAME", "origin_definition": "synthetic datum",
        "x_axis_definition": "+X synthetic", "y_axis_definition": "+Y synthetic",
        "z_axis_definition": "+Z synthetic", "gravity_reference_method": "synthetic",
        "registration_method": "synthetic test fixture",
        "registration_report_ref": "TEST-REGISTRATION-REPORT",
        "instrument_id": "TEST-TRACKER", "calibration_certificate_ref": "TEST-CALIBRATION",
        "primary_control_point_refs": ["FIT-1", "FIT-2", "FIT-3"],
        "independent_check_point_refs": ["CHECK-1", "CHECK-2"],
        "independent_check_residuals_mm": [0.02, 0.03],
        "expanded_registration_uncertainty_mm": 0.05,
        "datum_photo_refs": ["TEST-DATUM-PHOTO"],
    }
    component = MODULE.component_template()
    component.update({
        "component_id": "TEST-COMP-01", "component_description": "synthetic component",
        "vehicle_location": "synthetic location", "variant_or_part_identity": "TEST-PART",
        "identity_evidence_refs": ["TEST-IDENTITY-SOURCE"],
        "visibility_and_access_notes": "synthetic note",
        "photo_refs": ["TEST-OVERVIEW-PHOTO"],
        "features": [measured_scalar()],
    })
    record["components"] = [component]
    return record


def test_empty_template_is_not_measurement_or_clearance_authority():
    report = MODULE.validate_record(MODULE.build_template())
    assert report["status"] == "TEMPLATE_EMPTY"
    assert report["component_count"] == 0
    assert report["physical_acceptance"] is False
    assert report["underbody_clearance_authorized"] is False
    assert report["vehicle_contact_or_support_authorized"] is False


def test_complete_synthetic_fixture_is_only_pending_independent_review():
    report = MODULE.validate_record(complete_record())
    assert report["status"] == "CAPTURE_COMPLETE_PENDING_INDEPENDENT_REVIEW"
    assert report["measured_feature_count"] == 1
    assert report["physical_acceptance"] is False
    assert report["cad_master_update_authorized"] is False


def test_projected_and_actual_dimensions_require_two_explicit_endpoints():
    record = complete_record()
    record["components"][0]["features"][0]["dimension_type"] = "projected"
    record["components"][0]["features"][0]["endpoint_refs"] = ["POINT-A"]
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert any("two distinct endpoint references" in issue for issue in report["issues"])


def test_point_xyz_requires_three_xyz_repeats_and_mm():
    record = complete_record()
    point = MODULE.feature_template()
    point.update({
        "feature_id": "POINT-01", "description": "synthetic measured point",
        "feature_kind": "point_xyz", "dimension_type": "coordinate",
        "unit": "mm", "capture_status": "measured",
        "readings": [
            {"x": 1.0, "y": 2.0, "z": 3.0},
            {"x": 1.1, "y": 2.1, "z": 3.1},
            {"x": 0.9, "y": 1.9, "z": 2.9},
        ],
        "method": "synthetic", "instrument_id": "TEST-TRACKER",
        "instrument_resolution": 0.01, "expanded_uncertainty": 0.05,
        "calibration_certificate_ref": "TEST-CAL", "datum_ref": "TEST-FRAME",
        "evidence_refs": ["TEST-POINT-REPORT"],
    })
    record["components"][0]["features"] = [point]
    assert MODULE.validate_record(record)["status"] == "CAPTURE_COMPLETE_PENDING_INDEPENDENT_REVIEW"
    point["readings"] = [{"x": 1, "y": 2, "z": 3}]
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert any("three finite XYZ readings" in issue for issue in report["issues"])


def test_surface_capture_requires_scan_and_quality_report():
    record = complete_record()
    surface = MODULE.feature_template()
    surface.update({
        "feature_id": "SURFACE-01", "description": "synthetic surface scan",
        "feature_kind": "surface_capture", "dimension_type": "profile",
        "unit": "mm", "capture_status": "measured",
        "capture_file_refs": ["TEST-POINT-CLOUD"], "capture_report_ref": "TEST-QA-REPORT",
        "method": "synthetic scan", "instrument_id": "TEST-SCANNER",
        "instrument_resolution": 0.1, "expanded_uncertainty": 0.2,
        "calibration_certificate_ref": "TEST-CAL", "datum_ref": "TEST-FRAME",
        "evidence_refs": ["TEST-SCAN-MANIFEST"],
    })
    record["components"][0]["features"] = [surface]
    assert MODULE.validate_record(record)["status"] == "CAPTURE_COMPLETE_PENDING_INDEPENDENT_REVIEW"
    surface["capture_report_ref"] = None
    assert MODULE.validate_record(record)["status"] == "INCOMPLETE"


def test_photo_or_proxy_status_cannot_become_measured_clearance_evidence():
    for status in ("photo_identification_only", "model_proxy_only", "unknown_not_accessible", "not_measured"):
        record = complete_record()
        feature = record["components"][0]["features"][0]
        feature["capture_status"] = status
        feature["exception_reason"] = "synthetic test reason"
        feature["readings"] = []
        if status in {"photo_identification_only", "model_proxy_only"}:
            feature["evidence_refs"] = ["TEST-REFERENCE"]
        report = MODULE.validate_record(record)
        assert report["status"] == "INCOMPLETE"
        assert report["physical_acceptance"] is False


def test_oem_dimension_requires_document_revision_and_vehicle_applicability():
    record = complete_record()
    feature = record["components"][0]["features"][0]
    feature.update({
        "capture_status": "oem_controlled_dimension",
        "readings": 100.0, "source_authority": "TEST OEM",
        "source_document_ref": "TEST-DOC", "source_revision": "TEST-REV",
        "source_page_or_section": "TEST SECTION",
        "vehicle_applicability_basis": "exact build test fixture",
        "evidence_refs": ["TEST-OEM-EXTRACT"],
    })
    report = MODULE.validate_record(record)
    assert report["status"] == "CAPTURE_COMPLETE_PENDING_INDEPENDENT_REVIEW"
    feature["source_revision"] = None
    assert MODULE.validate_record(record)["status"] == "INCOMPLETE"


def test_frame_fit_points_cannot_be_reused_as_independent_checks():
    record = complete_record()
    record["frame_registration"]["independent_check_point_refs"] = ["FIT-1", "CHECK-2"]
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert any("must be separate from fit/control points" in issue for issue in report["issues"])


def test_duplicate_component_and_feature_ids_are_rejected():
    record = complete_record()
    duplicate = MODULE.component_template()
    duplicate.update(record["components"][0])
    duplicate["features"] = [measured_scalar(feature_id="F-01")]
    record["components"].append(duplicate)
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert any("component_id values must be unique" in issue for issue in report["issues"])
    assert any("feature_id values must be globally unique" in issue for issue in report["issues"])


def test_unknown_vehicle_state_cannot_complete_a_survey():
    record = complete_record()
    record["survey_state"]["fuel_state"] = "UNKNOWN — not observed"
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert any("UNKNOWN is not complete" in issue for issue in report["issues"])


def test_oem_controlled_projected_dimension_also_requires_endpoint_pair():
    record = complete_record()
    feature = record["components"][0]["features"][0]
    feature.update({
        "capture_status": "oem_controlled_dimension",
        "dimension_type": "projected", "readings": 100.0,
        "source_authority": "TEST OEM", "source_document_ref": "TEST-DOC",
        "source_revision": "TEST-REV", "source_page_or_section": "TEST SECTION",
        "vehicle_applicability_basis": "exact build test fixture",
        "evidence_refs": ["TEST-OEM-EXTRACT"], "endpoint_refs": ["POINT-A"],
    })
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert any("two distinct endpoint references" in issue for issue in report["issues"])



def test_reviewed_not_applicable_feature_is_explicit_but_not_a_measurement():
    record = complete_record()
    feature = MODULE.feature_template()
    feature.update({
        "feature_id": "NA-01", "description": "synthetic not-applicable item",
        "feature_kind": "scalar", "dimension_type": "not_applicable",
        "capture_status": "not_applicable",
        "exception_reason": "not relevant to this synthetic fixture",
        "not_applicable_reviewed_by": "TEST-REVIEWER",
        "not_applicable_reviewed_on": "2026-12-31",
    })
    record["components"][0]["features"] = [feature]
    report = MODULE.validate_record(record)
    assert report["status"] == "CAPTURE_COMPLETE_PENDING_INDEPENDENT_REVIEW"
    assert report["not_applicable_feature_count"] == 1
    assert report["incomplete_feature_count"] == 0
    assert report["measured_feature_count"] == 0


def test_not_applicable_feature_cannot_contain_a_numeric_value():
    record = complete_record()
    feature = MODULE.feature_template()
    feature.update({
        "feature_id": "NA-02", "description": "synthetic not-applicable item",
        "feature_kind": "scalar", "dimension_type": "not_applicable",
        "capture_status": "not_applicable",
        "readings": [1.0, 1.0, 1.0],
        "exception_reason": "not relevant to this synthetic fixture",
        "not_applicable_reviewed_by": "TEST-REVIEWER",
        "not_applicable_reviewed_on": "2026-12-31",
    })
    record["components"][0]["features"] = [feature]
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert any("must not carry numeric readings" in issue for issue in report["issues"])


def test_photo_only_feature_is_not_counted_complete_in_component_summary():
    record = complete_record()
    feature = record["components"][0]["features"][0]
    feature["capture_status"] = "photo_identification_only"
    feature["readings"] = []
    feature["exception_reason"] = "identity only"
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert report["component_summaries"][0]["complete_feature_count"] == 0
    assert report["component_summaries"][0]["complete_pending_review"] is False

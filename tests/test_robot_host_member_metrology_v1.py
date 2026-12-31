"""Tests for physical robot host-member identification and section capture."""
from __future__ import annotations
import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "simulation/experiments/mechanical-design/validate_robot_host_member_metrology_v1.py"
SPEC = importlib.util.spec_from_file_location("robot_host_member_metrology", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def measured(unit="mm", value=40.0):
    item = MODULE.measurement_template(unit)
    item.update({
        "status": "measured", "readings": [value, value + 0.01, value - 0.01],
        "method": "synthetic test fixture only", "instrument_id": "TEST-INSTRUMENT",
        "instrument_resolution": 0.01, "expanded_uncertainty": 0.05,
        "calibration_certificate_ref": "TEST-CALIBRATION", "datum_ref": "TEST-DATUM",
        "evidence_refs": ["TEST-PHOTO"],
    })
    return item


def complete_member(section_type="solid_bar"):
    member = MODULE.member_template()
    member["identity"] = {
        "member_id": "MEMBER-TEST-01", "component_location": "synthetic fixture only",
        "part_number": "TEST-PN", "revision": "TEST-REV", "serial_or_lot": "TEST-LOT",
        "identification_method": "synthetic test fixture", "identification_evidence_ref": "TEST-IDENTITY-EVIDENCE",
    }
    member["physical_sample_id"] = "TEST-SAMPLE"
    member["section_type"] = section_type
    member["section_profile_description"] = "synthetic section only; not physical dimensions"
    member["section_sketch_or_drawing_ref"] = "TEST-SECTION-SKETCH"
    member["datum_scheme"] = {"A": "TEST A", "B": "TEST B", "C": "TEST C", "photo_refs": ["TEST-DATUM-PHOTO"]}
    for i, station in enumerate(member["section_stations"]):
        station["longitudinal_location_description"] = f"synthetic station {i + 1}"
        station["datum_ref"] = "TEST-DATUM"
        station["outer_width"] = measured(value=40 + i)
        station["outer_height"] = measured(value=42 + i)
    if section_type in {"closed_hollow_section", "open_channel"}:
        faces = ["top_wall", "bottom_wall", "inboard_wall", "outboard_wall"]
        member["wall_faces"] = faces
        member["wall_thickness_by_face"] = {
            face: [measured(value=2.0 + j * 0.1) for j in range(3)] for face in faces
        }
    member["material"] = {
        "status": "identified", "grade_or_designation": "TEST-GRADE",
        "standard_or_specification": "TEST-STANDARD", "manufacturer": "TEST-MAKER",
        "heat_or_lot": "TEST-HEAT", "certificate_or_traceability_ref": "TEST-CERTIFICATE",
        "identification_method": "synthetic test only", "reviewed_by": "TEST-REVIEWER", "reviewed_on": "2026-12-31",
    }
    member["condition"] = {
        "inspection_method": "synthetic test only", "coating_or_surface_treatment": "TEST",
        "corrosion_observations": "none in synthetic fixture", "damage_or_repair_observations": "none in synthetic fixture",
        "photo_refs": ["TEST-CONDITION-PHOTO"],
    }
    member["attachment_permissions"] = {
        "drilling": "prohibited", "welding": "prohibited", "authority_ref": "TEST-AUTHORITY",
        "reviewed_by": "TEST-REVIEWER", "reviewed_on": "2026-12-31",
    }
    member["general_photo_refs"] = ["TEST-OVERVIEW-1", "TEST-OVERVIEW-2"]
    return member


def complete_record(section_type="solid_bar"):
    record = MODULE.build_template()
    record["survey_context"] = {
        "vehicle_build_id": "TEST-VEHICLE", "robot_assembly_id": "TEST-ROBOT",
        "assembly_revision": "TEST-REV", "survey_date": "2026-12-31",
        "operator_id": "TEST-OPERATOR", "measurement_condition": "synthetic unit-test fixture only",
    }
    record["members"] = [complete_member(section_type)]
    return record


def test_empty_template_is_detected_and_does_not_claim_acceptance():
    report = MODULE.validate_record(MODULE.build_template())
    assert report["status"] == "TEMPLATE_EMPTY"
    assert report["member_count"] == 0
    assert report["physical_acceptance"] is False
    assert report["structural_design_authorized"] is False


def test_complete_solid_member_is_only_pending_engineering_review():
    report = MODULE.validate_record(complete_record("solid_bar"))
    assert report["status"] == "MET-001-003-004_COMPLETE_PENDING_ENGINEERING_REVIEW"
    assert report["complete_member_count"] == 1
    assert report["measured_numeric_characteristics"] == 6
    assert report["physical_acceptance"] is False
    assert report["fea_authorized"] is False


def test_hollow_member_requires_every_wall_face_at_three_stations():
    record = complete_record("closed_hollow_section")
    report = MODULE.validate_record(record)
    assert report["status"] == "MET-001-003-004_COMPLETE_PENDING_ENGINEERING_REVIEW"
    assert report["measured_numeric_characteristics"] == 18
    del record["members"][0]["wall_thickness_by_face"]["top_wall"][1]
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert any("three station measurements required" in issue for issue in report["issues"])


def test_unknown_material_cannot_complete_member_record():
    record = complete_record()
    record["members"][0]["material"]["status"] = "unknown"
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert any("traceable grade/specification" in issue for issue in report["issues"])


def test_duplicate_station_ids_are_rejected():
    record = complete_record()
    record["members"][0]["section_stations"][2]["station_id"] = record["members"][0]["section_stations"][1]["station_id"]
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert any("station IDs must be unique" in issue for issue in report["issues"])


def test_solid_bar_must_not_claim_wall_thickness():
    record = complete_record("solid_bar")
    record["members"][0]["wall_faces"] = ["upper"]
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert any("solid bar must not declare wall thickness" in issue for issue in report["issues"])


def test_member_is_not_counted_complete_when_identity_or_material_has_errors():
    record = complete_record()
    record["members"][0]["identity"]["part_number"] = None
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert report["complete_member_count"] == 0


def test_undeclared_wall_face_data_is_rejected():
    record = complete_record("closed_hollow_section")
    record["members"][0]["wall_thickness_by_face"]["unlisted_face"] = [
        measured(), measured(), measured()
    ]
    report = MODULE.validate_record(record)
    assert report["status"] == "INCOMPLETE"
    assert report["complete_member_count"] == 0
    assert any("undeclared wall-face keys" in issue for issue in report["issues"])

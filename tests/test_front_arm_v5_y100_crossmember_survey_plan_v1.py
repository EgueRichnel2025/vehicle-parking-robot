import csv
import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "cad/reports/robot/front_arm_v5_y100_crossmember_survey_template_v1.json"
CAPTURE_CSV = ROOT / "cad/reports/robot/front_arm_v5_y100_crossmember_survey_capture_v1.csv"
DIAGRAM = ROOT / "assets/diagrams/mechanical/front-arm-v5-y100-crossmember-survey-plan-v1.svg"
DOC = ROOT / "docs/mechanical/front-arm-v5-y100-crossmember-survey-plan-v1.md"


def template():
    return json.loads(TEMPLATE.read_text(encoding="utf-8"))


def capture_rows():
    with CAPTURE_CSV.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_survey_is_blocked_until_a_physical_robot_chassis_exists():
    data = template()
    assert data["status"] == "NOT_STARTED_NO_PHYSICAL_ROBOT_CHASSIS"
    assert data["physical_sample"]["available"] is False
    assert data["review"]["physical_observations_recorded"] is False
    assert data["review"]["measurement_review_complete"] is False


def test_cad_coordinates_are_explicitly_not_physical_measurements():
    data = template()
    assert data["cad_reference"]["crossmember_object"] == "Front_Compact_v2_deployed_06"
    assert data["cad_reference"]["rail_support_centres_world_xy_mm"] == [
        [-1099.0, -170.0], [-1099.0, -70.0]
    ]
    assert all(s["position_basis"] == "CAD_ONLY_NOT_PHYSICAL_DATUM" for s in data["measurement_stations"])
    assert all(p["nominal_is_cad_only"] is True for p in data["support_patches"])
    assert data["physical_datums"]["cad_to_physical_transform_recorded"] is False


def test_three_section_stations_and_two_support_patches_are_present():
    data = template()
    assert [s["id"] for s in data["measurement_stations"]] == [
        "RAIL_A_SUPPORT", "MID_BETWEEN_SUPPORTS", "RAIL_B_SUPPORT"
    ]
    assert [p["id"] for p in data["support_patches"]] == ["RAIL_A_SUPPORT", "RAIL_B_SUPPORT"]
    assert len(data["measurement_stations"][0]["features"]) == 13
    assert len(data["support_patches"][0]["features"]) == 10


def test_all_measurement_observations_and_provenance_fields_are_blank():
    data = template()
    collections = [s["features"] for s in data["measurement_stations"]]
    collections += [p["features"] for p in data["support_patches"]]
    collections += [data["relative_geometry"]]
    for collection in collections:
        for value in collection.values():
            if not isinstance(value, dict) or "observations_mm" not in value:
                continue
            assert value["observations_mm"] == [None, None, None]
            assert value["method"] is None
            assert value["instrument_id"] is None
            assert value["instrument_resolution_mm"] is None
            assert value["expanded_uncertainty_mm"] is None


def test_csv_contains_59_empty_capture_rows_with_repeat_and_traceability_columns():
    rows = capture_rows()
    assert len(rows) == 59
    assert sum(r["zone"] == "CROSSMEMBER_SECTION" for r in rows) == 39
    assert sum(r["zone"] == "SUPPORT_PATCH" for r in rows) == 20
    required = {
        "reading_1_mm", "reading_2_mm", "reading_3_mm", "method", "instrument_id",
        "instrument_resolution_mm", "expanded_uncertainty_mm", "photo_reference"
    }
    assert required.issubset(rows[0])
    assert all(not r[k] for r in rows for k in required)


def test_unknown_attachment_permissions_and_all_engineering_authorities_remain_blocked():
    data = template()
    assert data["physical_sample"]["attachment_permissions"] == {
        "drilling": "unknown", "welding": "unknown", "clamping": "unknown", "existing_holes_only": "unknown"
    }
    assert all(value is False for value in data["review"].values() if isinstance(value, bool))


def test_svg_and_document_are_present_and_preserve_the_non_authorizing_status():
    ET.parse(DIAGRAM)
    document = DOC.read_text(encoding="utf-8")
    assert "châssis physique" in document
    assert "aucun berceau" in document
    assert "Aucune FEA" in document

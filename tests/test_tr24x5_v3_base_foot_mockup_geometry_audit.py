import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOCKUP = ROOT / "cad/assemblies/test-benches/tr24x5_v3_base_foot_architecture_mockups_v1"
REPORT = ROOT / "simulation/results/tr24x5_v3_base_foot_mockup_geometry_audit_v1/tr24x5_v3_base_foot_mockup_geometry_audit_v1.json"
CSV = ROOT / "simulation/results/tr24x5_v3_base_foot_mockup_geometry_audit_v1/tr24x5_v3_base_foot_mockup_geometry_audit_v1.csv"
EXPECTED = {
    "CONTINUOUS_UNDERFRAME_SHOE": ("A", 58, 1),
    "THREE_LOCAL_SEATS_AND_NODE_CASSETTE": ("B", 68, 3),
    "DEMOUNTABLE_CLAMPING_SHOE": ("C", 88, 7),
}


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_read_only_mockup_audit_reports_all_three_native_scenes():
    data = report()
    assert data["case"] == "tr24x5_v3_base_foot_mockup_geometry_audit_v1"
    assert data["status"] == "PASS_MOCKUP_METADATA_AND_OBJECT_INVENTORY_ONLY"
    assert data["all_checks_passed"] is True
    assert {x["architecture_id"] for x in data["architectures"]} == set(EXPECTED)


def test_native_object_and_zero_thickness_surface_counts_match_manifest():
    data = report()
    for item in data["architectures"]:
        _, object_count, marker_count = EXPECTED[item["architecture_id"]]
        assert item["actual_object_count"] == object_count
        assert item["manifest_object_count"] == object_count
        assert item["zero_thickness_surface_count"] == marker_count
        assert item["all_checks_passed"] is True


def test_no_mockup_is_misclassified_as_physical_or_fabrication_released():
    for item in report()["architectures"]:
        assert item["physical_component_count"] == 0
        assert item["fabrication_dimensioned_count"] == 0
        assert item["unclassified_or_authorized_mesh_count"] == 0
        assert item["checks"]["scene_no_structural_release"] is True


def test_audit_hashes_match_unchanged_native_blend_files():
    for item in report()["architectures"]:
        path = ROOT / item["blend_path"]
        assert path.is_file()
        import hashlib
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"]


def test_object_inventory_csv_is_present_and_has_all_214_objects():
    assert CSV.is_file()
    rows = CSV.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 215
    assert rows[0].startswith("architecture_code,architecture_id,object_name,object_type")


def test_report_explicitly_limits_pass_to_mockup_metadata_and_not_real_engineering():
    interpretation = report()["interpretation"].lower()
    for phrase in ("does not validate real access geometry", "member sections", "fabrication", "foundations"):
        assert phrase in interpretation

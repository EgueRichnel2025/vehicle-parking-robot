import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_base_clearance_audit_v1/compact_v2_mecanum_base_clearance_audit_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_baseline_audit_finds_original_drive_to_rail_interferences():
    data = report()
    assert data["case"] == "compact_v2_mecanum_base_clearance_audit_v1"
    assert data["status"] == "EXACT_GEOMETRY_INTERFERENCES_FOUND"
    assert data["mecanum_candidate_mesh_count"] == 176
    assert data["positive_aabb_candidate_pair_count"] == 80
    assert data["exact_boolean_pair_count"] == 80
    assert data["exact_positive_intersection_pair_count"] == 56
    assert data["self_pairs_evaluated"] == 0


def test_all_eight_drive_units_are_represented_by_the_candidate_inventory():
    data = report()
    assert data["checks"]["all_eight_wheels_contribute_candidate_meshes"] is True
    assert data["checks"]["candidate_objects_are_unique_and_not_obstructions"] is True
    assert data["candidate_roles"] == {
        "CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY": 8,
        "HOLLOW_BARREL_MECANUM_ROLLER_PROXY": 72,
        "HOLLOW_MECANUM_HUB_SLEEVE_PROXY": 8,
        "MECANUM_SIDE_PLATE_PROXY": 16,
        "ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION": 72,
    }


def test_baseline_exact_interferences_separate_48_frame_hits_from_8_gearbox_engagements():
    pairs = report()["pairs"]
    positive = [item for item in pairs if item["positive_exact_intersection_above_1e_6mm3"]]
    frame = [item for item in positive if "_Compact_v2_Base_" in item["obstruction_object"]]
    gearbox = [item for item in positive if item["obstruction_object"].startswith("GEARBOX_ENVELOPE | ")]
    assert len(positive) == 56
    assert len(frame) == 48
    assert len(gearbox) == 8
    assert all(item["exact_intersection_volume_mm3"] > 0 for item in frame + gearbox)


def test_baseline_audit_keeps_hardware_release_blocked():
    data = report()
    assert data["checks"]["no_exact_positive_interference_above_1e_6mm3"] is False
    assert all(value is False for value in data["authorizations"].values())
    assert "does not assess deflection" in data["interpretation"]

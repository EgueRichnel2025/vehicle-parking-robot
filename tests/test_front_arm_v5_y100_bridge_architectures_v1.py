import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v5_y100_bridge_architectures_v1.json"


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_both_bridge_variants_are_explicitly_blocked():
    report = load_report()
    assert report["status"] == "BOTH_OPTIONS_BLOCKED_BY_MOVING_ADAPTER_COLLISION"
    assert report["engineering_decision"]["preferred_variant"] is None


def test_each_variant_checks_all_412_poses_and_detects_mobile_collisions():
    report = load_report()
    for variant in report["variants"].values():
        screen = variant["motion_screen"]
        assert screen["states_checked"] == 412
        assert screen["motion_states_complete"] is True
        assert screen["mobile_colliding_states"] == 412
        assert screen["mobile_adapter_triangle_intersections"] > 0
        assert screen["packaging_screen_clear"] is False


def test_collision_pairs_include_both_adapters_and_the_transverse_yoke():
    report = load_report()
    for variant in report["variants"].values():
        pairs = {tuple(pair) for pair in variant["motion_screen"]["mobile_collision_pairs"]}
        assert len(pairs) == 4
        assert any("Angle_Adapter_A" in pair[0] and "Rail_A_Stanchion" in pair[1] for pair in pairs)
        assert any("Angle_Adapter_B" in pair[0] and "Rail_B_Stanchion" in pair[1] for pair in pairs)
        assert sum("Moving_Transverse_Yoke_V2" in pair[0] for pair in pairs) == 2


def test_bridge_footprints_and_rail_hole_heights_are_consistent():
    report = load_report()
    a = report["variants"]["A_FULL_SPAN"]["geometry"]
    b = report["variants"]["B_LOCAL_CANTILEVER"]["geometry"]
    assert a["bridge_span_y_mm"] == 340.0
    assert b["bridge_span_y_mm"] == 144.0
    assert a["left_longeron_top_contact_nominal_area_mm2"] > 0
    assert a["right_longeron_top_contact_nominal_area_mm2"] > 0
    assert b["left_longeron_top_contact_nominal_area_mm2"] > 0
    assert b["right_longeron_top_contact_nominal_area_mm2"] == 0
    assert a["rail_holes_geometrically_within_stanchions"] is True
    assert b["rail_holes_geometrically_within_stanchions"] is True
    assert report["rail_reference"]["nominal_rail_z_bounds_mm"] == [54.0, 170.0]
    assert report["rail_reference"]["mounting_hole_z_mm"] == [82.0, 142.0]


def test_no_structural_or_vehicle_lifting_authority_is_claimed():
    decision = load_report()["engineering_decision"]
    assert decision["structural_sizing_completed"] is False
    assert decision["material_selected"] is False
    assert decision["fasteners_selected"] is False
    assert decision["fea_completed"] is False
    assert decision["physical_chassis_verified"] is False
    assert decision["vehicle_lifting_authorized"] is False

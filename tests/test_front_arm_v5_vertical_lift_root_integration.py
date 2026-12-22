import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v5_vertical_lift_root_integration_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_v5_root_plate_intersects_boss_when_stowed_and_separates_after_lift():
    lift = report()["v5_root_interface"]["lift"]
    stowed, raised = lift["frames"]
    assert stowed["frame"] == 1 and stowed["boss_base_overlap"] is True
    assert abs(stowed["boss_base_exact_intersection_volume_mm3"] - 890.542257) < 1e-3
    assert raised["frame"] == 16 and raised["boss_base_overlap"] is False
    assert raised["boss_base_exact_intersection_volume_mm3"] == 0.0
    assert abs(raised["boss_base_aabb_gap_mm"][2] - 30.0) < 1e-3


def test_v5_validator_excludes_unresolved_root_mount_and_scene_has_no_lift_hardware():
    lift = report()["v5_root_interface"]["lift"]
    assert lift["nominal_stroke_mm"] == 36.0
    assert lift["validator_excludes_pivot_boss_as_mount_interface"] is True
    assert lift["lift_stage_hardware_objects_in_v5_scene"] == 0
    assert report()["v5_root_interface"]["pivot_boss"]["known_bore_or_retention_geometry"] is False


def test_legacy_lift_v1_moving_parts_have_a_confirmed_mm_m_coordinate_defect():
    legacy = report()["legacy_vertical_lift_v1"]
    assert legacy["builder_unit_defect_confirmed"] is True
    assert legacy["maximum_moving_component_center_error_mm"] > 1158.7
    assert legacy["maximum_moving_component_center_error_mm"] < 1158.8
    assert legacy["correct_local_coordinate_formula"] == "c*MM-PIVOT"
    assert legacy["builder_formula_box_obj"] == "(c + Vector(k)*s - PIVOT)*MM"


def test_legacy_lift_v1_fixed_and_moving_geometry_offsets_are_distinguished():
    legacy = report()["legacy_vertical_lift_v1"]
    assert 1.15 < legacy["maximum_static_component_center_error_mm"] < 1.17
    expected_offset = legacy["expected_common_world_offset_from_mixed_unit_formula_mm"]
    for frame in legacy["moving_hardware_coordinate_audit"]:
        lift = frame["nominal_lift_from_stowed_mm"]
        assert abs(lift) < 1e-3 or abs(lift - 32.0) < 1e-3
        for component in frame["moving_components"].values():
            assert abs(component["center_error_mm"] - 1158.731675) < 1e-3
            assert all(abs(component["center_delta_mm"][i] - expected_offset[i]) < 1e-3 for i in range(3))


def test_audit_does_not_approve_a_mount_or_loaded_motion():
    d = report()
    assert d["status"] == "blocking_integration_gaps_detected"
    assert all(value is False for value in d["decision"].values())

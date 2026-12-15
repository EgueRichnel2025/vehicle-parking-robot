import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v8_z25_global_integration_v1.json"
BASELINE = ROOT / "cad/reports/robot/front_arm_deployment_sequence_v5_collision_validation.json"
RUNNER = ROOT / "simulation/experiments/mechanical-design/run_front_arm_v8_z25_global_integration_screen_v1.py"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_z25_global_screen_records_conditional_offset_and_blocked_status():
    data = report()
    assert data["study"] == "front_arm_v8_z25_global_integration_v1"
    assert data["status"] == "blocked_without_mount_and_lift_redesign"
    assert data["scenario"]["assumed_root_z_offset_mm"] == -19.5
    assert data["scenario"]["not_a_direct_cad_attachment"] is True


def test_v8_and_v5_host_geometry_are_not_mistaken_for_matching_sections():
    data = report()["interface_geometry_comparison"]
    assert data["v8_external_ear_host_assumption"]["rhs_cross_section_mm"] == [76, 88, 4.5]
    assert data["v8_external_ear_host_assumption"]["external_ear_dimensions_mm"] == [22, 12, 24]
    assert data["actual_v5_robot_mount"]["telescopic_base_outer_envelope_world_aabb_dimensions_mm"] == [54, 186, 16]
    assert data["actual_v5_robot_mount"]["pivot_support_world_aabb_dimensions_mm"] == [34, 34, 12]
    assert data["direct_host_correspondence_found"] is False


def test_conditional_global_motion_screen_detects_361_colliding_states():
    data = report()["conditional_motion_results"]
    assert data["sampled_motion_states"] == 412
    assert data["exact_triangle_intersection_pairs_detected"] == 150283
    expected = {
        "lift": (18, 37),
        "yaw": (90, 91),
        "stow_slide": (15, 15),
        "telescope_extension": (127, 127),
        "tip_vertical_alignment": (14, 14),
        "tip_unfold": (91, 91),
        "tip_drop": (6, 37),
    }
    for phase, (colliding, sampled) in expected.items():
        row = data["phases"][phase]
        assert row["states_with_exact_triangle_intersections"] == colliding
        assert row["sampled_states"] == sampled
        assert row["conditional_collision_free"] is False
        assert row["baseline_collision_free"] is True
    assert sum(x[0] for x in expected.values()) == 361


def test_internal_telescope_interfaces_remain_clear_in_conditional_offset():
    data = report()["conditional_motion_results"]
    result = data["telescopic_internal_interfaces"]
    assert result["sampled_extension_states"] == 127
    assert result["interface_comparisons"] == 381
    assert result["exact_triangle_intersections"] == 0
    assert result["collision_free_all_samples"] is True


def test_lowered_mount_requires_unvalidated_additional_lift_recovery():
    data = report()["kinematic_implication"]
    assert data["existing_v5_lift_stroke_mm"] == 36.0
    assert data["root_datum_shift_mm"] == 19.5
    assert data["nominal_stroke_if_recovery_is_added_to_current_36mm_stage_mm"] == 55.5
    assert "not proof" in data["interpretation"]


def test_no_architecture_or_engineering_release_is_authorized():
    data = report()
    assert data["engineering_assessment"]["external_ears_z25_compatible_without_rework"] is False
    assert data["engineering_assessment"]["external_ears_architecture_selected"] is False
    assert data["engineering_assessment"]["short_return_option_selected"] is False
    assert all(value is False for value in data["authorization"].values())


def test_runner_supports_reproducible_conditional_blender_validation():
    source = RUNNER.read_text(encoding="utf-8")
    validator = (ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/validate_front_arm_deployment_sequence_v5.py").read_text(encoding="utf-8")
    assert "FRONT_ARM_ROOT_OFFSET_Z_MM" in source
    assert "FRONT_ARM_VALIDATION_OUT" in validator
    assert "ROOT_OFFSET_Z_MM" in validator

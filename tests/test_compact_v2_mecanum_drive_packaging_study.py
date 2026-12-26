import hashlib
import json
from pathlib import Path

from src.mobility.layout import ROLLER_HAND_BY_WHEEL

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_drive_continuity_study_v1.blend"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_packaging_study_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_mecanum_drive_packaging_study_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_mecanum_drive_packaging_study_v1_validation.json"
RENDER = ROOT / "assets/renders/compact_v2_mecanum_drive_packaging_study_v1/front_left_mecanum_wheel.png"


def build_report():
    return json.loads(BUILD.read_text(encoding="utf-8"))


def validation_report():
    return json.loads(VALIDATION.read_text(encoding="utf-8"))


def test_mecanum_scene_is_a_separate_variant_and_preserves_its_source():
    data = build_report()
    assert data["status"] == "MECANUM_GEOMETRY_VARIANT_BUILT_PENDING_INDEPENDENT_VALIDATION"
    assert data["system"]["robot_count"] == 2
    assert data["system"]["wheel_count"] == 8
    assert data["system"]["roller_count_total"] == 72
    assert data["system"]["side_plate_count"] == 16
    assert data["system"]["hub_sleeve_count"] == 8
    assert data["system"]["roller_axle_pin_count"] == 72
    assert SCENE.is_file() and SOURCE.is_file()
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == data["source_scene_sha256"]
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == data["output_scene_sha256"]


def test_four_wheel_hand_pattern_matches_the_kinematic_x_layout_on_both_robots():
    for corner in build_report()["corners"]:
        expected = {name: ("LEFT" if hand < 0 else "RIGHT") for name, hand in ROLLER_HAND_BY_WHEEL.items()}
        assert corner["handedness"] == expected[corner["wheel_position"]]
        assert corner["kinematic_coefficients"]["vy"] == (-1 if expected[corner["wheel_position"]] == "RIGHT" else 1)
        assert abs(corner["kinematic_coefficients"]["yaw_rate"]) == 0.35
        assert corner["geometry_mm"]["roller_count"] == 9
        assert len(corner["object_names"]["rollers"]) == 9
        assert len(corner["object_names"]["side_plates"]) == 2
        assert len(corner["object_names"]["roller_pins"]) == 9


def test_barrel_roller_geometry_uses_45_degree_skew_and_decreasing_end_radius():
    params = build_report()["design_basis"]
    assert params["roller_skew_angle_deg"] == 45.0
    assert params["roller_count_per_wheel"] == 9
    assert params["roller_end_radius_mm"] < params["roller_radius_at_midspan_mm"]
    assert params["roller_core_half_extent_y_mm"] > 17.94
    assert params["roller_axis_length_mm"] > 50.0


def test_mecanum_candidate_exceeds_current_compact_wheel_envelope_explicitly():
    packaging = build_report()["packaging_summary"]
    assert packaging["complete_wheel_axial_width_mm"] > 49.0
    assert packaging["current_smooth_wheel_width_mm"] == 44.0
    assert packaging["axial_excess_with_side_plates_mm"] > 5.0
    assert packaging["nominal_outer_diameter_mm"] == 94.0
    assert packaging["current_smooth_wheel_outer_diameter_mm"] == 90.0
    assert packaging["outer_diameter_excess_vs_current_mm"] == 4.0


def test_independent_reopen_validator_reports_all_eight_corners_and_meshes_pass():
    data = validation_report()
    assert data["status"] == "INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_PACKAGING_STUDY_ONLY"
    assert data["all_checks_passed"] is True
    assert data["kinematic_sign_audit"]["all_corners_use_full_L_plus_W_yaw_lever"] is True
    assert data["kinematic_sign_audit"]["yaw_lever_min_m"] == 0.35
    assert data["kinematic_sign_audit"]["yaw_lever_max_m"] == 0.35
    assert len(data["corners"]) == 8
    for corner in data["corners"]:
        assert corner["all_checks_passed"] is True
        assert len(corner["roller_mesh_stats"]) == 9
        assert len(corner["side_plate_mesh_stats"]) == 2
        assert len(corner["pin_mesh_stats"]) == 9
        for stats in corner["roller_mesh_stats"] + corner["side_plate_mesh_stats"] + corner["pin_mesh_stats"] + [corner["hub_mesh_stats"]]:
            assert stats["closed_manifold"] is True
            assert stats["single_component"] is True
            assert stats["positive_volume"] is True


def test_neighbour_rollers_and_pins_do_not_intersect_in_geometry_screen():
    data = validation_report()
    assert data["system_summary"]["maximum_exact_neighbour_roller_intersection_mm3"] < 1e-6
    assert data["system_summary"]["maximum_exact_pin_roller_intersection_mm3"] < 1e-6
    for corner in data["corners"]:
        assert max(corner["neighbour_intersection_volumes_mm3"]) < 1e-6
        assert max(corner["pin_roller_intersection_volumes_mm3"]) < 1e-6


def test_side_plate_hole_edge_ligament_screen_passes_but_does_not_qualify_strength():
    validation = validation_report()
    assert validation["system_summary"]["minimum_side_plate_hole_edge_ligament_mm"] >= 3.0
    assert all(value is False for value in validation["authorizations"].values())
    limitations = " ".join(validation["limitations"]).lower()
    assert "not a strength" in limitations
    assert "fatigue" in limitations


def test_all_builder_authorizations_remain_false_and_render_exists():
    assert all(value is False for value in build_report()["authorizations"].values())
    assert RENDER.is_file() and RENDER.stat().st_size > 10000

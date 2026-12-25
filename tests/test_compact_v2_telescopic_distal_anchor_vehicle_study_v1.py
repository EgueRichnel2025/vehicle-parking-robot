import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1_validation.json"
SCREEN = ROOT / "simulation/results/compact_v2_telescopic_distal_anchor_vehicle_envelope_v1.json"
RENDER_DIR = ROOT / "assets/renders/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_distal_vehicle_scene_is_reproducible_and_has_three_renders():
    build = read(BUILD)
    validation = read(VALIDATION)
    assert SCENE.is_file()
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == build["output_scene_sha256"]
    assert build["output_scene_sha256"] == validation["source_scene_sha256"]
    expected = (
        "distal_reeving_integrated_full_extension.png",
        "distal_reeving_fixed_support_booms.png",
        "distal_reeving_top_layout.png",
    )
    assert all((RENDER_DIR / name).is_file() and (RENDER_DIR / name).stat().st_size > 10000
               for name in expected)


def test_stationary_supports_and_return_blocks_are_present_in_the_scene_inventory():
    build = read(BUILD)
    inventory = build["hardware_inventory"]
    assert build["fixed_support_geometry_mm"]["boom_section_mm"] == [14.0, 14.0]
    assert build["fixed_support_geometry_mm"]["root_mount_plate_mm"] == [18.0, 18.0, 18.0]
    assert build["fixed_support_geometry_mm"]["distal_mount_plate_mm"] == [20.0, 20.0, 20.0]
    assert inventory["stationary_support_booms"] == 2
    assert inventory["root_mount_plates"] == 2
    assert inventory["distal_fixed_mount_plates"] == 2
    assert inventory["root_beam_saddle_ties"] == 2
    assert inventory["fixed_multigroove_block_housings"] == 2
    assert inventory["root_return_block_housings"] == 2
    assert inventory["fixed_extension_sheaves"] == 3
    assert inventory["fixed_retraction_sheaves"] == 3
    assert inventory["stage1_extension_moving_sheaves"] == 3
    assert inventory["stage1_retraction_moving_sheaves"] == 3
    assert inventory["stage1_and_stage2_lock_pin_shafts_retimed"] == 8


def test_reopened_cad_validation_passes_topology_motion_and_proxy_clearance():
    data = read(VALIDATION)
    assert data["status"] == "DISTAL_REEVING_CAD_SCENE_REOPENED_GEOMETRY_AND_PROXY_SCREEN_PASSED_STUDY_ONLY"
    assert data["all_checks_passed"] is True
    assert all(data["checks"].values())
    assert data["inventory"]["generated_hardware_meshes"] == 44
    assert data["inventory"]["yaw_rotor_parented_hardware_meshes"] == 44
    assert data["checks"]["all_generated_hardware_meshes_follow_the_front_left_yaw_rotor"] is True
    assert data["inventory"]["front_left_lock_pin_shafts"] == 8
    assert data["inventory"]["front_left_lock_pin_heads"] == 8
    assert len(data["round_trip_pose_checks"]) == 5
    assert len(data["lock_pin_checks"]) == 40
    for quality in data["mesh_quality"].values():
        assert quality["closed_manifold"] is True
        assert quality["single_component"] is True
        assert quality["positive_volume"] is True


def test_persistent_hardware_scene_is_clear_of_all_screened_proxy_families():
    clearance = read(VALIDATION)["static_scene_clearance"]
    assert clearance["drive_collision_pairs"] == 0
    assert clearance["rail_collision_pairs"] == 0
    assert clearance["underbody_collision_pairs"] == 0
    assert clearance["minimum_drive_aabb_gap_mm"] >= 2.5
    assert clearance["minimum_rail_aabb_gap_mm"] >= 2.5
    assert clearance["minimum_underbody_proxy_gap_mm"] >= 2.5
    screen = read(SCREEN)["clearance_results"]
    assert screen["drive_aabb_collision_pairs"] == 0
    assert screen["rail_aabb_collision_pairs"] == 0
    assert screen["underbody_collision_pairs"] == 0


def test_motion_and_pin_sequence_are_preserved_in_the_saved_vehicle_scene():
    build = read(BUILD)
    poses = build["motion_schedule"]
    assert poses == {
        "1": {"stage1_mm": 0.0, "stage2_absolute_mm": 0.0, "stage2_relative_mm": 0.0},
        "61": {"stage1_mm": 48.0, "stage2_absolute_mm": 144.0, "stage2_relative_mm": 96.0},
        "121": {"stage1_mm": 96.0, "stage2_absolute_mm": 288.0, "stage2_relative_mm": 192.0},
        "181": {"stage1_mm": 48.0, "stage2_absolute_mm": 144.0, "stage2_relative_mm": 96.0},
        "241": {"stage1_mm": 0.0, "stage2_absolute_mm": 0.0, "stage2_relative_mm": 0.0},
    }
    checks = read(VALIDATION)["round_trip_pose_checks"]
    assert all(row["passed"] for row in checks)
    pin_checks = read(VALIDATION)["lock_pin_checks"]
    assert all(row["passed"] for row in pin_checks)
    inserted = {frame: sum(row["inserted"] for row in pin_checks if row["frame"] == frame)
                for frame in (1, 61, 121, 181, 241)}
    assert inserted == {1: 4, 61: 0, 121: 4, 181: 0, 241: 4}


def test_no_structural_or_manufacturing_release_is_claimed():
    build = read(BUILD)
    validation = read(VALIDATION)
    assert all(value is False for value in build["authorizations"].values())
    assert all(value is False for value in validation["authorizations"].values())
    limits = " ".join(validation["limitations"]).lower()
    assert "support booms" in limits
    assert "no continuous-rope topology" in limits
    assert "no fea" in limits


def test_support_boom_stiffness_screen_is_parameterized_and_14mm_case_is_recorded():
    stiffness = read(ROOT / "simulation/results/compact_v2_distal_reeving_support_boom_stiffness_v1.json")
    summary = stiffness["summary"]
    assert summary["8x8_retraction_boom_deflection_at_25n_per_strand_and_6t_reaction_mm"] > 2.0
    assert summary["14x14_retraction_boom_deflection_at_100n_per_strand_and_6t_reaction_mm"] < 2.0
    assert summary["14x14_retraction_boom_combined_stress_at_100n_per_strand_and_6t_reaction_mpa"] < 150.0
    assert all(value is False for value in stiffness["authorizations"].values())


def test_14mm_support_boom_keeps_the_vehicle_proxy_margin_gate():
    sweep = read(ROOT / "simulation/results/compact_v2_distal_reeving_support_boom_section_sweep_v1.json")
    row = next(item for item in sweep["results"] if item["square_section_side_mm"] == 14.0)
    assert row["drive_aabb_collision_pairs"] == 0
    assert row["rail_aabb_collision_pairs"] == 0
    assert row["underbody_collision_pairs"] == 0
    assert row["minimum_underbody_proxy_gap_mm"] >= 2.5
    assert row["passes_2p5mm_proxy_margin"] is True

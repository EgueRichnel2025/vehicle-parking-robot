import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_cable_reeving_vehicle_integration_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_telescopic_cable_reeving_vehicle_integration_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_telescopic_cable_reeving_vehicle_integration_v1_validation.json"
KINEMATICS = ROOT / "simulation/results/compact_v2_telescopic_differential_cable_reeving_v1.json"
VERTICAL_SWEEP = ROOT / "simulation/results/compact_v2_telescopic_cable_reeving_vertical_offset_sweep_v1.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_integrated_scene_and_root_beam_datum_are_reproducible():
    build = read(BUILD)
    assert SCENE.is_file()
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == build["output_scene_sha256"]
    assert build["module"] == "Front_-1_-1"
    assert build["cable_track_vertical_offset_mm_in_root_rotor_frame"] == -12.0
    assert build["default_scene_frame"] == 121
    datum = build["root_beam_datum"]
    assert abs(datum["root_start_world_mm"][0] + 1156.0) < 0.1
    assert abs(datum["root_start_world_mm"][1] + 133.0) < 0.1
    assert abs(datum["root_start_world_mm"][2] - 147.5) < 0.1
    assert build["imported_cable_component_count"] == 112


def test_full_round_trip_motion_reaches_stow_and_full_extension():
    build = read(BUILD)
    poses = build["simultaneous_stage_schedule"]
    assert poses == {
        "1": {"stage1_mm": 0.0, "stage2_absolute_mm": 0.0, "stage2_relative_mm": 0.0},
        "61": {"stage1_mm": 48.0, "stage2_absolute_mm": 144.0, "stage2_relative_mm": 96.0},
        "121": {"stage1_mm": 96.0, "stage2_absolute_mm": 288.0, "stage2_relative_mm": 192.0},
        "181": {"stage1_mm": 48.0, "stage2_absolute_mm": 144.0, "stage2_relative_mm": 96.0},
        "241": {"stage1_mm": 0.0, "stage2_absolute_mm": 0.0, "stage2_relative_mm": 0.0},
    }
    assert build["retimed_lock_pin_count"] == 8
    assert build["lock_pin_inserted_frames"] == {
        "stowed_and_nested": [1, 241],
        "fully_deployed": [121],
        "withdrawn_during_motion": [61, 181],
    }


def test_cable_kinematic_law_is_explicitly_distinct_from_old_sequential_profile():
    kinematics = read(KINEMATICS)
    comparison = kinematics["target_motion"]["motion_profile_comparison"]
    assert comparison["profiles_are_equivalent"] is False
    assert "simultaneous" in comparison["cable_reeving_profile"]
    assert "sequential" in comparison["existing_v2_profile"]
    assert kinematics["screen_results"]["both_paths_impose_same_3_to_1_absolute_kinematic_ratio"] is True
    assert kinematics["screen_results"]["max_extension_cable_length_variation_mm"] == 0.0
    assert kinematics["screen_results"]["max_retraction_cable_length_variation_mm"] == 0.0


def test_vehicle_clearance_screen_passes_with_at_least_2p5mm_proxy_margin():
    data = read(VALIDATION)
    assert data["status"] == "PROXY_CLEARANCE_PASSED_BUT_PROXIMAL_ANCHOR_ACCESS_BLOCKED_STUDY_ONLY"
    assert data["all_checks_passed"] is True
    assert all(data["checks"].values())
    gate = data["architecture_gate"]
    assert gate["proxy_vehicle_clearance_passed"] is True
    assert gate["all_moving_cable_anchor_and_sheave_mounts_accessible_without_slots"] is False
    assert gate["overall_physical_mountability_proven"] is False
    assert data["inventory"]["sampled_frames"] == 21
    assert data["inventory"]["mecanum_drive_meshes"] == 176
    assert data["inventory"]["rail_and_access_cover_meshes"] == 8
    assert data["inventory"]["underbody_proxy_models"] == 25
    assert data["inventory"]["front_left_lock_pin_shafts"] == 8
    assert data["inventory"]["front_left_lock_pin_heads"] == 8
    assert data["drive_aabb_collision_pair_count"] == 0
    assert data["rail_aabb_collision_pair_count"] == 0
    assert data["underbody_collision_pair_count"] == 0
    assert data["minimum_drive_aabb_gap_mm"] >= 2.5
    assert data["minimum_rail_aabb_gap_mm"] >= 2.5
    assert data["minimum_underbody_sampled_or_proxy_gap_mm"] >= 2.5
    assert data["cable_lock_pin_collision_pairs"] == []


def test_lock_pins_reengage_at_both_stops_and_stay_clear_of_cables():
    data = read(VALIDATION)
    states = data["lock_pin_state_checks"]
    assert len(states) == 40
    assert all(row["passed"] for row in states)
    inserted = [row for row in states if row["inserted"]]
    assert len(inserted) == 12
    by_frame = {frame: sum(row["inserted"] for row in states if row["frame"] == frame)
                for frame in (1, 61, 121, 181, 241)}
    assert by_frame == {1: 4, 61: 0, 121: 4, 181: 0, 241: 4}
    assert data["cable_lock_pin_collision_pairs"] == []


def test_vertical_offset_sweep_selected_the_first_margin_passing_offset():
    sweep = read(VERTICAL_SWEEP)
    assert sweep["tested_vertical_offsets_mm"] == list(range(-12, 13, 2))
    assert sweep["first_offset_with_2p5mm_margin"] == -12
    best = next(row for row in sweep["results"] if row["vertical_offset_mm"] == -12)
    assert best["underbody_collision_pairs"] == 0
    assert best["minimum_underbody_sampled_or_proxy_gap_mm"] >= 2.5
    assert sweep["results"][0]["vertical_offset_mm"] == -12
    assert sweep["results"][0]["passes_2p5mm_geometric_margin_screen"] is True
    minus_two = next(row for row in sweep["results"] if row["vertical_offset_mm"] == -2)
    assert minus_two["minimum_underbody_sampled_or_proxy_gap_mm"] < 2.5
    plus_two = next(row for row in sweep["results"] if row["vertical_offset_mm"] == 2)
    assert plus_two["underbody_collision_pairs"] > 0


def test_no_cable_or_actuator_manufacturing_release_is_authorized():
    build = read(BUILD)
    data = read(VALIDATION)
    assert all(value is False for value in build["authorizations"].values())
    assert all(value is False for value in data["authorizations"].values())
    limits = " ".join(data["limitations"]).lower()
    assert "preload" in limits
    assert "stage-1 actuator" in limits
    assert "anchoring" in limits or "anchor" in limits

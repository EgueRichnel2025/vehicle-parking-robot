import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1_validation.json"
VERTICAL = ROOT / "simulation/results/compact_v2_dual_actuator_sidecar_vertical_offset_sweep_v1.json"
LATERAL = ROOT / "simulation/results/compact_v2_dual_actuator_sidecar_lateral_spread_sweep_v1.json"
AXIAL = ROOT / "simulation/results/compact_v2_dual_actuator_sidecar_axial_offset_sweep_v1.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_integrated_scene_reuses_real_front_left_rotor_datum():
    build = read(BUILD)
    assert SCENE.is_file()
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == build["output_scene_sha256"]
    assert build["module"] == "Front_-1_-1"
    assert build["imported_object_count"] == 16
    datum = build["root_beam_datum"]
    assert abs(datum["root_start_world_mm"][0] + 1156.0) < 0.1
    assert abs(datum["root_start_world_mm"][1] + 133.0) < 0.1
    assert abs(datum["root_start_world_mm"][2] - 147.5) < 0.1


def test_sidecar_clears_drive_and_rail_proxies_but_fails_underbody_screen():
    report = read(VALIDATION)
    assert report["status"] == "FRONT_LEFT_SIDECAR_REQUIRES_REPACKAGING"
    assert report["all_checks_passed"] is False
    assert report["checks"]["no_sidecar_aabb_overlap_with_mecanum_drive_proxies"] is True
    assert report["checks"]["no_sidecar_aabb_overlap_with_rails_or_access_covers"] is True
    assert report["checks"]["no_sidecar_collision_with_underbody_proxy_screen"] is False
    assert report["drive_aabb_collision_pair_count"] == 0
    assert report["rail_aabb_collision_pair_count"] == 0
    assert report["underbody_collision_pair_count"] == 98
    assert report["minimum_underbody_sampled_or_proxy_gap_mm"] < -12.8
    assert report["worst_underbody_pair"]["obstacle"] == "exhaust_front_pipe"


def test_stage_motion_schedule_is_preserved_in_vehicle_frame():
    report = read(VALIDATION)
    assert len(report["key_pose_checks"]) == 5
    assert all(row["passed"] for row in report["key_pose_checks"])
    fully_extended = next(row for row in report["key_pose_checks"] if row["frame"] == 121)
    assert abs(fully_extended["stage2_relative_to_stage1_mm"] + 192.0) < 0.05


def test_vertical_repositioning_does_not_find_clearance():
    data = read(VERTICAL)
    assert len(data["results"]) == 13
    assert data["tested_vertical_offsets_mm"] == list(range(0, 61, 5))
    assert data["first_zero_proxy_collision_offset_mm"] is None
    assert all(row["underbody_collision_pairs"] > 0 for row in data["results"])
    assert all(row["passes_geometric_screen"] is False for row in data["results"])


def test_lateral_spread_repositioning_does_not_find_clearance():
    data = read(LATERAL)
    assert len(data["results"]) == 13
    assert data["tested_outward_spread_per_side_mm"] == list(range(0, 61, 5))
    assert data["first_zero_proxy_collision_spread_mm"] is None
    best_count = min(row["underbody_collision_pairs"] for row in data["results"])
    assert best_count == 29
    best = next(row for row in data["results"] if row["underbody_collision_pairs"] == best_count)
    assert best["total_sidecar_width_mm"] == 190.0
    assert best["passes_geometric_screen"] is False


def test_axial_repositioning_does_not_find_clearance():
    data = read(AXIAL)
    assert len(data["results"]) == 21
    assert data["tested_axial_offsets_mm"] == list(range(-100, 101, 10))
    assert data["first_zero_proxy_collision_offset_mm"] is None
    best_count = min(row["underbody_collision_pairs"] for row in data["results"])
    assert best_count == 28
    best = next(row for row in data["results"] if row["underbody_collision_pairs"] == best_count)
    assert best["axial_offset_mm"] == -50
    assert best["passes_geometric_screen"] is False


def test_all_offset_studies_retain_conservative_release_state():
    build = read(BUILD)
    assert all(value is False for value in build["authorizations"].values())
    for path in (VERTICAL, LATERAL, AXIAL):
        data = read(path)
        assert data["results"]
        assert not any(row["passes_geometric_screen"] for row in data["results"])

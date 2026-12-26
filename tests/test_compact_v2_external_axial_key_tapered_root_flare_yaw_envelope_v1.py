import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json"
REPORT = ROOT / "cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1.json"


def read():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_yaw_report_is_tied_to_the_saved_sharp_flare_scene():
    report = read()
    scene_hash = hashlib.sha256(SCENE.read_bytes()).hexdigest()
    builder = json.loads(BUILD.read_text(encoding="utf-8"))
    assert scene_hash == builder["output_scene_sha256"]
    assert scene_hash == report["scene_sha256"]


def test_all_sixteen_clamp_parts_are_checked_against_fourteen_vehicle_proxies():
    report = read()
    assert report["clamp_component_count"] == 16
    assert report["vehicle_proxy_count"] == 14
    assert len(report["vehicle_proxy_names"]) == 14
    assert report["pairs_per_angle"] == 224
    assert report["total_pairs_screened"] == 20_384


def test_yaw_scenario_has_ninety_one_ordered_integer_degree_samples():
    report = read()
    scenario = report["yaw_scenario"]
    assert scenario["offset_range_deg"] == [0, 90]
    assert scenario["offset_increment_deg"] == 1
    assert scenario["sample_count"] == 91
    world_range = scenario["resulting_rotor_world_yaw_range_deg"]
    assert math.isclose(world_range[0], -90.0, abs_tol=1e-5)
    assert math.isclose(world_range[1], 0.0, abs_tol=1e-5)
    assert math.isclose(report["saved_rotor_yaw_deg"], -90.0, abs_tol=1e-5)
    assert [row["yaw_offset_deg"] for row in report["angle_summary"]] == list(range(91))
    assert all(row["pairs_screened"] == 224 for row in report["angle_summary"])


def test_no_selected_proxy_overlap_is_reported_in_the_sampled_yaw_scenario():
    report = read()
    assert report["total_aabb_candidates"] == 0
    assert report["total_exact_tests"] == 0
    assert report["exact_collision_count"] == 0
    assert report["exact_collisions"] == []
    assert all(row["aabb_candidates"] == 0 for row in report["angle_summary"])
    assert all(row["exact_collisions"] == 0 for row in report["angle_summary"])
    assert report["selected_proxy_sampled_angles_collision_free"] is True
    assert math.isclose(report["global_minimum_positive_aabb_distance_mm"], 75.644446, abs_tol=1e-6)


def test_integrity_pass_does_not_authorize_continuous_or_physical_clearance():
    report = read()
    assert report["all_integrity_checks_passed"] is True
    assert all(report["integrity_checks"].values())
    authorizations = report["authorizations"]
    assert authorizations["selected_proxy_integer_degree_sweep_completed"] is True
    assert authorizations["selected_proxy_sampled_angles_collision_free"] is True
    assert authorizations["root_clamp_operating_yaw_range_established"] is False
    assert authorizations["continuous_yaw_clearance_verified"] is False
    assert authorizations["complete_vehicle_clearance_verified"] is False
    assert authorizations["dynamic_suspension_clearance_verified"] is False
    assert authorizations["loaded_deflection_verified"] is False
    assert authorizations["structural_release"] is False
    assert authorizations["vehicle_lifting_authorized"] is False
    assert any("not a verified operating range" in item for item in report["limitations"])

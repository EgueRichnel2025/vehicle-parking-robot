"""Tests for the raised-pivot integration of the nine-lobe Mecanum clamp-cap candidate."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1_validation.json"
LEGACY_REPORT = ROOT / "simulation/results/compact_v2_mecanum_nine_lobe_clamp_cap_candidate_v1_validation.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def legacy_report():
    return json.loads(LEGACY_REPORT.read_text(encoding="utf-8"))


def test_sixteen_caps_and_monoblocks_are_revalidated_after_reopen():
    data = report()
    assert data["counts"]["caps"] == 16
    assert data["counts"]["monoblocks"] == 16
    assert data["checks"]["cap_and_monoblock_counts_pass"]


def test_every_cap_is_watertight_single_component_and_positive_volume():
    data = report()
    assert data["topology"]["all_caps_watertight"]
    assert data["topology"]["all_caps_single_connected_component"]
    assert data["topology"]["minimum_signed_volume_mm3"] > 0
    assert all(row["topology"]["watertight"] for row in data["caps"])
    assert all(row["topology"]["connected_components"] == 1 for row in data["caps"])
    assert all(row["topology"]["boundary_edges"] == 0 for row in data["caps"])
    assert all(row["topology"]["nonmanifold_edges"] == 0 for row in data["caps"])


def test_all_144_clearance_holes_are_open_and_have_wall_samples():
    counts = report()["counts"]
    assert counts["cap_holes_checked"] == 144
    assert counts["cap_hole_centres_clear"] == 144
    assert counts["cap_hole_wall_rays_hit"] == 144
    for cap in report()["caps"]:
        assert len(cap["hole_checks"]) == 9
        assert all(row["centre_ray_clear"] for row in cap["hole_checks"])
        assert all(row["wall_sample_at_1_75mm_hits"] for row in cap["hole_checks"])


def test_cap_to_monoblock_contact_planes_are_coincident():
    data = report()
    assert data["interfaces"]["maximum_cap_to_monoblock_contact_plane_deviation_mm"] <= 1e-5
    assert data["checks"]["cap_to_monoblock_contact_plane_pass"]


def test_cap_thickness_remains_1_25_mm():
    data = report()
    assert abs(data["interfaces"]["minimum_cap_thickness_mm"] - 1.25) < 1e-5
    assert abs(data["interfaces"]["maximum_cap_thickness_mm"] - 1.25) < 1e-5


def test_radial_and_axial_package_margins_are_preserved():
    data = report()
    package = data["packaging"]
    assert package["maximum_radial_extent_mm"] < package["tread_radius_mm"]
    assert package["radial_clearance_to_tread_mm"] > 13.8
    assert package["resulting_maximum_axial_width_mm"] < package["axial_package_limit_mm"]
    assert 0.75 < package["remaining_axial_margin_mm"] < 0.77


def test_raised_pivot_arm_collection_has_complete_animated_inventory():
    counts = report()["counts"]
    assert counts["raised_arm_meshes"] == 32
    assert counts["raised_pivot_datums"] == 8
    assert counts["animated_raised_path_objects"] == 40
    assert counts["legacy_hidden_arm_meshes"] == 24


def test_legacy_low_pivot_arm_references_are_explicitly_excluded():
    data = report()
    assert data["dynamic_arm_sweep"]["legacy_low_pivot_collection_excluded"]
    assert data["counts"]["legacy_hidden_arm_meshes"] == 24
    assert data["dynamic_arm_sweep"]["frame_range"] == [1, 181]


def test_static_cap_collision_screen_has_no_surface_intersections():
    data = report()
    collision = data["static_collision_screen"]
    assert collision["aabb_candidate_pairs"] >= 0
    assert collision["surface_intersection_object_pairs"] == 0
    assert collision["collisions"] == []
    assert data["checks"]["static_cap_collision_pass"]


def test_raised_arm_sweep_covers_all_181_frames_without_aabb_conflicts():
    data = report()
    sweep = data["dynamic_arm_sweep"]
    assert sweep["frame_range"] == [1, 181]
    assert sweep["swept_aabb_candidate_pairs"] == 0
    assert sweep["frames_with_candidate_pairs"] == 0
    assert sweep["per_frame_candidates"] == []
    assert data["checks"]["raised_pivot_arm_181_frame_sweep_pass"]


def test_minimum_raised_arm_to_mecanum_aabb_clearance_is_above_six_mm():
    data = report()
    assert data["dynamic_arm_sweep"]["minimum_aabb_clearance_to_mecanum_mm"] > 6.0
    pair = data["dynamic_arm_sweep"]["minimum_clearance_pair"]
    assert pair["frame"] == 33
    assert pair["aabb_clearance_mm"] > 6.0


def test_legacy_low_pivot_scene_is_preserved_as_a_blocked_comparison():
    legacy = legacy_report()
    assert legacy["status"] == "NINE_LOBE_CLAMP_CAP_REQUIRES_GEOMETRY_REVIEW"
    assert legacy["collision_screen"]["intersection_object_pairs"] == 16
    assert len(legacy["collision_screen"]["collisions"]) == 16


def test_raised_path_clears_the_collision_that_blocked_the_legacy_scene():
    assert legacy_report()["collision_screen"]["intersection_object_pairs"] > 0
    assert report()["dynamic_arm_sweep"]["swept_aabb_candidate_pairs"] == 0
    assert report()["static_collision_screen"]["surface_intersection_object_pairs"] == 0


def test_documented_release_gates_remain_false():
    assert report()["authorizations"] == {
        "raised_pivot_mechanism_selected": False,
        "fastener_selected": False,
        "cap_stiffness_validated": False,
        "joint_capacity_validated": False,
        "loaded_motion_authorized": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_report_status_is_geometry_only_not_structural_release():
    data = report()
    assert data["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_RAISED_PIVOT_CAP_INTEGRATION_GEOMETRY_ONLY"
    assert "AABB" in data["dynamic_arm_sweep"]["method"]
    assert "not a tolerance stack" in " ".join(data["limitations"])

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "cad/reports/robot/compact_v2_mecanum_pivot_elevator_guide_study_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_mecanum_pivot_elevator_guide_study_v1_validation.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_pivot_elevator_guide_study_v1.blend"
RENDER = ROOT / "assets/renders/compact_v2_mecanum_pivot_elevator_guide_study_v1/guided_pivot_elevator_module.png"


def build_report():
    return json.loads(BUILD.read_text(encoding="utf-8"))


def validation_report():
    return json.loads(VALIDATION.read_text(encoding="utf-8"))


def test_guided_elevator_is_a_separate_reopened_scene_with_matching_hashes():
    data = build_report()
    assert data["case"] == "compact_v2_mecanum_pivot_elevator_guide_study_v1"
    assert data["status"] == "TWIN_GUIDE_CARRIAGE_GEOMETRY_BUILT_PENDING_INDEPENDENT_REOPEN_VALIDATION"
    assert SCENE.is_file() and RENDER.is_file()
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == data["output_scene_sha256"]
    assert hashlib.sha256((ROOT / data["source_scene"]).read_bytes()).hexdigest() == data["source_scene_sha256"]
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == validation_report()["source_scene_sha256"]


def test_eight_pivot_modules_have_twin_guides_and_47mm_stroke():
    data = build_report()
    assert data["system"]["pivot_modules"] == 8
    assert data["system"]["fixed_base_plates"] == 8
    assert data["system"]["internal_anchor_plates"] == 8
    assert data["system"]["guide_rods"] == 16
    assert data["system"]["lead_screws"] == 8
    assert data["system"]["travel_stop_collars"] == 32
    assert data["system"]["moving_yokes"] == 8
    dims = data["design_scenario"]
    assert dims["pivot_lift_stroke_mm"] == 47.0
    assert dims["internal_anchor_plate_centre_z_mm"] == 60.0
    assert dims["fixed_base_plate_centre_z_mm"] == 68.0
    assert dims["guide_rod_diameter_mm"] == 12.0
    assert dims["guide_rod_spacing_mm"] == 68.0
    assert dims["guide_rod_z_range_mm"] == [58.0, 139.0]
    assert dims["lead_screw_z_range_mm"] == [58.0, 139.0]
    assert dims["yoke_bore_diameter_mm"] == 12.6
    assert dims["nominal_guide_radial_clearance_mm"] == 0.3


def test_reopened_validation_passes_all_328_boolean_interfaces_and_mesh_topology():
    data = validation_report()
    assert data["status"] == "REOPENED_GUIDED_ELEVATOR_GEOMETRY_SCREEN_PASSED_STUDY_ONLY"
    assert data["all_checks_passed"] is True
    assert all(data["checks"].values())
    assert data["inventory"]["sampled_frames"] == 181
    assert len(data["exact_interface_pairs"]) == 328
    assert data["boolean_volume_numerical_tolerance_mm3"] == 0.01
    assert all(pair["clear"] for pair in data["exact_interface_pairs"])
    assert data["checks"]["all_84_rail_and_elevator_meshes_closed_manifold_single_component"] is True
    assert data["checks"]["all_48_upper_and_lower_travel_stop_contacts_are_tangent_within_boolean_tolerance"] is True


def test_all_181_frames_remain_clear_of_wheels_and_underbody_proxy_envelopes():
    summary = validation_report()["dynamic_summary"]
    assert summary["yoke_drive_aabb_pairs_all_frames"] == 0
    assert summary["yoke_underbody_aabb_pairs_all_frames"] == 0
    assert summary["fixed_support_drive_aabb_pairs"] == 0
    assert summary["fixed_support_underbody_aabb_pairs"] == 0
    assert summary["minimum_yoke_drive_aabb_gap_mm"] >= 3.8
    assert summary["minimum_yoke_underbody_aabb_gap_mm"] >= 18.0
    assert summary["minimum_fixed_support_drive_aabb_gap_mm"] >= 1.99
    assert summary["minimum_fixed_support_underbody_aabb_gap_mm"] >= 16.0


def test_elevator_remains_a_study_not_an_authorized_load_bearing_mechanism():
    build = build_report()
    validation = validation_report()
    assert all(value is False for value in build["authorizations"].values())
    assert all(value is False for value in validation["authorizations"].values())
    limitations = " ".join(build["limitations"] + validation["limitations"]).lower()
    assert "lead screw" in limitations
    assert "bearing" in limitations
    assert "positive" in limitations
    assert "fea" in limitations
    assert RENDER.stat().st_size > 10000

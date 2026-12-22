import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD_REPORT = ROOT / "cad/reports/robot/front_arm_v5_y100_transverse_carriage_concept_v1.json"
VALIDATION_REPORT = ROOT / "cad/reports/robot/front_arm_v5_y100_transverse_carriage_concept_v1_validation.json"


def build():
    return json.loads(BUILD_REPORT.read_text(encoding="utf-8"))


def validation():
    return json.loads(VALIDATION_REPORT.read_text(encoding="utf-8"))


def test_y100_layout_is_transverse_and_inside_nominal_body_envelope():
    report = build()
    layout = report["layout"]
    assert layout["axis"] == "transverse Y"
    assert layout["rail_center_spacing_mm"] == 100.0
    assert layout["rail_centers_xy_mm"] == [[-1099.0, -170.0], [-1099.0, -70.0]]
    assert layout["rail_z_span_mm"] == [56.0, 140.0]
    for block in layout["guide_blocks"]["objects"]:
        y = block["bounds_mm"][1]
        assert y[0] >= -192.0
        assert y[1] <= 192.0


def test_foot_adapters_bridge_eight_mm_and_cover_rail_footprints():
    report = build()
    host = report["layout"]["host_geometry"]
    assert host["foot_transition_height_mm"] == 8.0
    assert host["physical_crossmember_section_verified"] is False
    for pad in report["layout"]["pad_support_projection"]:
        assert pad["crossmember_projected_overlap_fraction"] > 0.999
        assert abs(pad["nominal_bottom_contact_gap_mm"]) < 0.001
        assert pad["rail_footprint_contained_in_pad_xy"] is True


def test_yoke_has_two_rail_windows_and_central_drive_passage():
    report = build()
    yoke = report["layout"]["moving_yoke"]
    assert yoke["dimensions_mm"] == [52.0, 128.0, 8.0]
    assert yoke["rail_windows_mm"] == [21.5, 21.5]
    assert yoke["central_screw_bore_diameter_mm"] == 6.6
    assert yoke["status"] == "not sized for stiffness, strength or fatigue"


def test_pivot_stanchions_keep_nominal_clearance_to_the_boss():
    report = build()
    joint = report["layout"]["pivot_connection"]
    assert joint["contact_surface_each_mm2"] == 72.0
    assert joint["clearance_screen"]["stanchions_do_not_overlap_boss_aabb"] is True
    assert abs(joint["clearance_screen"]["stanchion_A_to_boss_x_mm"] - 1.0) < 0.01
    assert abs(joint["clearance_screen"]["stanchion_A_to_boss_y_mm"] - 2.0) < 0.01
    assert abs(joint["clearance_screen"]["stanchion_B_to_boss_y_mm"] - 2.0) < 0.01


def test_builder_sweep_covers_all_412_states_without_intersections():
    sweep = build()["motion_sweep"]
    assert sweep["expected_states"] == 412
    assert sweep["checked_states"] == 412
    assert sweep["all_expected_states_checked"] is True
    assert sweep["collision_free_all_sampled_states"] is True
    assert sweep["static_intersections"] == 0
    assert sweep["moving_boom_intersections"] == 0


def test_independent_reopened_scene_validator_passes_topology_and_sweep():
    report = validation()
    assert report["status"] == "INDEPENDENT_REOPEN_AND_412_STATE_SCREEN_PASSED"
    assert report["source_sha256_matches_build_report"] is True
    assert report["required_objects_present"] is True
    assert report["mobile_mesh_count"] == 7
    assert report["all_mobile_meshes_closed_connected"] is True
    assert all(x["closed_connected"] for x in report["mobile_mesh_topology"].values())
    sweep = report["motion_sweep"]
    assert sweep["all_expected_states_checked"] is True
    assert sweep["states"] == 412
    assert sweep["static_intersections"] == 0
    assert sweep["moving_boom_intersections"] == 0


def test_lock_and_fall_protection_zones_are_only_datum_markers():
    zones = build()["layout"]["lock_zones"]
    assert len(zones["service_lock_markers"]) == 2
    assert len(zones["full_stroke_fall_catch_markers"]) == 2
    assert zones["markers_are_geometry_only"] is True
    assert zones["hardware_selected"] is False
    assert zones["continuous_full_stroke_mechanism_defined"] is False


def test_no_engineering_or_vehicle_lifting_authority_is_granted():
    report = build()
    assert report["source_scene_modified"] is False
    assert all(value is False for value in report["authorization"].values())
    independent = validation()
    assert all(value is False for value in independent["authorization"].values())

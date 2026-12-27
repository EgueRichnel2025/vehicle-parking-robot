import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "simulation/results"


def load(name: str) -> dict:
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def test_integrated_scene_contains_correct_rebored_rollers_and_axle_pins() -> None:
    dims = load("compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1.json")["dimensions"]
    assert dims["rollers"] == 72
    assert dims["replacement_axle_pins"] == 72
    assert abs(dims["roller_bore_diameter_mm"] - 8.088530451232796) < 1e-9
    assert abs(dims["roller_pin_diameter_mm"] - 7.888530451232796) < 1e-9
    assert abs(dims["rebuilt_roller_axis_length_min_mm"] - 25.993245276417486) < 1e-6
    assert abs(dims["rebuilt_roller_axis_length_max_mm"] - 25.993245276417486) < 1e-6


def test_integrated_scene_uses_compact_variant_not_default_builder_length() -> None:
    dims = load("compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1.json")["dimensions"]
    assert abs(dims["base_builder_default_roller_axis_length_before_variant_override_mm"] - 50.74198261794666) < 1e-6
    assert dims["roller_axis_length_in_support_scenario_mm"] == 25.993245276417486


def test_integrated_scene_contains_all_144_plane_clipped_supports() -> None:
    dims = load("compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1.json")["dimensions"]
    assert dims["standoffs"] == 144
    assert dims["cartridges"] == 144
    assert dims["clipped_end_plane_geometry_passes"] is True
    assert dims["maximum_clipped_end_plane_deviation_mm"] <= 1e-5
    assert dims["maximum_protrusion_through_sideplate_inner_plane_mm"] <= 1e-5


def test_integrated_standoffs_clear_rebuilt_rollers_and_hubs() -> None:
    screen = load("compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1.json")["collision_screen"]
    assert screen["roller_screen"]["intersecting_object_pairs"] == 0
    assert screen["hub_screen"]["intersecting_object_pairs"] == 0


def test_replacement_pins_clear_rebuilt_rollers_and_cartridges() -> None:
    screen = load("compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1.json")["collision_screen"]
    assert screen["replacement_pin_to_rebuilt_roller"]["intersecting_object_pairs"] == 0
    assert screen["replacement_pin_to_cartridge"]["intersecting_object_pairs"] == 0
    assert screen["standoff_to_replacement_pin"]["intersecting_object_pairs"] == 0


def test_integrated_interfaces_cover_all_supports() -> None:
    screen = load("compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1.json")["collision_screen"]
    assert screen["cartridge_interface_screen"]["surface_contact_pairs"] == 144
    assert screen["sideplate_interface_screen"]["surface_contact_pairs"] == 144


def test_integrated_candidate_keeps_tight_geometry_warnings() -> None:
    dims = load("compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1.json")["dimensions"]
    assert 0.25 < dims["minimum_standoff_end_outer_edge_clearance_to_sideplate_mm"] < 0.27
    assert 0.28 < dims["minimum_clipped_end_radial_wall_mm"] < 0.30
    assert dims["end_outer_edge_margin_passes_prior_3mm_reference"] is False


def test_independent_reopen_validation_passes_complete_integrated_geometry() -> None:
    report = load("compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1_validation.json")
    assert report["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTEGRATED_REBORED_GEOMETRY_ONLY"
    assert report["counts"]["rollers"] == 72
    assert report["counts"]["replacement_axle_pins"] == 72
    assert report["counts"]["standoffs"] == 144
    assert report["layout_coverage"]["standoffs_complete"] is True
    assert report["layout_coverage"]["axle_pins_complete"] is True
    assert report["property_failures"] == []
    assert report["plane_clip_failures"] == []
    assert report["rebuilt_roller_properties"]["axis_length_min_mm"] == 25.993245276417486


def test_integrated_support_remains_not_released_and_retention_is_undefined() -> None:
    report = json.loads((RESULTS / "compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1_validation.json").read_text(encoding="utf-8"))
    assert all(v is False for v in report["authorizations"].values())
    assert report["authorizations"]["carrier_load_path_validated"] is False

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "simulation/results"


def load(name: str) -> dict:
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def test_integrated_external_spider_component_counts() -> None:
    geometry = load("compact_v2_mecanum_integrated_external_spider_candidate_v1.json")["geometry"]
    assert geometry["hub_rings"] == 16
    assert geometry["radial_arms"] == 144
    assert geometry["elliptical_support_pads"] == 144
    assert geometry["reinforcement_components"] == 304


def test_external_spider_uses_corrected_pad_size_and_compact_roller_geometry() -> None:
    geometry = load("compact_v2_mecanum_integrated_external_spider_candidate_v1.json")["geometry"]
    assert geometry["support_pad_radial_semiminor_mm"] == 4.5
    assert geometry["integrated_roller_axis_length_mm"] == 25.993245276417486
    assert abs(geometry["integrated_roller_bore_diameter_mm"] - 8.088530451232796) < 1e-9


def test_external_spider_fits_tread_envelope() -> None:
    geometry = load("compact_v2_mecanum_integrated_external_spider_candidate_v1.json")["geometry"]
    assert geometry["reinforcement_outer_envelope_passes"] is True
    assert geometry["actual_reinforcement_radial_overshoot_beyond_tread_envelope_mm"] == 0.0
    assert 0.2 < geometry["radial_clearance_to_tread_envelope_mm"] < 0.5


def test_external_spider_fits_axial_package() -> None:
    geometry = load("compact_v2_mecanum_integrated_external_spider_candidate_v1.json")["geometry"]
    assert geometry["total_axial_wheel_width_mm"] < geometry["axial_packaging_limit_mm"]
    assert 3.0 < geometry["remaining_axial_margin_mm"] < 3.5


def test_builder_detects_no_reinforcement_or_pin_intersections() -> None:
    screen = load("compact_v2_mecanum_integrated_external_spider_candidate_v1.json")["collision_screen"]
    assert screen["reinforcement_to_existing_mecanum_components"]["surface_intersection_object_pairs"] == 0
    assert screen["replacement_pin_to_rebored_roller"]["surface_intersection_object_pairs"] == 0


def test_independent_reopen_validation_checks_pad_alignment_and_outer_clearance() -> None:
    report = load("compact_v2_mecanum_integrated_external_spider_candidate_v1_validation.json")
    assert report["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTEGRATED_EXTERNAL_SPIDER_GEOMETRY_ONLY"
    assert report["counts"]["reinforcement"] == 304
    assert report["geometry"]["maximum_support_pad_centre_xz_deviation_mm"] <= 1e-4
    assert report["geometry"]["maximum_support_pad_contact_plane_deviation_mm"] <= 1e-5
    assert report["geometry"]["tread_envelope_passes"] is True
    assert report["geometry"]["axial_package_passes"] is True
    assert report["property_failures"] == []


def test_independent_reopen_validation_finds_no_obstacle_collisions() -> None:
    screen = load("compact_v2_mecanum_integrated_external_spider_candidate_v1_validation.json")["collision_screen"]
    assert screen["reinforcement_to_rollers_hubs_cartridges_standoffs_and_pins"]["surface_intersection_object_pairs"] == 0
    assert screen["replacement_pin_to_roller"]["surface_intersection_object_pairs"] == 0
    assert screen["integrated_standoff_to_roller"]["surface_intersection_object_pairs"] == 0


def test_external_spider_remains_geometry_only_and_not_released() -> None:
    report = load("compact_v2_mecanum_integrated_external_spider_candidate_v1_validation.json")
    assert all(value is False for value in report["authorizations"].values())
    assert report["authorizations"]["carrier_load_path_validated"] is False

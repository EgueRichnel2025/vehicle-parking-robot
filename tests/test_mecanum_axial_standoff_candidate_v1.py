import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "simulation/results"


def load(name: str) -> dict:
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def test_builder_report_has_144_standoffs_for_eight_wheels() -> None:
    report = load("compact_v2_mecanum_axial_standoff_candidate_v1.json")
    dims = report["dimensions"]
    assert dims["wheel_assemblies"] == 8
    assert dims["rollers"] == 72
    assert dims["cartridges"] == 144
    assert dims["standoffs"] == 144


def test_tapered_standoff_dimensions_match_cartridge_and_plate_interfaces() -> None:
    dims = load("compact_v2_mecanum_axial_standoff_candidate_v1.json")["dimensions"]
    assert dims["standoff_start_outer_diameter_mm"] == 12.0
    assert dims["standoff_end_outer_diameter_mm"] == 10.0
    assert abs(dims["standoff_bore_diameter_mm"] - 8.088530451232796) < 1e-9
    assert abs(dims["standoff_axial_length_min_mm"] - 6.491166341582547) < 1e-6
    assert abs(dims["standoff_axial_length_max_mm"] - 6.491166341582547) < 1e-6


def test_builder_reports_no_standoff_intersections_with_rollers_or_hubs() -> None:
    screen = load("compact_v2_mecanum_axial_standoff_candidate_v1.json")["collision_screen"]
    assert screen["roller_screen"]["intersecting_object_pairs"] == 0
    assert screen["hub_screen"]["intersecting_object_pairs"] == 0
    assert screen["sideplate_interface_screen"]["surface_contact_pairs"] == 144


def test_plate_edge_margin_is_positive_but_below_prior_three_mm_reference() -> None:
    dims = load("compact_v2_mecanum_axial_standoff_candidate_v1.json")["dimensions"]
    assert 0.25 < dims["minimum_standoff_end_outer_edge_clearance_to_sideplate_mm"] < 0.35
    assert dims["minimum_standoff_end_outer_edge_clearance_to_sideplate_mm"] < 3.0
    assert dims["end_outer_edge_margin_passes_prior_3mm_reference"] is False


def test_tread_envelope_clearance_remains_positive() -> None:
    dims = load("compact_v2_mecanum_axial_standoff_candidate_v1.json")["dimensions"]
    assert 0.7 < dims["nominal_standoff_end_outer_clearance_to_tread_envelope_mm"] < 0.9


def test_independent_reopen_validation_covers_all_supports() -> None:
    report = load("compact_v2_mecanum_axial_standoff_candidate_v1_validation.json")
    assert report["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_GEOMETRY_ONLY_PLATE_EDGE_MARGIN_TIGHT"
    assert report["counts"]["standoffs"] == 144
    assert report["layout_coverage"]["complete"] is True
    assert report["property_failures"] == []


def test_independent_reopen_validation_finds_no_roller_hub_or_post_collisions() -> None:
    screen = load("compact_v2_mecanum_axial_standoff_candidate_v1_validation.json")["collision_screen"]
    assert screen["standoff_to_roller"]["surface_intersection_pairs"] == 0
    assert screen["standoff_to_hub"]["surface_intersection_pairs"] == 0
    assert screen["standoff_to_standoff"]["surface_intersection_pairs"] == 0


def test_sideplate_interface_reaches_all_144_positions() -> None:
    screen = load("compact_v2_mecanum_axial_standoff_candidate_v1_validation.json")["collision_screen"]
    assert screen["standoff_to_sideplate_interface"]["aabb_candidates"] == 144
    assert screen["standoff_to_sideplate_interface"]["surface_intersection_pairs"] == 144


def test_validation_preserves_tight_edge_margin_warning_and_non_release() -> None:
    report = load("compact_v2_mecanum_axial_standoff_candidate_v1_validation.json")
    geometry = report["recomputed_geometry"]
    assert 0.25 < geometry["minimum_outer_edge_margin_mm"] < 0.35
    assert geometry["prior_3mm_geometric_margin_reference_passes"] is False
    authorizations = report["authorizations"]
    assert authorizations["carrier_load_path_validated"] is False
    assert authorizations["structural_release"] is False
    assert authorizations["manufacturing_release_authorized"] is False

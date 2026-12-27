import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "simulation/results"


def load(name: str) -> dict:
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def test_plane_clipped_builder_covers_all_support_positions() -> None:
    dims = load("compact_v2_mecanum_axial_standoff_plane_clipped_candidate_v1.json")["dimensions"]
    assert dims["wheel_assemblies"] == 8
    assert dims["rollers"] == 72
    assert dims["cartridges"] == 144
    assert dims["standoffs"] == 144
    assert dims["standoffs_per_wheel"] == 18


def test_oblique_end_cut_lies_on_the_sideplate_inner_face_plane() -> None:
    dims = load("compact_v2_mecanum_axial_standoff_plane_clipped_candidate_v1.json")["dimensions"]
    assert dims["clipped_end_plane_geometry_passes"] is True
    assert dims["maximum_clipped_end_plane_deviation_mm"] <= 1e-5
    assert dims["maximum_protrusion_through_sideplate_inner_plane_mm"] <= 1e-5


def test_plane_clipped_standoffs_preserve_nominal_interfaces() -> None:
    dims = load("compact_v2_mecanum_axial_standoff_plane_clipped_candidate_v1.json")["dimensions"]
    assert dims["standoff_start_outer_diameter_mm"] == 12.0
    assert dims["standoff_end_outer_diameter_mm"] == 10.0
    assert abs(dims["standoff_bore_diameter_mm"] - 8.088530451232796) < 1e-9
    assert dims["standoff_axial_length_min_mm"] > 0.0
    assert dims["standoff_axial_length_max_mm"] >= dims["standoff_axial_length_min_mm"]


def test_plane_clipped_builder_has_no_roller_or_hub_intersections() -> None:
    screen = load("compact_v2_mecanum_axial_standoff_plane_clipped_candidate_v1.json")["collision_screen"]
    assert screen["roller_screen"]["intersecting_object_pairs"] == 0
    assert screen["hub_screen"]["intersecting_object_pairs"] == 0
    assert screen["sideplate_interface_screen"]["surface_contact_pairs"] == 144


def test_clipped_end_radial_clearances_are_reported_from_mesh_vertices() -> None:
    dims = load("compact_v2_mecanum_axial_standoff_plane_clipped_candidate_v1.json")["dimensions"]
    assert dims["minimum_standoff_end_outer_edge_clearance_to_sideplate_mm"] > -5.0
    assert dims["nominal_standoff_end_outer_clearance_to_tread_envelope_mm"] > -5.0
    assert 0.28 < dims["minimum_clipped_end_radial_wall_mm"] < 0.30


def test_independent_reopen_validation_checks_all_plane_cuts() -> None:
    report = load("compact_v2_mecanum_axial_standoff_plane_clipped_candidate_v1_validation.json")
    assert report["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_PLANE_CLIPPED_GEOMETRY_ONLY"
    assert report["counts"]["standoffs"] == 144
    assert report["layout_coverage"]["complete"] is True
    assert report["property_failures"] == []
    assert report["plane_clip_failures"] == []
    geometry = report["recomputed_geometry"]
    assert geometry["maximum_clipped_end_plane_deviation_mm"] <= 1e-5
    assert geometry["maximum_protrusion_through_sideplate_inner_plane_mm"] <= 1e-5
    assert 0.28 < geometry["minimum_clipped_end_radial_wall_mm"] < 0.30


def test_independent_reopen_validation_finds_no_internal_support_collisions() -> None:
    screen = load("compact_v2_mecanum_axial_standoff_plane_clipped_candidate_v1_validation.json")["collision_screen"]
    assert screen["standoff_to_roller"]["surface_intersection_pairs"] == 0
    assert screen["standoff_to_hub"]["surface_intersection_pairs"] == 0
    assert screen["standoff_to_standoff"]["surface_intersection_pairs"] == 0


def test_plane_clipped_support_remains_not_released() -> None:
    report = load("compact_v2_mecanum_axial_standoff_plane_clipped_candidate_v1_validation.json")
    authorizations = report["authorizations"]
    assert authorizations["carrier_load_path_validated"] is False
    assert authorizations["structural_release"] is False
    assert authorizations["manufacturing_release_authorized"] is False

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "simulation/results/compact_v2_mecanum_standoff_root_integrated_candidate_v1.json"
VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_standoff_root_integrated_candidate_v1_validation.json"


def reports():
    return json.loads(BUILD.read_text(encoding="utf-8")), json.loads(VALIDATION.read_text(encoding="utf-8"))


def test_root_integrated_candidate_covers_all_eight_wheels():
    build, validation = reports()
    assert build["geometry"]["wheel_assemblies"] == 8
    assert build["geometry"]["candidate_root_integrated_sideplates"] == 16
    assert build["geometry"]["root_integrated_standoffs"] == 144
    assert validation["counts"]["candidate_root_integrated_sideplates"] == 16
    assert validation["counts"]["source_standoffs"] == 144


def test_root_profile_preserves_taper_and_constant_root_land():
    build, validation = reports()
    assert build["geometry"]["start_outer_diameter_mm"] == 12.0
    assert abs(build["geometry"]["root_outer_diameter_mm"] - 9.2) < 1e-9
    assert abs(build["geometry"]["bore_diameter_mm"] - 8.088530451232796) < 1e-9
    assert 0.55 < validation["geometry"]["minimum_root_wall_mm"] < 0.56


def test_all_sixteen_boolean_unions_are_closed_single_component_meshes():
    _, validation = reports()
    records = validation["candidate_plate_records"]
    assert len(records) == 16
    assert all(row["topology"]["closed_manifold"] for row in records)
    assert all(row["topology"]["nonmanifold_edges"] == 0 for row in records)
    assert all(row["topology"]["boundary_edges"] == 0 for row in records)
    assert all(row["topology"]["connected_components"] == 1 for row in records)
    assert all(row["root_count"] == 9 for row in records)


def test_nominal_sideplate_outer_radial_package_is_unchanged():
    _, validation = reports()
    records = validation["candidate_plate_records"]
    assert max(abs(row["radial_extent_growth_mm"]) for row in records) <= 1e-4
    assert validation["geometry"]["minimum_root_edge_clearance_mm"] > 0.14


def test_all_144_support_starts_match_their_cartridge_envelopes():
    _, validation = reports()
    rows = validation["support_cartridge_interface_records"]
    assert len(rows) == 144
    assert validation["geometry"]["cartridge_start_rings_within_0p01_mm"] == 144
    assert validation["geometry"]["maximum_cartridge_start_ring_nearest_distance_mm"] < 0.0001


def test_candidate_has_no_detected_roller_or_hub_surface_overlaps():
    _, validation = reports()
    screens = validation["collision_screens"]
    assert screens["candidate_plate_to_roller"]["surface_overlap_object_pairs"] == 0
    assert screens["candidate_plate_to_hub"]["surface_overlap_object_pairs"] == 0


def test_builder_bvh_cartridge_interface_count_is_preserved_as_raw_evidence():
    build, validation = reports()
    assert build["surface_contact_screens"]["candidate_plate_to_cartridge"]["surface_overlap_object_pairs"] == 140
    assert validation["original_builder_bvh_cartridge_surface_overlap_object_pairs"] == 140
    assert "BVH" in validation["cartridge_interface_interpretation"]


def test_source_scene_is_unchanged_and_validation_is_independent_reopen():
    build, validation = reports()
    assert build["source_scene_unchanged"] is True
    assert validation["source_scene_unchanged"] is True
    assert validation["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_GEOMETRY_CONTINUITY_ONLY"


def test_candidate_does_not_authorize_bearing_or_structural_release():
    build, validation = reports()
    for report in (build, validation):
        authorizations = report["authorizations"]
        assert authorizations["bearing_selected"] is False
        assert authorizations["material_selected"] is False
        assert authorizations["structural_release"] is False
        assert authorizations["manufacturing_release_authorized"] is False
        assert authorizations["loaded_operation_authorized"] is False
    assert validation["authorizations"]["carrier_load_path_structurally_validated"] is False

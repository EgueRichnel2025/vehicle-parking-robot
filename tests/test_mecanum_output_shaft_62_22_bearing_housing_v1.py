"""Regression tests for the SKF 62/22 output-shaft housing packaging screen."""
from __future__ import annotations
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1.json"
VALIDATION_PATH = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1_validation.json"
CSV_PATH = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1.csv"
SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend"
INPUT_SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_paired_support_envelope_candidate_v1.blend"


def report() -> dict:
    return json.loads(REPORT_PATH.read_text(encoding="utf-8"))


def validation() -> dict:
    return json.loads(VALIDATION_PATH.read_text(encoding="utf-8"))


def test_report_is_geometry_only_and_not_a_hardware_selection() -> None:
    data = report()
    assert data["status"] == "SKF_62_22_DIMENSIONAL_HOUSING_CANDIDATE_GEOMETRICALLY_SCREENED_BEARING_FIT_AND_RETENTION_OPEN"
    decision = data["decision"]
    for key in ("bearing_selected", "shaft_fit_selected", "housing_fit_selected",
                "outer_race_axial_retention_defined", "inner_race_axial_retention_defined",
                "lubrication_or_sealing_selected", "material_or_process_selected",
                "structural_fea_ready", "structural_release", "manufacturing_release", "loaded_operation"):
        assert decision[key] is False


def test_catalogue_reference_matches_current_skf_62_22_data() -> None:
    catalog = report()["catalog_reference"]
    assert catalog["designation"] == "62/22"
    assert catalog["dimensions_mm"] == {"bore": 22.0, "outside_diameter": 50.0, "width": 14.0}
    assert catalog["manufacturer_dimensional_deviations_mm"]["bore"] == [-0.010, 0.0]
    assert catalog["manufacturer_dimensional_deviations_mm"]["outside_diameter"] == [-0.011, 0.0]
    assert catalog["manufacturer_dimensional_deviations_mm"]["width"] == [-0.12, 0.0]
    assert catalog["basic_dynamic_load_rating_N"] == 14000.0
    assert catalog["basic_static_load_rating_N"] == 7650.0
    assert catalog["reference_speed_open_rpm"] == 30000
    assert catalog["limiting_speed_open_rpm"] == 19000
    assert catalog["limiting_speed_2RS1_rpm"] == 9000
    assert catalog["catalog_ratings_are_not_design_allowables"] is True
    assert catalog["bearing_selected_or_purchase_approved"] is False


def test_eight_shaft_sites_and_four_candidate_rails_are_present() -> None:
    inventory = report()["inventory"]
    assert inventory["output_shafts"] == 8
    assert inventory["candidate_rails"] == 4
    assert inventory["integrated_housing_lands"] == 8
    assert inventory["bearing_envelopes"] == 16
    assert inventory["paired_bearing_sites"] == 8
    assert inventory["superseded_ring_markers_hidden"] == 16


def test_all_four_rails_reopen_as_closed_single_component_solids() -> None:
    rails = report()["rail_geometry"]
    assert len(rails) == 4
    for rail in rails:
        topo = rail["topology"]
        assert topo["closed_manifold"] is True
        assert topo["connected_components"] == 1
        assert topo["nonmanifold_edges"] == 0
        assert topo["boundary_edges"] == 0
        assert topo["signed_world_volume_mm3"] > 0


def test_housing_sleeve_and_seat_dimensions_are_explicit() -> None:
    housing = report()["housing_architecture"]
    assert housing["housing_bore_clearance_envelope_mm"] == 50.1
    assert housing["catalog_bearing_od_mm"] == 50.0
    assert abs(housing["nominal_radial_clearance_envelope_mm"] - 0.05) < 1e-9
    assert housing["housing_land_od_mm"] == 64.0
    assert housing["housing_sleeve_length_mm"] == 40.0
    assert housing["bearing_seat_depth_per_side_mm"] == 14.2
    assert housing["central_bore_diameter_mm"] == 44.0
    assert abs(housing["housing_radial_wall_mm"] - 6.95) < 1e-9


def test_paired_bearing_layout_preserves_central_web_and_support_span() -> None:
    layout = report()["paired_support_layout"]
    assert len(layout["records"]) == 8
    assert abs(layout["minimum_bearing_centerline_span_mm"] - 26.0) < 0.01
    assert abs(layout["maximum_bearing_centerline_span_mm"] - 26.0) < 0.01
    assert abs(layout["central_bore_span_between_bearings_mm"] - 12.0) < 0.01
    assert all(row["bearing_pair_axially_nonoverlapping"] for row in layout["records"])


def test_large_housing_overhang_is_visible_as_an_open_design_risk() -> None:
    housing = report()["housing_architecture"]
    assert 22.9 < housing["housing_sleeve_top_overhang_beyond_proxy_rail_mm"] < 23.1
    assert 5.9 < housing["housing_sleeve_bottom_margin_to_proxy_rail_mm"] < 6.1
    assert any("top overhang" in item.lower() for item in report()["limitations"])


def test_all_sixteen_bearing_envelopes_and_seat_interfaces_are_clear() -> None:
    data = report()
    assert len(data["bearing_envelopes"]) == 16
    assert data["bearing_to_housing_interfaces"]["count"] == 16
    assert data["bearing_to_housing_interfaces"]["all_within_contact_threshold"] is True
    assert all(row["bearing_to_housing_exact_boolean"]["classification"] == "NO_POSITIVE_VOLUME_INTERSECTION"
               for row in data["bearing_to_housing_interfaces"]["records"])
    for bearing in data["bearing_envelopes"]:
        assert bearing["dimensions_mm"] == {"bore": 22.0, "outside_diameter": 50.0, "width": 14.0}
        assert bearing["bearing_selected"] is False
        assert bearing["physical_bearing"] is False


def test_all_eight_shafts_have_strict_clearance_from_housing_rails() -> None:
    screen = report()["shaft_clearance"]
    assert screen["count"] == 8
    assert screen["all_clear"] is True
    assert all(row["classification"] == "NO_POSITIVE_VOLUME_INTERSECTION" for row in screen["records"])


def test_all_reconstructed_sleeves_are_clear_of_adjacent_assembly_meshes() -> None:
    screen = report()["adjacent_mesh_clearance"]
    assert screen["positive_intersections_or_boolean_errors"] == 0
    assert screen["all_adjacent_envelope_checks_clear"] is True
    assert len(screen["sleeve_probes"]) == 8
    assert sum(len(row["adjacent_mesh_checks"]) for row in screen["sleeve_probes"]) == 32


def test_independent_reopen_validation_passed_every_gate() -> None:
    data = validation()
    assert data["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_GEOMETRY_ONLY_BEARING_FIT_AND_RETENTION_OPEN"
    assert data["upstream_input_unchanged"] is True
    assert data["reopened_rails"]["count"] == 4
    assert data["reopened_rails"]["all_closed_single_component_manifold"] is True
    assert data["bearing_envelopes"]["count"] == 16
    assert data["bearing_to_housing_clearance"]["count"] == 16
    assert data["bearing_to_housing_clearance"]["all_clear"] is True
    assert data["reconstructed_full_sleeves"]["count"] == 8
    assert data["reconstructed_full_sleeves"]["adjacent_mesh_checks"] == 32
    assert data["reconstructed_full_sleeves"]["all_clear"] is True
    assert data["shaft_clearance"]["count"] == 8
    assert data["shaft_clearance"]["all_clear"] is True


def test_original_and_intermediate_scenes_remain_unchanged() -> None:
    data = report()
    assert data["source_files"]["input_scene_unchanged"] is True
    assert data["source_files"]["upstream_source_scene_unchanged"] is True
    assert data["candidate_scene"]["input_scene_modified"] is False
    assert INPUT_SCENE_PATH.exists()
    assert SCENE_PATH.exists()
    assert hashlib.sha256(INPUT_SCENE_PATH.read_bytes()).hexdigest() == data["source_files"]["input_scene_sha256_before"]
    assert hashlib.sha256(SCENE_PATH.read_bytes()).hexdigest() == data["candidate_scene"]["sha256"]


def test_csv_has_one_row_per_bearing_position() -> None:
    with CSV_PATH.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 16
    assert all(float(row["bearing_od_mm"]) == 50.0 for row in rows)
    assert all(float(row["housing_bore_mm"]) == 50.1 for row in rows)
    assert all(row["seat_boolean_classification"] == "NO_POSITIVE_VOLUME_INTERSECTION" for row in rows)
    assert all(row["adjacent_clear"] == "True" for row in rows)

"""Regression tests for the SKF 62/22 outer-race face-retainer geometry screen."""
from __future__ import annotations
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1.json"
VALIDATION_PATH = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1_validation.json"
CSV_PATH = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1.csv"
SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_candidate_v1.blend"
INPUT_SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend"


def report() -> dict:
    return json.loads(REPORT_PATH.read_text(encoding="utf-8"))


def validation() -> dict:
    return json.loads(VALIDATION_PATH.read_text(encoding="utf-8"))


def test_screen_is_geometry_only_and_does_not_select_hardware() -> None:
    data = report()
    assert data["status"] == "OUTER_RACE_FACE_RETAINER_ENVELOPE_GEOMETRICALLY_SCREENED_FASTENER_AND_RETENTION_NOT_VALIDATED"
    decision = data["decision"]
    for key in ("outer_race_axial_retention_defined", "inner_race_axial_retention_defined",
                "fastener_selected", "housing_threads_or_pilots_created", "screw_head_and_tool_access_verified",
                "bearing_fit_selected", "bearing_selected", "material_or_process_selected",
                "retention_capacity_verified", "structural_fea_ready", "structural_release",
                "manufacturing_release", "loaded_operation"):
        assert decision[key] is False


def test_sixteen_outer_face_retainer_envelopes_cover_all_bearing_positions() -> None:
    data = report()
    assert data["inventory"] == {"shaft_sites": 8, "bearing_faces": 16, "retainer_envelopes": 16,
                                 "clearance_holes": 64, "closed_single_component_envelopes": 16}
    assert len(data["geometry"]) == 16
    assert {(x["platform"], x["shaft_code"], x["side"]) for x in data["geometry"]} == {
        (p, c, s) for p in ("Front", "Rear") for c in ("8", "18", "13", "23")
        for s in ("INBOARD", "OUTBOARD")}


def test_retainer_plate_envelope_dimensions_and_four_hole_pattern_are_explicit() -> None:
    geometry = report()["face_plate_geometry"]
    assert geometry["outer_diameter_mm"] == 64.0
    assert geometry["inner_opening_diameter_mm"] == 44.0
    assert geometry["thickness_mm"] == 1.2
    assert geometry["clearance_hole_count"] == 4
    assert geometry["clearance_hole_diameter_mm"] == 3.4
    assert geometry["clearance_hole_pitch_circle_diameter_mm"] == 58.0
    assert abs(geometry["nominal_bearing_face_radial_overlap_mm"] - 3.0) < 1e-9
    assert geometry["fastener_standard_or_head_envelope_selected"] is False
    assert geometry["housing_threads_created"] is False
    assert abs(geometry["radial_ligament_to_land_outer_diameter_mm"] - 1.3) < 1e-9
    assert abs(geometry["radial_gap_from_hole_to_nominal_seat_od_mm"] - 2.25) < 1e-9


def test_builder_clearance_screen_separates_boolean_checks_from_near_contacts() -> None:
    clearance = report()["clearance_summary"]
    assert clearance["exact_boolean_checks"] == 16
    assert clearance["aabb_disjoint_checks"] == 64
    assert clearance["aabb_subtolerance_contact_checks"] == 32
    assert clearance["aabb_positive_overlap_epsilon_mm"] == 0.001
    assert clearance["maximum_exact_intersection_residual_mm3"] == 0.0
    assert clearance["all_exact_results_within_residual_ceiling"] is True
    assert clearance["positive_intersections_over_residual_ceiling"] == 0
    assert clearance["boolean_errors"] == 0


def test_every_retainer_is_a_closed_single_component_positive_volume_solid() -> None:
    for row in report()["geometry"]:
        topo = row["topology"]
        assert topo["closed_manifold"] is True
        assert topo["connected_components"] == 1
        assert topo["nonmanifold_edges"] == 0
        assert topo["boundary_edges"] == 0
        assert topo["signed_world_volume_mm3"] > 0
        assert row["dimensions_mm"] == {"od": 64.0, "id": 44.0, "thickness": 1.2}


def test_outer_face_retainer_preserves_face_alignment_and_records_tight_carrier_gap() -> None:
    rows = report()["geometry"]
    assert all(abs(row["placement"]["bearing_outer_face_y_mm"] -
                   (row["world_bbox_mm"]["min"][1] if row["placement"]["outward_direction_y"] > 0
                    else row["world_bbox_mm"]["max"][1])) < 0.001 for row in rows)
    housing = report()["housing_context"]
    assert 0.42 < housing["outboard_face_to_carrier_gap_after_retainer_min_mm"] < 0.44
    assert 3.79 < housing["inboard_face_to_adjacent_envelope_gap_after_retainer_min_mm"] < 3.81
    assert any("less than 0.5 mm" in x for x in report()["limitations"])


def test_two_sided_din472_groove_stack_does_not_fit_40mm_proxy_rail() -> None:
    data = report()["din472_internal_ring_reference"]
    assert data["dimensions"]["nominal_bore_mm"] == 50.0
    assert data["two_bearing_axial_stack_per_side_mm"] == 20.65
    assert abs(data["two_sided_required_axial_stack_mm"] - 41.3) < 1e-9
    assert abs(data["shortfall_vs_40mm_rail_mm"] - 1.3) < 1e-9
    assert data["standard_groove_not_packaged"] is True


def test_thickness_sweep_rejects_two_mm_sample_for_carrier_collision() -> None:
    rows = report()["thickness_sweep"]["results"]
    candidates = [x for x in rows if x["thickness_mm"] == 2.0]
    assert len(candidates) == 2
    assert max(y.get("volume_mm3", 0.0) or 0.0 for x in candidates for y in x["intersections"]) > 100.0
    assert max(y.get("volume_mm3", 0.0) or 0.0 for x in rows if x["thickness_mm"] < 2.0
               for y in x["intersections"]) < 0.05


def test_independent_reopen_validation_passed_geometry_only() -> None:
    data = validation()
    assert data["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_GEOMETRY_ONLY_FASTENER_AND_RETENTION_OPEN"
    assert data["source_hashes"]["input_housing_scene_unchanged"] is True
    assert data["source_hashes"]["retainer_scene_matches_builder_report"] is True
    assert data["retainer_meshes"]["count"] == 16
    assert data["retainer_meshes"]["all_closed_single_component_manifold"] is True
    assert data["retainer_meshes"]["all_face_alignment_errors_within_0_001mm"] is True
    clearance = data["clearance_recheck"]
    assert clearance["exact_boolean_checks"] == 16
    assert clearance["aabb_disjoint_checks"] == 64
    assert clearance["aabb_subtolerance_contact_checks"] == 32
    assert clearance["maximum_exact_intersection_volume_mm3"] == 0.0
    assert clearance["all_clear_within_residual_ceiling"] is True


def test_source_scenes_remain_unchanged_and_derived_scene_hash_matches() -> None:
    data = report()
    validation_data = validation()
    assert data["source_files"]["input_scene_unchanged"] is True
    assert data["candidate_scene"]["input_scene_modified"] is False
    assert hashlib.sha256(INPUT_SCENE_PATH.read_bytes()).hexdigest() == data["source_files"]["input_scene_sha256"]
    assert hashlib.sha256(SCENE_PATH.read_bytes()).hexdigest() == data["candidate_scene"]["sha256"]
    assert validation_data["source_hashes"]["retainer_scene_sha256"] == data["candidate_scene"]["sha256"]


def test_csv_has_one_record_for_each_bearing_face() -> None:
    with CSV_PATH.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 16
    assert all(float(row["od_mm"]) == 64.0 for row in rows)
    assert all(float(row["id_mm"]) == 44.0 for row in rows)
    assert all(float(row["thickness_mm"]) == 1.2 for row in rows)
    assert all(row["closed_manifold"] == "True" for row in rows)

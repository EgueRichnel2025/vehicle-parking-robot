"""Regression checks for the integrated Mecanum output-shaft annular saddle screen."""
from __future__ import annotations
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_annular_saddle_v1.json"
VALIDATION_PATH = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_annular_saddle_v1_validation.json"
CSV_PATH = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_annular_saddle_v1.csv"
SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_annular_saddle_candidate_v1.blend"


def load_report() -> dict:
    return json.loads(REPORT_PATH.read_text(encoding="utf-8"))


def test_builder_report_declares_geometry_only_status() -> None:
    report = load_report()
    assert report["status"] == "INTEGRATED_ANNULAR_SADDLE_LANDS_GEOMETRICALLY_BUILT_ATTACHMENT_AND_FIT_VALIDATION_OPEN"
    assert report["decision"]["bearing_selected"] is False
    assert report["decision"]["structural_release"] is False
    assert report["decision"]["manufacturing_release"] is False
    assert report["decision"]["loaded_operation"] is False


def test_all_eight_shafts_receive_two_annular_lands() -> None:
    report = load_report()
    assert report["inventory"]["output_shafts"] == 8
    assert report["inventory"]["annular_lands"] == 16
    assert report["inventory"]["bosses_per_rail"] == 4
    assert len(report["boss_geometry"]) == 16
    assert {x["side"] for x in report["boss_geometry"]} == {"INBOARD", "OUTBOARD"}


def test_candidate_has_four_single_component_closed_manifold_rails() -> None:
    report = load_report()
    assert len(report["rail_geometry"]) == 4
    for rail in report["rail_geometry"]:
        stats = rail["candidate_topology"]
        assert stats["closed_manifold"] is True
        assert stats["connected_components"] == 1
        assert stats["nonmanifold_edges"] == 0
        assert stats["boundary_edges"] == 0
        assert stats["signed_world_volume_mm3"] > 0
        assert rail["boss_count"] == 4


def test_annular_face_coverage_is_full_at_all_sixteen_interfaces() -> None:
    screen = load_report()["ring_interface_screen"]
    assert len(screen["records"]) == 16
    assert screen["all_16_ring_interfaces_fully_backed_in_projection"] is True
    assert screen["support_fraction_min"] == 1.0
    assert screen["support_fraction_max"] == 1.0
    assert screen["unbacked_fraction_max"] == 0.0
    assert all(x["projected_ring_face_support_fraction"] == 1.0 for x in screen["records"])


def test_contact_residuals_are_disclosed_and_below_ceiling() -> None:
    screen = load_report()["ring_interface_screen"]
    assert screen["accepted_contact_residual_ceiling_mm3"] == 0.05
    assert screen["maximum_ring_to_rail_contact_residual_mm3"] <= 0.05
    assert screen["all_16_ring_envelopes_have_no_material_intersection_with_integrated_rail"] is True
    assert all(x["contact_residual_accepted_below_0p05mm3"] for x in screen["records"])


def test_all_output_shafts_clear_integrated_rails_strictly() -> None:
    screen = load_report()["shaft_clearance_screen"]
    assert screen["all_eight_shafts_clear_of_integrated_rails_by_positive_volume_boolean"] is True
    assert len(screen["records"]) == 8
    assert all(x["classification"] == "NO_POSITIVE_VOLUME_INTERSECTION" for x in screen["records"])


def test_bosses_preserve_nominal_shaft_clearance_and_extend_ring_land() -> None:
    p = load_report()["design_parameters"]
    assert p["boss_outer_diameter_mm"] == 40.0
    assert p["boss_inner_diameter_mm"] == 22.4
    assert p["boss_axial_depth_mm"] == 6.0
    assert p["radial_land_beyond_ring_envelope_mm"] == 4.0
    assert abs(p["nominal_radial_shaft_clearance_mm"] - 0.2) < 1e-9


def test_individual_boss_meshes_are_closed_before_union() -> None:
    for boss in load_report()["boss_geometry"]:
        topo = boss["standalone_boss_topology_before_union"]
        assert topo["closed_manifold"] is True
        assert topo["connected_components"] == 1
        assert topo["signed_world_volume_mm3"] > 0
        assert boss["integrated_into_rail_boolean_union"] is True
        assert boss["shaft_intersection"]["classification"] == "NO_POSITIVE_VOLUME_INTERSECTION"
        assert all(x["classification"] == "NO_POSITIVE_VOLUME_INTERSECTION" for x in boss["adjacent_component_intersections"].values())


def test_original_and_upstream_candidate_scenes_are_preserved() -> None:
    report = load_report()
    src = report["source_files"]
    assert src["input_scene_unchanged"] is True
    assert src["original_source_scene_modified"] is False
    assert src["upstream_source_scene_unchanged"] is True
    assert SCENE_PATH.exists()
    digest = hashlib.sha256(SCENE_PATH.read_bytes()).hexdigest()
    assert digest == report["candidate_scene"]["sha256"]


def test_independent_reopen_validation_passed() -> None:
    validation = json.loads(VALIDATION_PATH.read_text(encoding="utf-8"))
    assert validation["status"].startswith("INDEPENDENT_REOPEN_VALIDATION_PASSED")
    assert validation["upstream_input_unchanged"] is True
    assert len(validation["reopened_integrated_rails"]) == 4
    assert validation["ring_interfaces"]["count"] == 16
    assert validation["shaft_clearances"]["count"] == 8
    assert validation["shaft_clearances"]["all_clear"] is True


def test_csv_contains_one_record_per_ring_interface() -> None:
    with CSV_PATH.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 16
    assert all(float(row["projected_ring_face_support_fraction"]) == 1.0 for row in rows)


def test_attachment_and_manufacturing_decisions_remain_open() -> None:
    decision = load_report()["decision"]
    assert decision["bearing_seat_fit_selected"] is False
    assert decision["fastener_pattern_selected"] is False
    assert decision["anchor_holes_created"] is False
    assert decision["weld_or_bond_specified"] is False
    assert decision["carrier_to_chassis_load_path_closed"] is False
    assert decision["structural_fea_ready"] is False

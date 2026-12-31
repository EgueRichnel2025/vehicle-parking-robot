# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the Mecanum paired output-shaft support-envelope screen."""

import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_paired_support_envelope_v1.json"
VALIDATION_REPORT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_paired_support_envelope_v1_validation.json"
ANCHOR_CSV = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_paired_support_envelope_v1.csv"
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_welded_base_solids_candidate_v1.blend"
CANDIDATE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_paired_support_envelope_candidate_v1.blend"


def load_build():
    return json.loads(BUILD_REPORT.read_text(encoding="utf-8"))


def load_validation():
    return json.loads(VALIDATION_REPORT.read_text(encoding="utf-8"))


def load_anchor_rows():
    with ANCHOR_CSV.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_builder_report_covers_all_output_shafts_rails_and_support_envelopes():
    report = load_build()
    assert report["inventory"] == {
        "output_shafts": 8,
        "matching_main_base_rails": 4,
        "support_ring_envelopes": 16,
        "inboard_support_ring_envelopes": 8,
        "outboard_support_ring_envelopes": 8,
        "anchor_pattern_scenarios_per_shaft_face": 6,
        "anchor_pattern_scenario_rows": 96,
    }
    assert len(report["base_relief"]["modified_rails"]) == 4
    assert len(report["paired_support_geometry"]["pair_records"]) == 8
    assert len(report["paired_support_geometry"]["ring_records"]) == 16
    assert len(report["anchor_pattern_screen"]["pattern_definitions_and_records"]) == 96


def test_source_scene_is_unchanged_and_candidate_scene_is_separate():
    report = load_build()
    assert report["source_files"]["source_scene_unchanged"] is True
    assert report["source_files"]["source_scene_modified"] is False
    assert SOURCE_SCENE.is_file()
    assert sha256(SOURCE_SCENE) == report["source_files"]["source_scene_sha256_before"]
    assert CANDIDATE_SCENE.is_file()
    assert CANDIDATE_SCENE.stat().st_size > 10_000_000
    assert sha256(CANDIDATE_SCENE) == report["candidate_scene"]["sha256"]
    assert report["candidate_scene"]["scene_modified_by_audit"] is False


def test_four_relief_rails_are_closed_and_all_eight_shafts_are_clear():
    relief = load_build()["base_relief"]
    assert relief["all_modified_rails_single_closed_manifold"] is True
    assert relief["all_eight_shafts_clear_of_relief_rails"] is True
    rails = relief["modified_rails"]
    assert len(rails) == 4
    for rail in rails:
        topology = rail["candidate_topology"]
        assert topology["closed_manifold"] is True
        assert topology["connected_components"] == 1
        assert topology["nonmanifold_edges"] == 0
        assert topology["boundary_edges"] == 0
        assert topology["signed_world_volume_mm3"] > 0
        assert len(rail["shaft_intersections"]) == 2
        assert all(
            item["classification"] == "NO_POSITIVE_VOLUME_INTERSECTION"
            and item["volume_mm3"] == 0.0
            for item in rail["shaft_intersections"]
        )
        volume_delta = topology["signed_world_volume_mm3"] - rail["source_topology"]["signed_world_volume_mm3"]
        assert -13_600.0 < volume_delta < -13_500.0


def test_sixteen_ring_envelopes_are_closed_and_use_consistent_nominal_geometry():
    geometry = load_build()["paired_support_geometry"]
    assert geometry["ring_outer_diameter_mm"] == 32.0
    assert geometry["ring_inner_diameter_mm"] == 22.4
    assert geometry["ring_axial_width_mm"] == 4.0
    assert math.isclose(geometry["ring_radial_wall_mm"], 4.8, abs_tol=1e-12)
    assert math.isclose(geometry["nominal_radial_clearance_to_22mm_shaft_mm"], 0.2, abs_tol=1e-12)
    rings = geometry["ring_records"]
    assert len(rings) == 16
    assert sum(row["side"] == "INBOARD" for row in rings) == 8
    assert sum(row["side"] == "OUTBOARD" for row in rings) == 8
    for row in rings:
        assert row["ring_topology"]["closed_manifold"] is True
        assert row["ring_topology"]["connected_components"] == 1
        assert row["ring_topology"]["nonmanifold_edges"] == 0
        assert row["ring_topology"]["boundary_edges"] == 0
        assert row["ring_topology"]["signed_world_volume_mm3"] > 0
        assert row["bearing_selected"] is False
        assert row["retention_or_attachment_defined"] is False


def test_paired_ring_spacing_and_axial_windows_are_reproduced():
    geometry = load_build()["paired_support_geometry"]
    assert math.isclose(geometry["pair_support_centerline_span_min_mm"], 44.0, abs_tol=0.001)
    assert math.isclose(geometry["pair_support_centerline_span_max_mm"], 44.0, abs_tol=0.001)
    assert 0.99 < geometry["minimum_inboard_axial_clearance_after_ring_mm"] < 1.01
    assert 3.12 < geometry["minimum_outboard_axial_clearance_to_hub_after_ring_mm"] < 3.14
    assert math.isclose(
        geometry["maximum_outboard_ring_axial_overlap_with_carrier_bbox_mm"],
        2.3709752559661865,
        abs_tol=1e-6,
    )
    assert geometry["all_outboard_ring_envelopes_clear_of_both_carrier_solids_by_exact_boolean"] is True
    assert geometry["ring_pairs_passing_gearbox_hub_window_and_carrier_aperture_screen"] == 8


def test_outboard_ring_face_is_only_partially_backed_by_rail_material():
    geometry = load_build()["paired_support_geometry"]
    assert 0.6200 < geometry["projected_ring_face_support_fraction_min"] < 0.6203
    assert 0.6200 < geometry["projected_ring_face_support_fraction_max"] < 0.6203
    assert 0.3797 < geometry["projected_ring_face_unbacked_fraction_min"] < 0.3800
    assert geometry["maximum_ring_top_overhang_beyond_rail_top_mm"] > 6.99
    assert any("only about 62.0%" in item for item in load_build()["limitations"])


def test_all_builder_ring_exact_boolean_checks_are_clear():
    checks = load_build()["paired_support_geometry"]["exact_boolean_checks"]
    assert len(checks) == 64
    assert all(row["classification"] == "NO_POSITIVE_VOLUME_INTERSECTION" for row in checks)
    assert all(row["volume_mm3"] == 0.0 for row in checks)


def test_anchor_pattern_screen_has_five_geometric_families_and_rejects_m8():
    report = load_build()["anchor_pattern_screen"]
    counts = report["pattern_pass_counts_out_of_16_face_sites"]
    assert len(counts) == 6
    passing = {name for name, count in counts.items() if count == 16}
    assert passing == {
        "2X_M6_44_HORIZONTAL_Z_MINUS_0P5",
        "4X_M5_44X10_Z_MINUS_0P5",
        "4X_M6_44X10_Z_MINUS_0P5",
        "4X_M6_44X8_Z_MINUS_0P5",
        "4X_M6_50X10_Z_MINUS_0P5",
    }
    assert counts["4X_M8_50X12_Z_MINUS_0P5"] == 0
    rows = report["pattern_definitions_and_records"]
    assert len(rows) == 96
    assert all(row["holes_are_not_created_in_candidate_scene"] is True for row in rows)
    assert all(row["fastener_standard_or_thread_selected"] is False for row in rows)
    m8 = [row for row in rows if row["pattern"] == "4X_M8_50X12_Z_MINUS_0P5"]
    assert min(row["minimum_hole_edge_to_base_face_margin_mm"] for row in m8) < 0


def test_anchor_csv_matches_the_machine_report():
    rows = load_anchor_rows()
    expected = load_build()["anchor_pattern_screen"]["pattern_definitions_and_records"]
    assert len(rows) == 96
    assert len(expected) == 96
    assert all(row["holes_are_not_created_in_candidate_scene"] == "True" for row in rows)
    assert all(row["fastener_standard_or_thread_selected"] == "False" for row in rows)
    assert {
        (row["platform"], row["shaft_code"], row["face"], row["pattern"], row["planar_anchor_pattern_geometry_pass"])
        for row in rows
    } == {
        (row["platform"], row["shaft_code"], row["face"], row["pattern"], str(row["planar_anchor_pattern_geometry_pass"]))
        for row in expected
    }


def test_builder_and_independent_validation_keep_all_mechanical_authorizations_false():
    report = load_build()
    decision = report["decision"]
    assert decision["selected_bearing"] is None
    assert decision["selected_support_ring"] is None
    assert decision["selected_anchor_pattern"] is None
    assert decision["bearing_seats_created_in_base"] is False
    assert decision["anchor_holes_created_in_base"] is False
    assert decision["retention_or_attachment_defined"] is False
    assert decision["carrier_to_chassis_load_path_closed"] is False
    assert decision["structural_fea_ready"] is False
    assert decision["structural_release"] is False
    assert decision["manufacturing_release"] is False
    assert decision["loaded_operation"] is False
    validation = load_validation()
    assert validation["status"] == (
        "INDEPENDENT_REOPEN_VALIDATION_PASSED_GEOMETRY_ONLY_PARTIAL_RING_FACE_SUPPORT_AND_ATTACHMENT_OPEN"
    )
    assert all(validation["checks"].values())
    assert validation["authorizations"]["bearing_selected"] is False
    assert validation["authorizations"]["support_carrier_attachment_defined"] is False
    assert validation["authorizations"]["chassis_load_path_closed"] is False
    assert validation["authorizations"]["structural_release"] is False
    assert validation["authorizations"]["manufacturing_release"] is False
    assert validation["authorizations"]["loaded_operation"] is False


def test_independent_reopen_validation_rechecks_both_carrier_solids_and_all_sites():
    validation = load_validation()
    assert validation["inventory"]["output_shafts"] == 8
    assert validation["inventory"]["relieved_main_rails"] == 4
    assert validation["inventory"]["paired_support_ring_envelopes"] == 16
    assert validation["inventory"]["anchor_pattern_rows"] == 96
    assert len(validation["shaft_to_base_exact_intersections"]) == 8
    assert len(validation["support_ring_exact_intersections"]) == 64
    assert all(
        row["classification"] == "NO_POSITIVE_VOLUME_INTERSECTION"
        for row in validation["shaft_to_base_exact_intersections"]
    )
    assert all(
        row["classification"] == "NO_POSITIVE_VOLUME_INTERSECTION"
        for row in validation["support_ring_exact_intersections"]
    )
    assert all(validation["checks"].values())
    assert 0.6200 < min(validation["projected_ring_face_support_fraction_min_max"]) < 0.6203
    assert 0.6200 < max(validation["projected_ring_face_support_fraction_min_max"]) < 0.6203


def test_report_contains_only_finite_numbers():
    def walk(value):
        if isinstance(value, dict):
            for child in value.values():
                yield from walk(child)
        elif isinstance(value, list):
            for child in value:
                yield from walk(child)
        elif isinstance(value, float):
            yield value

    for number in walk(load_build()):
        assert math.isfinite(number)
    for number in walk(load_validation()):
        assert math.isfinite(number)

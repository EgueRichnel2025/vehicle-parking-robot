# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the read-only integrated Mecanum washer support-face audit."""

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_washer_support_face_continuity_v1.json"
CSV_REPORT = ROOT / "simulation/results/compact_v2_mecanum_washer_support_face_continuity_v1.csv"


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def load_rows():
    with CSV_REPORT.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def test_audit_covers_all_144_support_faces_on_sixteen_carriers():
    report = load_report()
    inventory = report["inventory"]
    assert inventory == {
        "wheel_roots": 8,
        "shared_side_carriers": 16,
        "integrated_standoff_reference_meshes": 144,
        "cartridge_envelope_meshes": 144,
        "support_end_faces_audited": 144,
        "dowel_layouts": 7,
        "support_shoulder_od_scenarios": 2,
        "scenario_rows": 2016,
    }
    faces = report["support_face_records"]
    assert len(faces) == 144
    assert len({row["standoff_name"] for row in faces}) == 144
    carrier_counts = {}
    for row in faces:
        carrier_counts[row["carrier_name"]] = carrier_counts.get(row["carrier_name"], 0) + 1
    assert len(carrier_counts) == 16
    assert set(carrier_counts.values()) == {9}


def test_every_shared_carrier_is_a_single_closed_manifold_component():
    report = load_report()
    topology = report["carrier_topology"]
    assert topology["all_carriers_single_closed_manifold"] is True
    assert topology["support_faces_are_parts_of_the_same_connected_carrier_mesh"] is True
    assert len(topology["per_carrier"]) == 16
    for item in topology["per_carrier"].values():
        assert item["closed_manifold"] is True
        assert item["connected_components"] == 1
        assert item["nonmanifold_edges"] == 0
        assert item["boundary_edges"] == 0


def test_ray_sample_coverage_exposes_tolerance_sensitivity():
    measurements = load_report()["actual_integrated_face_measurements"]
    sensitivity = measurements["ray_sample_tolerance_sensitivity"]
    assert sensitivity["0.002_mm"]["sites_at_or_above_98_percent"] == 72
    assert sensitivity["0.005_mm"]["sites_at_or_above_98_percent"] == 128
    assert sensitivity["0.010_mm"]["sites_at_or_above_98_percent"] == 144
    assert math.isclose(sensitivity["0.002_mm"]["coverage_fraction_min"], 0.22758152173913043)
    assert math.isclose(sensitivity["0.005_mm"]["coverage_fraction_min"], 0.7194293478260869)
    assert sensitivity["0.010_mm"]["coverage_fraction_min"] >= 0.98


def test_each_support_face_has_a_complete_ray_sample_at_the_exploratory_10um_threshold():
    faces = load_report()["support_face_records"]
    assert all(row["face_sample_count"] > 0 for row in faces)
    assert all(row["face_ray_hit_count"] == row["face_sample_count"] for row in faces)
    assert all(row["coverage_fraction_at_0.010_mm"] >= 0.98 for row in faces)
    assert max(row["maximum_face_ray_hit_plane_residual_mm"] for row in faces) < 0.010
    assert all(row["support_face_planar_polygon_count"] >= 1 for row in faces)


def test_support_face_rings_remain_near_their_matching_cartridge_envelopes():
    measurements = load_report()["actual_integrated_face_measurements"]
    assert measurements["maximum_face_to_cartridge_ring_nearest_distance_mm"] < 0.0001
    faces = load_report()["support_face_records"]
    assert len(faces) == 144
    assert all(
        row["maximum_support_face_to_cartridge_nearest_distance_mm"] < 0.01
        for row in faces
    )


def test_current_support_od_and_hypothetical_od_1210_have_distinct_dowel_outcomes():
    report = load_report()
    summary = report["screen_summary"]
    assert summary["layouts_passing_all_144_sites_on_actual_od_12_mm_support_face"] == []
    assert set(summary["layouts_passing_all_144_sites_with_hypothetical_od_12_10_mm_shoulder"]) == {
        "SINGLE_DOWEL_0.40_0.50",
        "SINGLE_DOWEL_0.50_0.60",
        "DUAL_DOWEL_0.35_0.45",
        "TRIPLE_DOWEL_0.20_0.30",
        "TRIPLE_DOWEL_0.25_0.35",
    }
    assert math.isclose(summary["actual_support_face_outer_edge_shortfall_radial_mm"], 0.024939342646443485)


def test_csv_repeats_actual_face_metrics_for_all_2016_scenarios():
    rows = load_rows()
    assert len(rows) == 2016
    assert len({row["standoff_name"] for row in rows}) == 144
    assert all(row["face_sample_count"] != "" for row in rows)
    assert all(row["coverage_fraction_at_0.002_mm"] != "" for row in rows)
    assert all(row["coverage_fraction_at_0.005_mm"] != "" for row in rows)
    assert all(row["coverage_fraction_at_0.010_mm"] != "" for row in rows)
    for row in rows:
        assert int(row["face_ray_hit_count"]) == int(row["face_sample_count"])
        assert float(row["coverage_fraction_at_0.010_mm"]) >= 0.98
        assert row["carrier_is_single_closed_manifold"] == "True"


def test_audit_is_read_only_and_does_not_select_hardware_or_close_load_path():
    report = load_report()
    assert report["source_files"]["scene_unchanged"] is True
    assert report["source_files"]["scene_modified_by_audit"] is False
    decision = report["decision"]
    assert decision["selected_support_carrier"] is None
    assert decision["selected_support_shoulder"] is None
    assert decision["selected_dowel_layout"] is None
    assert decision["dowel_posts_integrated_into_scene"] is False
    assert decision["manufacturing_geometry_defined"] is False
    assert report["status"] == (
        "SUPPORT_FACE_CONTINUITY_GEOMETRY_AUDITED_ANTI_ROTATION_FEATURE_AND_CARRIER_STRENGTH_OPEN"
    )
    assert any("0.010 mm plane-residual threshold" in item for item in [decision["conclusion"]])
    assert any("not an approved manufacturing tolerance" in item for item in report["limitations"])
    assert any("ROB-02 and MOB-01 remain BLOCKED" in item for item in report["limitations"])


def test_report_contains_only_finite_numeric_values():
    def walk(value):
        if isinstance(value, dict):
            for child in value.values():
                yield from walk(child)
        elif isinstance(value, list):
            for child in value:
                yield from walk(child)
        elif isinstance(value, float):
            yield value

    for number in walk(load_report()):
        assert math.isfinite(number)

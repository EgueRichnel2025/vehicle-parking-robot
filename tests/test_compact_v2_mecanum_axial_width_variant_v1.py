# SPDX-License-Identifier: Apache-2.0
"""Regression checks for the separate narrowed Mecanum CAD packaging candidate."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_axial_width_variant_v1.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_axial_width_variant_v1.blend"
RENDER = ROOT / "assets/renders/compact_v2_mecanum_axial_width_variant_v1/front_left_mecanum_wheel.png"


def test_axial_width_variant_is_a_separate_eight_wheel_candidate():
    assert REPORT.is_file()
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["case"] == "compact_v2_mecanum_axial_width_variant_v1"
    assert report["status"] == "AXIAL_WIDTH_VARIANT_BUILT_AND_INDEPENDENT_GEOMETRY_SCREEN_PASSED_PACKAGING_STUDY_ONLY"
    assert report["system"]["wheel_count"] == 8
    assert report["system"]["roller_count_total"] == 72
    assert report["candidate_geometry"]["source_sweep"] == "compact_v2_mecanum_axial_width_sweep_v1"


def test_axial_width_variant_preserves_tread_envelope_and_fits_reference_package():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    candidate = report["candidate_geometry"]
    package = report["packaging_summary"]
    assert candidate["nominal_tread_envelope_radius_mm"] == pytest.approx(44.2)
    assert candidate["nominal_roller_centreline_radius_mm"] == pytest.approx(35.2)
    assert candidate["roller_y_half_span_mm"] == pytest.approx(9.19)
    assert candidate["roller_axis_length_mm"] == pytest.approx(25.9932453, abs=1e-5)
    assert candidate["radial_tread_clearance_mm"] == pytest.approx(0.5)
    assert candidate["axial_plate_to_roller_core_clearance_mm"] == pytest.approx(0.5)
    assert package["complete_wheel_axial_width_mm"] <= 44.0
    assert package["nominal_outer_diameter_mm"] <= 90.0
    assert package["packaging_status"] == "WITHIN_44MM_AXIAL_AND_90MM_DIAMETER_REFERENCE_ENVELOPES"


def test_axial_width_variant_scene_and_render_are_materialized():
    assert SCENE.is_file() and SCENE.stat().st_size > 100_000
    assert RENDER.is_file() and RENDER.stat().st_size > 10_000


def test_candidate_build_and_independent_validator_scripts_are_present():
    assert (ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_axial_width_variant_v1.py").is_file()
    assert (ROOT / "simulation/experiments/mechanical-design/validate_compact_v2_mecanum_axial_width_variant_v1.py").is_file()


def test_independent_reopen_validator_passes_all_eight_wheel_geometry_checks():
    validation_path = ROOT / "cad/reports/robot/compact_v2_mecanum_axial_width_variant_v1_validation.json"
    assert validation_path.is_file()
    report = json.loads(validation_path.read_text(encoding="utf-8"))
    summary = report["system_summary"]
    assert report["status"] == "INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_PACKAGING_STUDY_ONLY"
    assert report["all_checks_passed"] is True
    assert report["object_counts"] == {
        "rollers": 72,
        "side_plates": 16,
        "hub_sleeves": 8,
        "pins": 72,
        "roots": 8,
    }
    assert summary["maximum_exact_neighbour_roller_intersection_mm3"] == pytest.approx(0.0)
    assert summary["maximum_exact_pin_roller_intersection_mm3"] == pytest.approx(0.0)
    assert summary["minimum_side_plate_hole_edge_ligament_mm"] == pytest.approx(3.0658, abs=1e-3)
    assert summary["wheel_axial_width_range_mm"] == pytest.approx([36.7419, 36.7419], abs=1e-3)
    assert summary["maximum_side_plate_outer_diameter_mm"] == pytest.approx(87.4, abs=1e-3)
    assert summary["side_plate_to_roller_core_axial_gap_range_mm"] == pytest.approx([0.5, 0.5], abs=1e-4)

# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the shared Compact V2 Mecanum wheel contact dimensions."""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from src.mobility import (
    COMPACT_V2_MECANUM_HALF_LENGTH_M,
    COMPACT_V2_MECANUM_HALF_WIDTH_M,
    COMPACT_V2_MECANUM_TREAD_ENVELOPE_RADIUS_M,
    MECANUM_ROLLER_COUNT,
    MECANUM_ROLLER_RADIUS_AT_MIDSPAN_MM,
    MECANUM_SIDE_PLATE_OUTER_RADIUS_MM,
    compact_v2_mecanum_contact_geometry_audit,
)
from src.simulation import MecanumTractionConfig

ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_drive_packaging_study_v1.py"


def test_shared_geometry_constants_match_the_documented_packaging_basis():
    assert MECANUM_ROLLER_COUNT == 9
    assert MECANUM_ROLLER_RADIUS_AT_MIDSPAN_MM == pytest.approx(9.0)
    assert COMPACT_V2_MECANUM_TREAD_ENVELOPE_RADIUS_M == pytest.approx(0.0442)
    assert MECANUM_SIDE_PLATE_OUTER_RADIUS_MM == pytest.approx(47.0)
    assert COMPACT_V2_MECANUM_HALF_LENGTH_M == pytest.approx(0.180)
    assert COMPACT_V2_MECANUM_HALF_WIDTH_M == pytest.approx(0.170)


def test_default_traction_geometry_uses_the_named_conditional_tread_radius():
    geometry = MecanumTractionConfig().platform_geometry
    assert geometry.wheel_radius_m == pytest.approx(COMPACT_V2_MECANUM_TREAD_ENVELOPE_RADIUS_M)
    assert geometry.half_length_m == pytest.approx(COMPACT_V2_MECANUM_HALF_LENGTH_M)
    assert geometry.half_width_m == pytest.approx(COMPACT_V2_MECANUM_HALF_WIDTH_M)


def test_current_side_plate_outer_rim_blocks_roller_tread_contact():
    audit = compact_v2_mecanum_contact_geometry_audit()
    assert audit["status"] == "BLOCKED_SIDE_PLATE_RIM_EXCEEDS_ROLLER_TREAD_ENVELOPE"
    assert audit["side_plate_radial_protrusion_mm"] == pytest.approx(2.8)
    assert audit["roller_tread_is_outermost_radial_surface"] is False
    assert audit["effective_rolling_radius_confirmed"] is False
    assert audit["physical_contact_validation"] is False


def test_cad_packaging_builder_imports_shared_wheel_dimensions():
    tree = ast.parse(BUILDER.read_text(encoding="utf-8"))
    imports = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        and node.module == "src.mobility.compact_v2_mecanum_geometry"
        for alias in node.names
    }
    assert "MECANUM_TREAD_ENVELOPE_RADIUS_MM" in imports
    assert "MECANUM_SIDE_PLATE_OUTER_RADIUS_MM" in imports
    assert "MECANUM_ROLLER_COUNT" in imports
    assert "MECANUM_ROLLER_SKEW_ANGLE_DEG" in imports


def test_contact_clearance_sweep_exposes_hole_ligament_and_axis_relocation_tradeoff():
    audit = compact_v2_mecanum_contact_geometry_audit()
    assert audit["current_minimum_hole_edge_ligament_mm"] == pytest.approx(3.2895868, abs=1e-5)
    candidates = audit["flange_clearance_sensitivity"]
    assert [item["assumed_radial_clearance_below_tread_mm"] for item in candidates] == [
        0.5, 1.0, 1.5, 2.0,
    ]
    assert all(
        item["hole_edge_ligament_with_current_axis_positions_mm"] < 0.0
        for item in candidates
    )
    assert all(
        item["inward_axis_and_hole_shift_to_recover_3mm_ligament_mm"] > 3.0
        for item in candidates
    )
    assert all(
        item["geometric_ligament_pass_with_current_axis_positions"] is False
        for item in candidates
    )


def test_calculated_current_ligament_matches_independent_blender_validation_report():
    import json

    report = json.loads((ROOT / "cad/reports/robot/compact_v2_mecanum_drive_packaging_study_v1_validation.json").read_text())
    audit = compact_v2_mecanum_contact_geometry_audit()
    assert audit["current_minimum_hole_edge_ligament_mm"] == pytest.approx(
        report["system_summary"]["minimum_side_plate_hole_edge_ligament_mm"],
        abs=1e-5,
    )


def test_flange_relocation_sweep_quantifies_clearance_and_ligament_tradeoff():
    from src.mobility import compact_v2_mecanum_flange_relocation_sweep

    report = compact_v2_mecanum_flange_relocation_sweep()
    assert report["status"] == "GEOMETRIC_SENSITIVITY_ONLY_NOT_A_ROLLER_AXIS_DESIGN"
    assert report["candidate_count"] == 52
    assert report["roller_axis_alignment_validated"] is False
    assert report["physical_contact_validation"] is False
    thresholds = report["clearance_thresholds"]
    assert [row["tread_radial_clearance_mm"] for row in thresholds] == [0.5, 1.0, 1.5, 2.0]
    assert [row["minimum_inward_hole_centre_shift_mm"] for row in thresholds] == pytest.approx([
        3.0104085, 3.5104085, 4.0104085, 4.5104085,
    ], abs=1e-5)
    for row in thresholds:
        assert row["minimum_shift_is_within_6mm_sweep"] is True
    candidates = report["candidates"]
    assert len(candidates) == 52
    assert all(
        row["meets_3mm_geometric_ligament"]
        == (row["minimum_hole_edge_ligament_mm"] >= 3.0)
        for row in candidates
    )


def test_flange_relocation_sensitivity_rejects_two_naive_axis_geometry_routes():
    from src.mobility import compact_v2_mecanum_flange_relocation_sweep

    report = compact_v2_mecanum_flange_relocation_sweep()
    routes = report["axis_geometry_sensitivity"]
    assert len(routes) == 4
    first = routes[0]
    assert first["centreline_only"]["required_inward_centreline_shift_mm"] == pytest.approx(
        3.6632993, abs=1e-5,
    )
    assert first["centreline_only"]["resulting_tread_radius_mm_if_midspan_roller_radius_is_unchanged"] == pytest.approx(
        40.5367007, abs=1e-5,
    )
    assert first["centreline_only"]["required_midspan_roller_radius_mm_to_retain_current_tread_radius"] == pytest.approx(
        12.6632993, abs=1e-5,
    )
    assert first["side_plate_axial_position_only"]["required_inward_plate_centre_shift_mm"] == pytest.approx(
        6.0911411, abs=1e-5,
    )
    assert first["side_plate_axial_position_only"]["roller_core_overlap_mm_if_current_roller_width_is_retained"] == pytest.approx(
        6.0911411, abs=1e-5,
    )
    assert all(row["neither_route_is_cad_validated"] for row in routes)


def test_axial_width_sweep_finds_narrower_geometric_candidates_without_changing_tread_radius():
    from src.mobility import compact_v2_mecanum_axial_width_sweep

    report = compact_v2_mecanum_axial_width_sweep()
    assert report["candidate_count"] == 392
    assert report["nominal_tread_envelope_radius_mm"] == pytest.approx(44.2)
    assert report["effective_rolling_radius_confirmed"] is False
    assert report["roller_contact_capacity_validated"] is False

    best = report["best_geometric_candidate_by_clearance"]
    preferred = best["radial_0.5_axial_0.5"]
    assert preferred["roller_y_half_span_mm"] == pytest.approx(9.19)
    assert preferred["roller_axis_length_mm"] == pytest.approx(25.9932453, abs=1e-5)
    assert preferred["complete_wheel_axial_width_mm"] == pytest.approx(36.7418759, abs=1e-5)
    assert preferred["minimum_hole_edge_ligament_mm"] >= 3.0

    wider_clearance = best["radial_1.0_axial_0.5"]
    assert wider_clearance["roller_y_half_span_mm"] == pytest.approx(7.94)
    assert wider_clearance["complete_wheel_axial_width_mm"] == pytest.approx(34.5910869, abs=1e-5)
    assert best["radial_2.0_axial_0.5"] is None
    assert best["radial_2.0_axial_1.0"] is None

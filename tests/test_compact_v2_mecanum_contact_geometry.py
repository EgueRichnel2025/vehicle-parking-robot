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

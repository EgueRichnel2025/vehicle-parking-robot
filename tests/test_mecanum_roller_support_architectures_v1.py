# SPDX-License-Identifier: Apache-2.0
"""Tests for Mecanum roller axle support architecture sensitivity."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_support_architectures_v1.json"


def _report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def _architecture(report, name):
    return next(row for row in report["support_architectures"] if row["name"] == name)


def _sized_row(architecture, demand_model, allowable=150.0):
    return next(
        row for row in architecture["sizing_sensitivity"]
        if row["pin_demand_model"] == demand_model
        and row["screening_allowable_bending_stress_mpa"] == allowable
    )


def test_inboard_pair_shortens_pin_support_span_by_about_forty_percent():
    report = _report()
    current = _architecture(report, "current_outboard_side_plate_supports")
    inboard = _architecture(report, "inboard_double_end_cartridges_0p25mm_end_gap")
    assert current["support_span_mm"] == pytest.approx(47.7182185, abs=1e-5)
    assert inboard["support_span_mm"] == pytest.approx(28.4932453, abs=1e-5)
    assert report["preferred_candidate"]["support_span_reduction_vs_current_percent"] == pytest.approx(
        40.2885393, abs=1e-5,
    )
    assert inboard["inner_face_clearance_to_roller_end_mm"] == pytest.approx(0.25)
    assert inboard["bearing_cartridge_axial_width_mm"] == pytest.approx(2.0)


def test_inboard_support_reduces_but_does_not_clear_three_mm_pin_bending_demand():
    report = _report()
    current = _architecture(report, "current_outboard_side_plate_supports")
    inboard = _architecture(report, "inboard_double_end_cartridges_0p25mm_end_gap")
    assert current["current_3mm_pin_uniform_load"]["maximum_bending_stress_mpa"] == pytest.approx(
        6110.5237, rel=1e-6,
    )
    assert inboard["current_3mm_pin_uniform_load"]["maximum_bending_stress_mpa"] == pytest.approx(
        2727.1926, rel=1e-6,
    )
    assert inboard["current_3mm_pin_uniform_load"]["midspan_deflection_mm"] == pytest.approx(
        0.7676053, rel=1e-6,
    )


def test_inboard_uniform_load_sizing_has_adequate_equivalent_radial_ligament():
    report = _report()
    inboard = _architecture(report, "inboard_double_end_cartridges_0p25mm_end_gap")
    row = _sized_row(inboard, "uniform_over_roller_length")
    assert row["required_pin_diameter_mm"] == pytest.approx(7.88853045, rel=1e-6)
    assert row["required_roller_bore_and_running_hole_diameter_mm"] == pytest.approx(8.08853045, rel=1e-6)
    assert row["equivalent_carrier_radial_ligament_with_current_roller_centreline_mm"] == pytest.approx(
        3.04257965, rel=1e-6,
    )
    assert row["equivalent_carrier_3mm_radial_ligament_pass_without_axis_relocation"] is True
    assert row["roller_end_wall_after_bore_enlargement_mm"] > 3.9
    assert row["cartridge_radial_clearance_to_tread_envelope_mm"] > 1.5


def test_point_load_bound_requires_larger_pin_and_additional_carrier_shift():
    report = _report()
    inboard = _architecture(report, "inboard_double_end_cartridges_0p25mm_end_gap")
    row = _sized_row(inboard, "point_load_bound")
    assert row["required_pin_diameter_mm"] == pytest.approx(9.66416626, rel=1e-6)
    assert row["equivalent_carrier_radial_ligament_with_current_roller_centreline_mm"] < 3.0
    assert row["axis_inward_shift_to_recover_3mm_equivalent_carrier_ligament_mm"] > 0.0
    assert row["hub_radial_clearance_after_recentring_mm"] > 0.0
    assert row["adjacent_roller_midspan_circumscribed_gap_after_recentring_mm"] > 0.0


def test_inboard_cartridge_layout_is_only_a_spacing_and_count_sensitivity():
    report = _report()
    inboard = _architecture(report, "inboard_double_end_cartridges_0p25mm_end_gap")
    layout = inboard["cartridge_layout_sensitivity"]
    assert layout["assumed_bearing_outer_diameter_mm"] == pytest.approx(12.0)
    assert layout["assumed_bearing_axial_width_mm"] == pytest.approx(2.0)
    assert layout["total_cartridges_for_eight_wheels"] == 144
    assert layout["adjacent_cartridge_outer_diameter_clearance_mm"] > 13.0
    assert inboard["carrier_load_path_validated"] is False
    assert report["preferred_candidate"]["design_status"] == "ANALYTICAL_CANDIDATE_ONLY_LOCAL_SUPPORT_CARRIER_NOT_DESIGNED"


def test_single_end_cantilever_architecture_is_not_a_lower_demand_shortcut():
    report = _report()
    cantilever = report["single_end_cantilever_sensitivity"]
    inboard = _architecture(report, "inboard_double_end_cartridges_0p25mm_end_gap")
    assert cantilever["current_3mm_pin_uniform_load"]["maximum_bending_stress_mpa"] > inboard[
        "current_3mm_pin_uniform_load"
    ]["maximum_bending_stress_mpa"]
    assert cantilever["required_pin_diameter_mm_at_150mpa_uniform_load"] > 9.3


def test_support_architecture_report_preserves_no_release_authorizations():
    report = _report()
    assert report["status"] == "INBOARD_DUAL_CARTRIDGE_ARCHITECTURE_REDUCES_PIN_SPAN_BUT_CARRIER_REMAINS_UNDESIGNED"
    assert all(value is False for value in report["authorizations"].values())
    assert any("full planar inner side plate" in item for item in report["preferred_candidate"]["structural_carrier_concept_unresolved"])

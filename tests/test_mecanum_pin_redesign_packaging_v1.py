# SPDX-License-Identifier: Apache-2.0
"""Tests for the coupled Mecanum pin/roller/hub packaging sensitivity audit."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_pin_redesign_packaging_v1.json"


def test_stress_sized_pin_and_running_bore_do_not_fit_current_plate_hole_ligament():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    preferred = report["preferred_150mpa_uniform_load_scenario"]
    assert preferred["required_pin_diameter_mm"] == pytest.approx(10.32247, rel=1e-5)
    assert preferred["required_roller_bore_and_sideplate_hole_diameter_mm"] == pytest.approx(10.52247, rel=1e-5)
    assert preferred["current_hole_edge_ligament_if_bore_enlarged_in_place_mm"] < 0.0
    assert preferred["inward_hole_centre_relocation_required_for_3mm_ligament_mm"] == pytest.approx(
        3.59543, rel=1e-5,
    )


def test_axis_relocation_to_recover_ligament_conflicts_with_hub_and_adjacent_roller_envelopes():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    preferred = report["preferred_150mpa_uniform_load_scenario"]
    assert preferred["roller_midspan_radius_required_to_keep_44p2mm_tread_envelope_mm"] > 13.0
    assert preferred["hub_radial_clearance_after_same_profile_recentring_mm"] < 0.0
    assert preferred["adjacent_midspan_circumscribed_overlap_after_recentering_mm"] > 0.0
    assert preferred["simple_circle_geometry_indicates_hub_interference"] is True
    assert preferred["simple_circle_geometry_indicates_adjacent_roller_overlap"] is True


def test_packaging_audit_is_explicitly_not_an_exact_cad_collision_or_design_release():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["status"] == "PIN_DIAMETER_REDIMENSIONING_CONFLICTS_WITH_CURRENT_ROLLER_AND_HUB_PACKAGING"
    assert report["preferred_150mpa_uniform_load_scenario"]["exact_cad_interference_test_performed_for_this_redesign"] is False
    assert report["authorizations"]["larger_pin_selected"] is False
    assert report["authorizations"]["mecanum_roller_architecture_selected"] is False
    assert any("exact 3D CAD rebuild" in item for item in report["not_validated"])

# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the phase-aware roller-to-pin load audit."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from simulation.experiments.mobility.audit_compact_v2_mecanum_phase_aware_roller_pin_load_v1 import (
    build_audit,
)

ROOT = Path(__file__).resolve().parents[1]
CONTACT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_ground_contact_v1.json"
LOAD_PATH_REPORT = ROOT / "simulation/results/compact_v2_mecanum_physical_load_path_v1.json"


@pytest.fixture(scope="module")
def source_reports():
    return (
        json.loads(CONTACT_REPORT.read_text(encoding="utf-8")),
        json.loads(LOAD_PATH_REPORT.read_text(encoding="utf-8")),
    )


def test_phase_contact_distribution_drives_current_scene_pin_loads(source_reports):
    contact, load_path = source_reports
    report, detail_rows = build_audit(contact, load_path)

    assert report["contact_screen"]["scenario_count"] == 324
    assert report["contact_screen"]["single_active_roller_cases"] == 320
    assert report["contact_screen"]["two_active_roller_cases"] == 4
    assert len(report["phase_records"]) == 324
    assert len(detail_rows) == 984

    assert report["current_scene_geometry"]["pin_diameter_mm"] == pytest.approx(7.8885304512)
    assert report["current_scene_geometry"]["bearing_support_span_mm"] == pytest.approx(28.4932452764)
    assert report["current_scene_geometry"]["bearing_is_selected"] is False


def test_only_symmetric_handoff_phase_has_two_active_rollers(source_reports):
    contact, load_path = source_reports
    report, _ = build_audit(contact, load_path)

    for handedness in ("LEFT", "RIGHT"):
        for load_case in ("front_provisional", "rear_provisional"):
            group = report["group_summaries"][f"{handedness}:{load_case}"]
            assert group["phase_case_count"] == 81
            assert group["single_active_roller_case_count"] == 80
            assert group["two_active_roller_case_count"] == 1
            assert group["maximum_active_roller_count"] == 2

    handoff = [
        row for row in report["phase_records"]
        if row["wheel_phase_deg"] == pytest.approx(10.0)
    ]
    assert len(handoff) == 4
    assert all(row["active_roller_count"] == 2 for row in handoff)
    assert all(row["maximum_roller_load_share_percent"] == pytest.approx(50.0, abs=0.01) for row in handoff)


def test_front_single_roller_case_reproduces_current_pin_beam_screen(source_reports):
    contact, load_path = source_reports
    report, _ = build_audit(contact, load_path)

    nominal = report["global_dynamic_factor_sensitivity"]["1.0"]
    assert nominal["maximum_uniform_load_bending_stress_mpa"] == pytest.approx(150.0, abs=0.01)
    assert nominal["maximum_point_load_bound_bending_stress_mpa"] == pytest.approx(275.8, abs=0.1)
    assert nominal["maximum_cartridge_reaction_n"] == pytest.approx(932.98, abs=0.02)
    assert nominal["uniform_worst_case"]["load_case"] == "front_provisional"
    assert nominal["uniform_worst_case"]["roller_load_share_percent"] == pytest.approx(100.0, abs=0.01)


def test_dynamic_load_factors_scale_pin_stresses_and_cartridge_reactions(source_reports):
    contact, load_path = source_reports
    report, _ = build_audit(contact, load_path)
    sensitivity = report["global_dynamic_factor_sensitivity"]

    assert sensitivity["1.5"]["maximum_uniform_load_bending_stress_mpa"] == pytest.approx(
        sensitivity["1.0"]["maximum_uniform_load_bending_stress_mpa"] * 1.5
    )
    assert sensitivity["2.0"]["maximum_point_load_bound_bending_stress_mpa"] == pytest.approx(
        sensitivity["1.0"]["maximum_point_load_bound_bending_stress_mpa"] * 2.0
    )
    assert sensitivity["2.0"]["maximum_cartridge_reaction_n"] == pytest.approx(1865.96, abs=0.02)


def test_reports_must_share_the_same_unchanged_source_scene(source_reports):
    contact, load_path = source_reports
    mismatched = dict(load_path)
    mismatched["source_scene_sha256_before"] = "0" * 64
    with pytest.raises(ValueError, match="same source-scene SHA"):
        build_audit(contact, mismatched)


def test_outputs_explicitly_keep_physical_authorizations_closed(source_reports):
    contact, load_path = source_reports
    report, _ = build_audit(contact, load_path)

    assert all(value is False for value in report["authorizations"].values())
    assert report["beam_model"]["threshold_is_material_allowable"] is False
    assert report["beam_model"]["young_modulus_is_material_selection"] is False

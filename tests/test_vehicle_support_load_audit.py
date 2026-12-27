# SPDX-License-Identifier: Apache-2.0
"""Deterministic audit tests for four-corner vehicle support reactions."""
from __future__ import annotations

import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = runpy.run_path(
    str(ROOT / "simulation/experiments/dynamics/audit_vehicle_support_reactions_v1.py")
)
RESULT = AUDIT["run_audit"]()


def test_vehicle_support_audit_passes_all_load_transfer_checks():
    assert RESULT["scenario_count"] == 18
    assert RESULT["check_count"] == 10
    assert RESULT["passed_checks"] == 10
    assert RESULT["all_checks_passed"] is True


def test_candidate_and_legacy_mass_inputs_remain_separate():
    inputs = RESULT["inputs_and_provenance"]
    assert inputs["candidate_mass_range_kg"] == [1236.0, 1301.0]
    legacy = next(item for item in RESULT["results"]
                  if item["scenario"] == "historical_1600kg_comparison_static")
    assert legacy["mass_kg"] == 1600.0


def test_front_appui_loss_is_not_hidden_as_a_valid_static_solution():
    cases = [item for item in RESULT["results"]
             if item["scenario"] in ("single_support_loss_FL", "single_support_loss_FR")]
    assert len(cases) == 2
    assert all(not item["equilibrium_found"] for item in cases)
    assert all(item["support_margin_m"] < 0.0 for item in cases)


def test_rear_appui_loss_is_reported_as_three_point_equilibrium_not_safe_mode():
    cases = [item for item in RESULT["results"]
             if item["scenario"] in ("single_support_loss_RL", "single_support_loss_RR")]
    assert all(item["equilibrium_found"] for item in cases)
    assert all(len(item["active_supports"]) == 3 for item in cases)
    assert "physical" in " ".join(RESULT["limitations"])

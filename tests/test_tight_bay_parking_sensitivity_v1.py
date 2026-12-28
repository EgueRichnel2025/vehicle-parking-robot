# SPDX-License-Identifier: Apache-2.0
import json

import pytest

pytest.importorskip("mujoco", reason="requires optional MuJoCo physics profile")

from simulation.experiments.parking.audit_tight_bay_parking_envelope_sensitivity_v1 import (
    run_sweep,
    write_results,
)


def test_dimension_sweep_contains_81_cases_and_expected_base_case():
    report = run_sweep(sample_period_s=0.2)
    assert report["sweep_perturbations_m"]["case_count"] == 81
    assert len(report["cases"]) == 81
    assert report["parked_vehicle_count"] == 13
    baseline = next(
        case for case in report["cases"]
        if case["vehicle_length_delta_m"] == 0.0
        and case["vehicle_width_delta_m"] == 0.0
        and case["slot_width_delta_m"] == 0.0
        and case["slot_depth_delta_m"] == 0.0
    )
    assert baseline["minimum_slot_margin_m"] == pytest.approx(0.162)
    assert baseline["minimum_path_margin_to_parked_vehicles_m"] == pytest.approx(0.08108, abs=1e-4)
    assert baseline["screen_passed"]


def test_sweep_exposes_both_passing_and_failing_slot_dimension_cases():
    report = run_sweep(sample_period_s=0.2)
    assert report["summary"]["passed_case_count"] > 0
    assert report["summary"]["failed_case_count"] > 0
    failed = [case for case in report["cases"] if not case["fits_target_slot"]]
    assert failed
    assert all(case["minimum_slot_margin_m"] <= 0.0 for case in failed)
    assert {case["slot_depth_m"] for case in failed} == {4.7}
    assert all(case["vehicle_length_m"] == pytest.approx(4.716) for case in failed)
    assert all(case["clear_of_parked_vehicle_envelopes"] for case in failed)


def test_sensitivity_exports_json_and_csv_with_all_cases(tmp_path):
    json_path, csv_path = write_results(tmp_path, sample_period_s=0.2)
    report = json.loads(json_path.read_text())
    rows = csv_path.read_text().splitlines()
    assert report["sweep_perturbations_m"]["case_count"] == 81
    assert len(rows) == 82
    assert rows[0].startswith("vehicle_length_m,vehicle_width_m,slot_width_m")
    assert "analyst-selected" in " ".join(report["limitations"])

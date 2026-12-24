import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/run_tr24x5_v3_robust_stress_scenarios_v1.py"
SPEC = importlib.util.spec_from_file_location("tr24x5_robust_stress_scenarios", SCRIPT)
STRESS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STRESS)


@pytest.fixture(scope="module")
def results():
    return STRESS.run_scenarios()


def _scenario(results, name):
    return next(item for item in results["scenarios"] if item["scenario"] == name)


def test_stress_suite_is_explicitly_synthetic_and_covers_five_scenarios(results):
    assert results["status"] == "SYNTHETIC_STRESS_SCENARIOS_EXECUTED_REVIEW_REQUIRED"
    assert results["synthetic_only"] is True
    assert results["pair_count_per_scenario"] == 50
    assert results["scenario_count"] == 5
    assert {item["scenario"] for item in results["scenarios"]} == set(STRESS.SCENARIOS)
    assert len(results["summary_rows"]) == 15
    assert all(item["synthetic_only"] for item in results["scenarios"])


def test_baseline_and_previously_observed_mounting_change_support_three_folds(results):
    for scenario_name in ("baseline", "known_mounting_change"):
        scenario = _scenario(results, scenario_name)
        assert scenario["rolling_origin_available"] is True
        assert scenario["rolling_origin_status"] == "ROLLING_ORIGIN_PREDICTION_AVAILABLE_REVIEW_REQUIRED"
        for method in ("ols", "huber", "ransac"):
            metrics = scenario["metrics_by_method"][method]
            assert metrics["available"] is True
            assert metrics["successful_fold_count"] == 3
            assert metrics["out_of_fold_pair_count"] == 10
            assert metrics["rmse_mm"] >= 0.0


def test_quadratic_drift_is_not_automatically_fixed_by_robust_estimators(results):
    scenario = _scenario(results, "quadratic_drift")
    metrics = scenario["metrics_by_method"]
    assert all(metrics[name]["available"] for name in ("ols", "huber", "ransac"))
    # This controlled example intentionally demonstrates that robust loss is
    # not a general cure for systematic model misspecification or drift.
    assert metrics["ols"]["rmse_mm"] < metrics["huber"]["rmse_mm"]
    assert metrics["ols"]["rmse_mm"] < metrics["ransac"]["rmse_mm"]


def test_unseen_setup_state_blocks_only_the_fold_that_cannot_learn_it(results):
    scenario = _scenario(results, "unseen_setup_state")
    assert scenario["rolling_origin_available"] is False
    assert scenario["rolling_origin_status"] == "NOT_COMPUTABLE_ONE_OR_MORE_ROLLING_ORIGIN_FOLDS"
    assert [fold["available"] for fold in scenario["folds"]] == [False, True, True]
    assert "UNSEEN_HOLDOUT_CONFIGURATION_STATE" in scenario["folds"][0]["status"]
    for method in ("huber", "ransac"):
        summary = scenario["metrics_by_method"][method]
        assert summary["available"] is False
        assert summary["successful_fold_count"] == 2
        assert summary["rmse_mm"] is None


def test_single_frame_shock_is_downweighted_and_flagged_without_deleting_pair(results):
    scenario = _scenario(results, "single_frame_shock")
    full = scenario["full_sample_robust_sensitivity"]
    assert "P35" in full["huber_downweighted_pair_ids"]
    assert full["huber_minimum_pair_weight"] < 0.2
    assert "P35" in full["ransac_candidate_non_consensus_pair_ids"]
    metrics = scenario["metrics_by_method"]
    assert metrics["huber"]["rmse_mm"] < metrics["ols"]["rmse_mm"]
    assert metrics["ransac"]["rmse_mm"] < metrics["ols"]["rmse_mm"]
    # The complete ten-pair OOF test suffix remains scored for all methods.
    assert all(metrics[name]["out_of_fold_pair_count"] == 10 for name in ("ols", "huber", "ransac"))

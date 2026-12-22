import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/validate_tr24x5_nu202_loadshare_bevel_loads_v3_artifacts.py"
spec = importlib.util.spec_from_file_location("validate_nu202_loadshare_bevel_v3_artifacts", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


@pytest.fixture(scope="module")
def result():
    return mod.load_result()


def test_saved_v3_artifact_has_expected_scenario_counts(result):
    report = mod.validate(result)
    assert report["scenario_count"] == 384
    assert report["unique_scenario_count"] == 384
    assert report["load_share_group_count"] == 48
    assert report["axial_sign_row_count"] == 96


def test_each_loadshare_group_has_eight_signed_scenarios(result):
    report = mod.validate(result)
    assert report["scenarios_per_group"] == [8]
    assert report["axial_rows_per_group"] == [2]
    assert len(report["distinct_load_share_cases"]) == 12


def test_every_scenario_torque_share_sums_to_one(result):
    for row in result["scenarios"]:
        assert row["left_torque_share"] + row["right_torque_share"] == pytest.approx(1.0)
        assert 0.0 <= row["left_torque_share"] <= 1.0
        assert 0.0 <= row["right_torque_share"] <= 1.0


def test_both_outer_bearing_reactions_are_positive(result):
    for row in result["scenarios"]:
        assert row["support_reactions_N"]["-420.0"]["resultant_radial_N"] > 0.0
        assert row["support_reactions_N"]["-20.0"]["resultant_radial_N"] > 0.0


def test_summary_and_scenario_group_keys_match(result):
    summary = {(r["case_id"], r["load_share_case_id"]) for r in result["load_case_summary"]}
    scenarios = {(r["case_id"], r["load_share_case_id"]) for r in result["scenarios"]}
    axial = {(r["case_id"], r["load_share_case_id"]) for r in result["axial_sign_sweep"]}
    assert summary == scenarios == axial


def test_validation_is_explicitly_not_a_recalculation_or_design_release(result):
    report = mod.validate(result)
    assert report["status"] == "STRUCTURAL_DATA_VALIDATION_ONLY"
    assert len(report["limitations"]) == 3

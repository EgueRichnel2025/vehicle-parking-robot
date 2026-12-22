import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_nu202_eccentricity_threshold_v1.py"
spec = importlib.util.spec_from_file_location("nu202_eccentricity_threshold_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


@pytest.fixture(scope="module")
def data():
    return mod.build()


def row(data, case_id, side):
    return next(
        item for item in data["threshold_rows"]
        if item["case_id"] == case_id and item["loaded_side"] == side
    )


def test_interpolated_crossings_match_discrete_v2_points(data):
    assert row(data, "mujoco_420kg_sf2", "right")["interpolated_eccentricity_at_ratio_1_mm"] == pytest.approx(32.36, abs=0.02)
    assert row(data, "mujoco_420kg_sf2", "left")["interpolated_eccentricity_at_ratio_1_mm"] == pytest.approx(27.71, abs=0.02)
    assert row(data, "mujoco_720kg_sf2", "right")["interpolated_eccentricity_at_ratio_1_mm"] == pytest.approx(66.44, abs=0.02)


def test_720kg_left_crossing_is_not_extrapolated(data):
    result = row(data, "mujoco_720kg_sf2", "left")
    assert result["interpolated_eccentricity_at_ratio_1_mm"] is None
    assert result["largest_evaluated_eccentricity_mm"] == 56.0
    assert result["ratio_at_largest_evaluated_eccentricity"] > 1.0
    assert not result["crossing_bracketed"]


def test_thread_friction_can_reverse_the_nu202_pass_fail_at_28mm(data):
    high = next(r for r in data["thread_friction_sensitivity"] if r["load_share_case_id"] == "right_loaded_high_mu")
    low = next(r for r in data["thread_friction_sensitivity"] if r["load_share_case_id"] == "right_loaded_low_mu")
    assert high["load_eccentricity_mm"] == low["load_eccentricity_mm"] == 28.0
    assert high["nu202_minimum_load_ratio"] < 1.0
    assert low["nu202_minimum_load_ratio"] > 1.0
    assert high["right_torque_share"] > low["right_torque_share"]


def test_output_status_and_limitations_are_explicit(data):
    assert data["status"] == "INTERPOLATED_SCREENING_ESTIMATES_NOT_VALIDATED_LIMITS"
    assert len(data["limitations"]) >= 5
    assert all(r["mu_left"] == 0.12 and r["mu_right"] == 0.12 for r in data["threshold_rows"])


def test_interpolation_returns_none_without_a_bracket():
    assert mod.interpolate_crossing([(0.0, 1.8), (28.0, 1.4), (56.0, 1.1)]) is None
    assert mod.interpolate_crossing([(0.0, 1.2), (28.0, 0.8)]) == pytest.approx(14.0)

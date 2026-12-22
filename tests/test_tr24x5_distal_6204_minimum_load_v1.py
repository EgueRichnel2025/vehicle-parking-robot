import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/sweep_tr24x5_distal_6204_minimum_load_v1.py"
OUT = ROOT / "simulation/results/tr24x5_distal_6204_minimum_load_v1"

spec = importlib.util.spec_from_file_location("distal_6204_minimum_load_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_minimum_load_formula_matches_prior_300rpm_15cst_reference():
    assert mod.deep_groove_minimum_load_n(
        300.0, 15.0, kr=0.025, mean_diameter_mm=33.5
    ) == pytest.approx(7.647, abs=0.002)


def test_viscosity_and_speed_inversions_reproduce_the_same_limit():
    viscosity_limit = mod.maximum_allowable_viscosity_mm2_s(
        640.38, 8.0, kr=0.025, mean_diameter_mm=33.5
    )
    speed_limit = mod.maximum_allowable_speed_rpm(
        15.0, 8.0, kr=0.025, mean_diameter_mm=33.5
    )
    assert viscosity_limit == pytest.approx(7.5189, rel=1e-4)
    assert speed_limit == pytest.approx(320.81, rel=1e-3)


def test_minimum_load_increases_with_speed_and_viscosity():
    low = mod.deep_groove_minimum_load_n(300, 10, kr=0.025, mean_diameter_mm=33.5)
    high_speed = mod.deep_groove_minimum_load_n(600, 10, kr=0.025, mean_diameter_mm=33.5)
    high_viscosity = mod.deep_groove_minimum_load_n(300, 20, kr=0.025, mean_diameter_mm=33.5)
    assert high_speed > low
    assert high_viscosity > low


def test_eight_second_baseline_fails_at_10_and_15cst_on_peak_speed():
    data = mod.build()
    baseline = data["baseline_8s_screen"]
    assert baseline["mean_speed_rpm"] == pytest.approx(426.92)
    assert baseline["peak_speed_rpm"] == pytest.approx(640.38)
    assert baseline["max_viscosity_at_peak_speed_mm2_s"] == pytest.approx(7.5189, rel=1e-4)
    assert baseline["6204_minimum_load_at_10cSt_peak_N"] > 8.0
    assert baseline["6204_minimum_load_at_15cSt_peak_N"] > 8.0


def test_slower_smoothstep_trajectory_can_reach_minimum_load_at_15cst():
    data = mod.build()
    row_8s = next(row for row in data["viscosity_speed_matrix"] if row["lift_time_s"] == 8.0 and row["viscosity_mm2_s"] == 15.0)
    row_20s = next(row for row in data["viscosity_speed_matrix"] if row["lift_time_s"] == 20.0 and row["viscosity_mm2_s"] == 15.0)
    assert row_8s["meets_minimum_at_peak"] is False
    assert row_20s["meets_minimum_at_peak"] is True


def test_nu204_distal_candidate_remains_far_below_minimum_load():
    baseline = mod.build()["baseline_8s_screen"]
    assert baseline["NU204_actual_over_minimum_at_peak"] < 0.08
    assert baseline["NU204_minimum_load_at_peak_speed_N"] > 100.0


def test_invalid_inputs_are_rejected():
    with pytest.raises(ValueError):
        mod.deep_groove_minimum_load_n(300, 0, kr=0.025, mean_diameter_mm=33.5)
    with pytest.raises(ValueError):
        mod.maximum_allowable_speed_rpm(15, 8, kr=0, mean_diameter_mm=33.5)


def test_output_files_are_written():
    data = mod.build()
    mod.write_outputs(data)
    assert (OUT / "tr24x5_distal_6204_minimum_load_v1.json").is_file()
    assert (OUT / "lift_time_sensitivity.csv").is_file()
    assert (OUT / "viscosity_speed_matrix.csv").is_file()

import importlib.util
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/sweep_tr24x5_motor_reduction_ratio_v1.py"
OUT = ROOT / "simulation/results/tr24x5_motor_reduction_ratio_v1"

spec = importlib.util.spec_from_file_location("motor_reduction_ratio_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def get_row(data, case_id, ratio):
    return next(row for row in data["ratio_sweep"] if row["case_id"] == case_id and row["reduction_ratio"] == ratio)


def test_kinematic_ratios_are_derived_from_8_second_screw_speed():
    data = mod.build()
    ref = data["reference"]
    assert ref["screw_mean_speed_rpm"] == 426.92
    assert ref["screw_peak_speed_rpm"] == 640.38
    assert ref["ratio_to_place_motor_at_1500rpm_at_screw_peak"] == pytest.approx(2.3423592, rel=1e-7)
    assert ref["ratio_to_place_motor_at_1500rpm_at_screw_mean"] == pytest.approx(3.5135388, rel=1e-7)


def test_2_to_1_reproduces_existing_420_and_720kg_mujo_co_cases():
    data = mod.build()
    low = get_row(data, "mujoco_420kg_sf2", 2.0)
    design = get_row(data, "mujoco_720kg_sf2", 2.0)
    assert low["motor_required_peak_torque_Nm"] == pytest.approx(2.27117647, rel=1e-7)
    assert low["motor_peak_power_W"] == pytest.approx(304.6122, rel=1e-6)
    assert design["motor_required_peak_torque_Nm"] == pytest.approx(3.30394118, rel=1e-7)
    assert design["motor_peak_power_W"] == pytest.approx(443.1275, rel=1e-6)
    assert low["reference_motor_torque_margin_percent_if_speed_ok"] > 40
    assert design["reference_motor_torque_margin_percent_if_speed_ok"] < 0


def test_uncalibrated_damping_case_exceeds_reference_motor_power():
    data = mod.build()
    row = get_row(data, "mujoco_720kg_damping002_sf2", 2.0)
    assert row["motor_required_peak_torque_Nm"] == pytest.approx(6.4597647, rel=1e-7)
    assert row["motor_peak_power_W"] == pytest.approx(866.3893, rel=1e-6)
    assert row["reference_motor_power_margin_percent"] < -42


def test_analytical_worst_arm_case_is_kept_separate_without_motor_sf():
    data = mod.build()
    case = next(c for c in data["load_cases"] if c["case_id"] == "analytical_worst_arm_pair_no_motor_sf")
    row = get_row(data, case["case_id"], 2.0)
    assert case["pair_output_torque_Nm"] == pytest.approx(6.8458436177, rel=1e-9)
    assert "no additional motor service factor" in case["service_factor_status"]
    assert row["motor_required_peak_torque_Nm"] == pytest.approx(4.02696683, rel=1e-7)
    assert row["motor_peak_power_W"] == pytest.approx(540.1003, rel=1e-6)


def test_2342_ratio_places_peak_near_1500rpm_and_improves_720kg_baseline_margin():
    data = mod.build()
    row = get_row(data, "mujoco_720kg_sf2", 2.342)
    assert row["motor_peak_speed_rpm"] == pytest.approx(1499.76996, abs=0.02)
    assert row["reference_500W_1500rpm_speed_ok"] is True
    assert row["motor_required_peak_torque_Nm"] == pytest.approx(2.8217, rel=2e-4)
    assert row["reference_motor_torque_margin_percent_if_speed_ok"] > 11
    assert row["reference_motor_power_margin_percent"] > 11


def test_ratios_above_speed_limit_are_not_given_extrapolated_motor_torque_margin():
    data = mod.build()
    row = get_row(data, "mujoco_720kg_sf2", 2.5)
    assert row["motor_peak_speed_rpm"] > 1500
    assert row["reference_500W_1500rpm_speed_ok"] is False
    assert row["reference_motor_torque_margin_percent_if_speed_ok"] is None
    twenty = get_row(data, "analytical_worst_arm_pair_no_motor_sf", 20.0)
    assert twenty["motor_peak_speed_rpm"] == pytest.approx(12807.6)


def test_gear_ratio_changes_torque_speed_but_not_peak_power_for_fixed_case():
    data = mod.build()
    rows = [row for row in data["ratio_sweep"] if row["case_id"] == "mujoco_720kg_sf2"]
    powers = [row["motor_peak_power_W"] for row in rows]
    assert max(powers) - min(powers) < 1e-9
    for row in rows:
        assert math.isclose(
            row["motor_required_peak_torque_Nm"] * row["motor_peak_speed_rpm"] * 2 * math.pi / 60,
            row["motor_peak_power_W"],
            rel_tol=1e-10,
        )


def test_output_and_model_discrepancy_notes_are_explicit():
    data = mod.build()
    mod.write_outputs(data)
    assert (OUT / "tr24x5_motor_reduction_ratio_v1.json").is_file()
    assert (OUT / "motor_ratio_sweep.csv").is_file()
    notes = " ".join(data["interpretation"]).lower()
    assert "must not be blended" in notes
    assert "analytical" in notes
    limitations = " ".join(data["limitations"]).lower()
    assert "no commercial motor curve" in limitations
    assert "no supplier selection" in limitations

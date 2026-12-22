import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_nu202_signed_bevel_loads_v2.py"
OUT = ROOT / "simulation/results/tr24x5_nu202_signed_bevel_loads_v2"

spec = importlib.util.spec_from_file_location("nu202_signed_bevel_loads_v2", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


@pytest.fixture(scope="module")
def data():
    return mod.build()


def test_scenario_sweep_covers_all_load_split_direction_and_radial_sign_combinations(data):
    assert len(data["scenarios"]) == 96
    assert data["parameters"]["scenario_count"] == 96
    assert len(data["axial_sign_sweep"]) == 24


def test_lateral_pinion_thrusts_cancel_at_equal_split_and_follow_mirrored_pinions(data):
    rows = [
        r for r in data["axial_sign_sweep"]
        if r["case_id"] == "mujoco_420kg_sf2"
        and r["left_torque_share"] == 0.5
        and r["right_torque_share"] == 0.5
    ]
    assert len(rows) == 2
    for row in rows:
        assert row["left_pinion_axial_force_signed_X_N"] == pytest.approx(
            -row["right_pinion_axial_force_signed_X_N"]
        )
        assert abs(row["total_axial_force_on_crossshaft_signed_N"]) == pytest.approx(
            abs(row["central_gear_axial_force_signed_X_N"])
        )


def test_unequal_torque_split_creates_predictable_residual_lateral_thrust(data):
    rows = [
        r for r in data["axial_sign_sweep"]
        if r["case_id"] == "mujoco_420kg_sf2"
        and r["left_torque_share"] == 0.6
        and r["right_torque_share"] == 0.4
    ]
    assert len(rows) == 2
    for row in rows:
        residual = (
            row["left_pinion_axial_force_signed_X_N"]
            + row["right_pinion_axial_force_signed_X_N"]
        )
        assert abs(residual) > 0
        expected = 0.4 * 8.715  # 60/40 versus the equal-share base pinion thrust.
        assert abs(residual) == pytest.approx(expected, rel=0.02)


def test_motor_reversal_changes_tangential_loads_but_not_radial_loads(data):
    positive = next(
        r for r in data["scenarios"]
        if r["case_id"] == "mujoco_420kg_sf2"
        and r["left_torque_share"] == 0.5 and r["right_torque_share"] == 0.5
        and r["side_radial_force_sign_Y"] == 1
        and r["central_radial_force_sign_Y"] == -1
        and r["drive_sense"] == 1
    )
    negative = next(r for r in data["scenarios"] if r["scenario_id"] == positive["scenario_id"].replace("D+1", "D-1"))
    assert positive["force_component_basis"]["radial_plane_loads_Y_N"] == negative["force_component_basis"]["radial_plane_loads_Y_N"]
    for x, force in positive["force_component_basis"]["tangential_plane_loads_Z_N"].items():
        assert negative["force_component_basis"]["tangential_plane_loads_Z_N"][x] == pytest.approx(-force)


def test_unequal_load_share_can_break_the_nu202_minimum_load_screen(data):
    rows = {
        (r["case_id"], r["left_torque_share"], r["right_torque_share"]): r
        for r in data["load_case_summary"]
    }
    assert rows[("mujoco_420kg_sf2", 0.5, 0.5)]["all_orientation_cases_meet_nu202_minimum"]
    assert not rows[("mujoco_420kg_sf2", 0.6, 0.4)]["all_orientation_cases_meet_nu202_minimum"]
    assert rows[("mujoco_720kg_sf2", 0.7, 0.3)]["worst_nu202_minimum_load_ratio"] > 1.0


def test_critical_root_stress_is_reported_for_each_torque_split(data):
    rows = [r for r in data["load_case_summary"] if r["case_id"] == "analytical_worst_arm"]
    assert len(rows) == 3
    assert rows[0]["maximum_root_vm_MPa_at_Kts3"] > 0
    assert rows[2]["maximum_root_vm_MPa_at_Kts3"] > rows[0]["maximum_root_vm_MPa_at_Kts3"]
    for row in rows:
        assert row["critical_root_x_mm"] is not None


def test_outputs_are_written_and_preserve_force_sign_envelope(data):
    mod.write_outputs(data)
    path = OUT / "tr24x5_nu202_signed_bevel_loads_v2.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["status"] == data["status"]
    assert len(saved["scenarios"]) == 96
    assert (OUT / "signed_bevel_load_case_summary_v2.csv").is_file()
    assert (OUT / "signed_bevel_axial_sign_sweep_v2.csv").is_file()
    assert (OUT / "signed_bevel_orientation_scenarios_v2.csv").is_file()

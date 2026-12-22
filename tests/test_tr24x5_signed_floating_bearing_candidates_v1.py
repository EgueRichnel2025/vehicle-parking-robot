import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_signed_floating_bearing_candidates_v1.py"
OUT = ROOT / "simulation/results/tr24x5_signed_floating_bearing_candidates_v1"

spec = importlib.util.spec_from_file_location("signed_floating_bearing_candidates_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


@pytest.fixture(scope="module")
def data():
    return mod.build()


def summary(data, case_id, left_share):
    return next(r for r in data["load_case_summary"]
                if r["case_id"] == case_id and r["left_torque_share"] == left_share)


def ball_row(data, case_id, left_share, viscosity):
    return next(r for r in data["6204_viscosity_candidate_checks"]
                if r["case_id"] == case_id and r["left_torque_share"] == left_share
                and r["base_oil_viscosity_at_operating_temperature_cSt"] == viscosity)


def roller_row(data, case_id, left_share, bearing_id):
    return next(r for r in data["cylindrical_roller_candidate_checks"]
                if r["case_id"] == case_id and r["left_torque_share"] == left_share
                and r["bearing_id"] == bearing_id)


def test_minimum_load_formulas_match_the_previous_catalogue_screen(data):
    assert data["NU202_minimum_load_reference_N"] == pytest.approx(58.82, abs=0.02)
    assert mod.minimum_load_roller(mod.SPEED_RPM, mod.BEARINGS["SKF_NU_204_ECP"]) == pytest.approx(106.96, abs=0.02)
    assert mod.minimum_load_roller(mod.SPEED_RPM, mod.BEARINGS["SKF_N204_ECP"]) == pytest.approx(85.57, abs=0.02)
    assert mod.minimum_load_6204(mod.SPEED_RPM, 68.0) == pytest.approx(61.38, abs=0.02)


def test_nu202_is_not_robust_to_unequal_420kg_load_sharing(data):
    assert summary(data, "mujoco_420kg_sf2", 0.5)["SKF_NU_202_ECP_passes_all_orientation_cases"]
    assert not summary(data, "mujoco_420kg_sf2", 0.6)["SKF_NU_202_ECP_passes_all_orientation_cases"]
    assert not summary(data, "mujoco_420kg_sf2", 0.7)["SKF_NU_202_ECP_passes_all_orientation_cases"]
    assert summary(data, "mujoco_420kg_sf2", 0.6)["worst_outer_reaction_N"] < 58.82


def test_n204_and_nu204_minimum_loads_are_not_met_at_720kg_70_30(data):
    assert not roller_row(data, "mujoco_720kg_sf2", 0.7, "SKF_N204_ECP")["meets_minimum_load_all_orientation_cases"]
    assert not roller_row(data, "mujoco_720kg_sf2", 0.7, "SKF_NU_204_ECP")["meets_minimum_load_all_orientation_cases"]
    assert roller_row(data, "mujoco_720kg_sf2", 0.7, "SKF_NU_202_ECP")["meets_minimum_load_all_orientation_cases"]


def test_6204_minimum_load_depends_on_hot_base_oil_viscosity(data):
    assert ball_row(data, "mujoco_420kg_sf2", 0.5, 68.0)["meets_minimum_load_all_orientation_cases"]
    assert not ball_row(data, "mujoco_420kg_sf2", 0.5, 100.0)["meets_minimum_load_all_orientation_cases"]
    assert ball_row(data, "mujoco_420kg_sf2", 0.6, 46.0)["meets_minimum_load_all_orientation_cases"]
    assert not ball_row(data, "mujoco_420kg_sf2", 0.6, 68.0)["meets_minimum_load_all_orientation_cases"]
    assert not ball_row(data, "mujoco_420kg_sf2", 0.7, 46.0)["meets_minimum_load_all_orientation_cases"]


def test_6204_720kg_70_30_only_passes_at_lower_hot_oil_viscosity(data):
    assert ball_row(data, "mujoco_720kg_sf2", 0.7, 68.0)["meets_minimum_load_all_orientation_cases"]
    assert not ball_row(data, "mujoco_720kg_sf2", 0.7, 100.0)["meets_minimum_load_all_orientation_cases"]


def test_maximum_6204_viscosity_limit_is_monotonic_with_outer_reaction(data):
    values = [summary(data, "mujoco_420kg_sf2", share)["SKF_6204_max_base_oil_viscosity_cSt"] for share in (0.5, 0.6, 0.7)]
    assert values[0] > values[1] > values[2]
    assert values == pytest.approx([87.8, 62.6, 40.4], abs=0.2)


def test_candidate_capacity_ratios_are_reported_as_screens_only(data):
    row = roller_row(data, "mujoco_720kg_sf2", 0.5, "SKF_NU_202_ECP")
    assert row["load_over_C_percent"] < 2.0
    assert row["load_over_C0_percent"] < 2.0
    assert "no bearing" in " ".join(data["limitations"]).lower()


def test_signed_reaction_source_has_all_twelve_case_share_groups(data):
    assert len(data["load_case_summary"]) == 12
    assert len(data["cylindrical_roller_candidate_checks"]) == 36
    assert len(data["6204_viscosity_candidate_checks"]) == 84


def test_output_files_are_written_and_keep_candidate_selection_open():
    result = mod.build()
    mod.write_outputs(result)
    path = OUT / "tr24x5_signed_floating_bearing_candidates_v1.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["status"] == "CORRECTED_SIGNED_REACTION_MINIMUM_LOAD_SCREEN_NO_BEARING_SELECTED"
    assert len(saved["load_case_summary"]) == 12
    assert (OUT / "signed_bearing_load_case_summary_v1.csv").is_file()
    assert (OUT / "signed_cylindrical_roller_checks_v1.csv").is_file()
    assert (OUT / "signed_6204_viscosity_checks_v1.csv").is_file()
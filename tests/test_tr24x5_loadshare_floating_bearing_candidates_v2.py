import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_loadshare_floating_bearing_candidates_v2.py"
OUT = ROOT / "simulation/results/tr24x5_loadshare_floating_bearing_candidates_v2"

spec = importlib.util.spec_from_file_location("loadshare_floating_bearing_v2", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


@pytest.fixture(scope="module")
def data():
    return mod.build()


def row(data, case_id, load_share_case_id):
    return next(
        item for item in data["load_case_summary"]
        if item["case_id"] == case_id
        and item["load_share_case_id"] == load_share_case_id
    )


def test_source_is_eccentricity_and_friction_derived(data):
    assert data["source"].endswith(
        "simulation/results/tr24x5_nu202_loadshare_bevel_loads_v3/tr24x5_nu202_loadshare_bevel_loads_v3.json"
    )
    assert data["status"] == "ECCENTRICITY_FRICTION_DERIVED_REACTION_MINIMUM_LOAD_SCREEN_NO_BEARING_SELECTED"


def test_all_48_loadshare_groups_and_candidate_rows_are_present(data):
    assert len(data["load_case_summary"]) == 48
    assert len(data["cylindrical_roller_candidate_checks"]) == 48 * 3
    assert len(data["6204_viscosity_candidate_checks"]) == 48 * 7
    assert {r["load_share_case_id"] for r in data["load_case_summary"]} == {
        "balanced_centered_mu12",
        "right_loaded_28mm_mu12",
        "left_loaded_28mm_mu12",
        "right_loaded_56mm_mu12",
        "left_loaded_56mm_mu12",
        "right_loaded_84mm_mu12",
        "centered_mu09_mu15",
        "centered_mu08_mu16",
        "right_loaded_high_mu",
        "right_loaded_low_mu",
        "left_loaded_high_mu",
        "left_loaded_low_mu",
    }


def test_centered_420kg_reproduces_signed_v3_nu202_baseline(data):
    result = row(data, "mujoco_420kg_sf2", "balanced_centered_mu12")
    assert result["left_torque_share"] == pytest.approx(0.5)
    assert result["right_torque_share"] == pytest.approx(0.5)
    assert result["worst_outer_reaction_N"] == pytest.approx(72.7902, abs=0.01)
    assert result["SKF_NU_202_ECP_worst_load_ratio"] == pytest.approx(1.2376, abs=0.002)
    assert result["SKF_N204_ECP_worst_load_ratio"] < 1.0
    assert result["SKF_NU_204_ECP_worst_load_ratio"] < 1.0


def test_28mm_eccentricity_direction_changes_nu202_pass_fail(data):
    right = row(data, "mujoco_420kg_sf2", "right_loaded_28mm_mu12")
    left = row(data, "mujoco_420kg_sf2", "left_loaded_28mm_mu12")
    assert right["left_torque_share"] == pytest.approx(0.4039, abs=0.001)
    assert right["SKF_NU_202_ECP_worst_load_ratio"] > 1.0
    assert left["SKF_NU_202_ECP_worst_load_ratio"] < 1.0


def test_56mm_and_84mm_eccentricity_reduce_nu202_minimum_load_margin(data):
    for split_id in ("right_loaded_56mm_mu12", "left_loaded_56mm_mu12", "right_loaded_84mm_mu12"):
        result = row(data, "mujoco_420kg_sf2", split_id)
        assert result["SKF_NU_202_ECP_worst_load_ratio"] < 1.0
    far_right = row(data, "mujoco_720kg_sf2", "right_loaded_84mm_mu12")
    assert far_right["SKF_NU_202_ECP_worst_load_ratio"] < 1.0


def test_thread_friction_scatter_changes_the_loaded_side_share(data):
    high = row(data, "mujoco_420kg_sf2", "right_loaded_high_mu")
    low = row(data, "mujoco_420kg_sf2", "right_loaded_low_mu")
    assert high["right_torque_share"] > 0.66
    assert low["right_torque_share"] < 0.52
    assert high["worst_outer_reaction_N"] < low["worst_outer_reaction_N"]


def test_6204_viscosity_inverse_is_consistent_with_minimum_load_formula():
    speed = mod.SPEED_RPM
    radial_load = 72.7902
    viscosity = mod.max_base_oil_viscosity_for_load(speed, radial_load)
    assert mod.minimum_load_6204(speed, viscosity) == pytest.approx(radial_load, rel=1e-10)


def test_roller_minimum_load_values_match_reference_screen():
    nu202 = mod.minimum_load_roller(mod.SPEED_RPM, mod.BEARINGS["SKF_NU_202_ECP"])
    n204 = mod.minimum_load_roller(mod.SPEED_RPM, mod.BEARINGS["SKF_N204_ECP"])
    nu204 = mod.minimum_load_roller(mod.SPEED_RPM, mod.BEARINGS["SKF_NU_204_ECP"])
    assert nu202 == pytest.approx(58.8152, abs=0.001)
    assert n204 == pytest.approx(85.57, abs=0.1)
    assert nu204 == pytest.approx(106.96, abs=0.1)


def test_output_files_are_written_with_explicit_no_selection_status(data):
    mod.write_outputs(data)
    saved = json.loads((OUT / "tr24x5_loadshare_floating_bearing_candidates_v2.json").read_text(encoding="utf-8"))
    assert saved["status"].endswith("NO_BEARING_SELECTED")
    assert len(saved["load_case_summary"]) == 48
    assert (OUT / "loadshare_bearing_load_case_summary_v2.csv").is_file()
    assert (OUT / "loadshare_cylindrical_roller_checks_v2.csv").is_file()
    assert (OUT / "loadshare_6204_viscosity_checks_v2.csv").is_file()

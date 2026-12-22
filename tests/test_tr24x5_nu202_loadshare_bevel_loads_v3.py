import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_nu202_loadshare_bevel_loads_v3.py"
OUT = ROOT / "simulation/results/tr24x5_nu202_loadshare_bevel_loads_v3"

spec = importlib.util.spec_from_file_location("nu202_loadshare_bevel_v3", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


@pytest.fixture(scope="module")
def data():
    return mod.build()


def summary(data, case_id, split_id):
    return next(r for r in data["load_case_summary"]
                if r["case_id"] == case_id and r["load_share_case_id"] == split_id)


def test_signed_force_sweep_uses_physical_loadshare_cases(data):
    assert len(data["scenarios"]) == 384
    assert data["parameters"]["scenario_count"] == 384
    assert len(data["load_case_summary"]) == 48
    assert len(data["axial_sign_sweep"]) == 96


def test_centered_equal_friction_reproduces_v2_signed_baseline(data):
    row = summary(data, "mujoco_420kg_sf2", "balanced_centered_mu12")
    assert row["left_torque_share"] == pytest.approx(0.5)
    assert row["right_torque_share"] == pytest.approx(0.5)
    assert row["worst_nu202_minimum_load_ratio"] == pytest.approx(1.2376, abs=0.002)
    assert row["maximum_root_vm_MPa_at_Kts3"] == pytest.approx(13.06, abs=0.02)


def test_right_eccentricity_reallocates_torque_to_right_bevel_mesh(data):
    row = summary(data, "mujoco_420kg_sf2", "right_loaded_28mm_mu12")
    assert row["left_torque_share"] == pytest.approx(0.4039, abs=0.001)
    assert row["right_torque_share"] == pytest.approx(0.5961, abs=0.001)
    assert row["maximum_support_reaction_N"] > 183.0


def test_direction_of_28mm_eccentricity_changes_critical_bearing_result(data):
    right = summary(data, "mujoco_420kg_sf2", "right_loaded_28mm_mu12")
    left = summary(data, "mujoco_420kg_sf2", "left_loaded_28mm_mu12")
    assert right["worst_nu202_minimum_load_ratio"] > 1.0
    assert left["worst_nu202_minimum_load_ratio"] < 1.0


def test_56mm_eccentricity_breaks_nu202_minimum_load_screen(data):
    right = summary(data, "mujoco_420kg_sf2", "right_loaded_56mm_mu12")
    left = summary(data, "mujoco_420kg_sf2", "left_loaded_56mm_mu12")
    assert right["worst_nu202_minimum_load_ratio"] < 1.0
    assert left["worst_nu202_minimum_load_ratio"] < 1.0


def test_high_friction_on_loaded_side_amplifies_screw_torque_imbalance(data):
    high = summary(data, "mujoco_420kg_sf2", "right_loaded_high_mu")
    low = summary(data, "mujoco_420kg_sf2", "right_loaded_low_mu")
    assert high["right_torque_share"] > 0.66
    assert low["right_torque_share"] < 0.52
    assert high["maximum_root_vm_MPa_at_Kts3"] > low["maximum_root_vm_MPa_at_Kts3"]


def test_reference_payload_mapping_is_explicit(data):
    assert data["parameters"]["payload_reference_by_gear_case_kg"]["mujoco_420kg_sf2"] == 420.0
    assert data["parameters"]["payload_reference_by_gear_case_kg"]["mujoco_720kg_sf2"] == 720.0
    assert data["parameters"]["payload_reference_by_gear_case_kg"]["analytical_worst_arm"] == 720.0


def test_each_scenario_reports_axial_and_radial_resultants(data):
    row = next(r for r in data["scenarios"] if r["case_id"] == "mujoco_720kg_sf2" and r["load_share_case_id"] == "right_loaded_56mm_mu12")
    assert row["central_7204_axial_load_min_over_sign_options_N"] > 0
    assert row["central_7204_axial_load_max_over_sign_options_N"] >= row["central_7204_axial_load_min_over_sign_options_N"]
    assert row["support_reactions_N"]["-420.0"]["resultant_radial_N"] > 0
    assert row["maximum_root_von_mises_MPa_at_Kts3"] > 0


def test_outputs_are_written_and_include_eccentricity_metadata(data):
    mod.write_outputs(data)
    saved = json.loads((OUT / "tr24x5_nu202_loadshare_bevel_loads_v3.json").read_text(encoding="utf-8"))
    assert saved["status"] == "ECCENTRICITY_AND_THREAD_FRICTION_DERIVED_LOAD_SPLITS_WITH_SIGNED_BEVEL_FORCE_ENVELOPE_NOT_DESIGN_RELEASE"
    assert len(saved["scenarios"]) == 384
    assert (OUT / "loadshare_bevel_load_case_summary_v3.csv").is_file()
    assert (OUT / "loadshare_bevel_axial_sign_sweep_v3.csv").is_file()
    assert (OUT / "loadshare_bevel_orientation_scenarios_v3.csv").is_file()
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_twin_screw_loadshare_v1.py"
OUT = ROOT / "simulation/results/tr24x5_twin_screw_loadshare_v1"

spec = importlib.util.spec_from_file_location("twin_screw_loadshare_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def split(payload, case_id):
    data = mod.build()
    return next(r for r in data["selected_gear_load_split_cases"]
                if r["payload_mass_kg"] == payload and r["case_id"] == case_id)


def test_support_reactions_balance_payload_and_centered_mechanism_mass():
    row = mod.support_reactions(420.0, 28.0)
    assert row["left_vertical_reaction_N"] + row["right_vertical_reaction_N"] == pytest.approx((420.0 + 17.1) * 9.81)


def test_centered_420kg_static_screw_torque_reproduces_legacy_analytical_check():
    row = split(420.0, "balanced_centered_mu12")
    assert row["left_screw_thread_torque_Nm"] == pytest.approx(0.6388459, rel=1e-6)
    assert row["right_screw_thread_torque_Nm"] == pytest.approx(row["left_screw_thread_torque_Nm"])


def test_centered_720kg_static_screw_torque_reproduces_legacy_analytical_check():
    row = split(720.0, "balanced_centered_mu12")
    assert row["left_screw_thread_torque_Nm"] == pytest.approx(1.0773126, rel=1e-6)
    assert row["right_screw_thread_torque_Nm"] == pytest.approx(row["left_screw_thread_torque_Nm"])


def test_28mm_offset_produces_about_a_60_40_vertical_and_torque_split():
    row = split(420.0, "right_loaded_28mm_mu12")
    assert row["left_vertical_share"] == pytest.approx(0.4039, abs=0.001)
    assert row["right_vertical_share"] == pytest.approx(0.5961, abs=0.001)
    assert row["right_screw_torque_share"] == pytest.approx(0.5961, abs=0.001)


def test_56mm_offset_produces_about_a_70_30_vertical_and_torque_split():
    row = split(720.0, "right_loaded_56mm_mu12")
    assert row["right_screw_torque_share"] == pytest.approx(0.6954, abs=0.001)


def test_tire_edge_eccentricity_remains_inside_two_support_contact_cone():
    row = mod.support_reactions(720.0, 97.5)
    assert row["left_vertical_reaction_N"] > 0
    assert row["right_vertical_reaction_N"] > 0
    assert row["right_vertical_share"] < 1


def test_thread_friction_scatter_can_skew_torque_with_centered_payload():
    row = split(420.0, "centered_mu08_mu16")
    assert row["left_vertical_share"] == pytest.approx(0.5)
    assert row["right_screw_torque_share"] == pytest.approx(0.605, abs=0.001)
    assert row["right_screw_torque_share"] > row["right_vertical_share"]


def test_friction_on_loaded_side_can_amplify_or_compensate_eccentricity():
    high = split(420.0, "right_loaded_high_mu")
    low = split(420.0, "right_loaded_low_mu")
    assert high["right_screw_torque_share"] > low["right_screw_torque_share"]
    assert high["right_screw_torque_share"] == pytest.approx(0.6697, abs=0.001)
    assert low["right_screw_torque_share"] == pytest.approx(0.5178, abs=0.001)


def test_legacy_muJoCo_symmetry_is_explicitly_not_treated_as_proof_of_common_shaft_split():
    data = mod.build()
    assert data["dynamic_model_reference"]["420kg_recorded_symmetry"]["maximum_left_right_ideal_thread_torque_imbalance_percent"] == 0.0
    note = data["dynamic_model_reference"]["420kg_recorded_symmetry"]["model_symmetry_note"]
    assert "not a mechanical common-shaft torque-sharing model" in note


def test_selected_load_share_cases_exist_for_both_corner_payloads():
    data = mod.build()
    assert len(data["selected_gear_load_split_cases"]) == 24
    assert {r["payload_mass_kg"] for r in data["selected_gear_load_split_cases"]} == {420.0, 720.0}


def test_outputs_are_written_and_preserve_static_model_validation():
    data = mod.build()
    mod.write_outputs(data)
    saved = json.loads((OUT / "tr24x5_twin_screw_loadshare_v1.json").read_text(encoding="utf-8"))
    assert saved["status"] == "REDUCED_STATIC_LOAD_ECCENTRICITY_AND_THREAD_FRICTION_SENSITIVITY_NOT_MEASURED_LOAD_SHARING"
    assert abs(saved["baseline_validation"]["420kg_static_torque_model_difference_percent_vs_existing_analytical_static"]) < 0.1
    assert (OUT / "eccentricity_load_share_sweep_v1.csv").is_file()
    assert (OUT / "thread_friction_scatter_sweep_v1.csv").is_file()
    assert (OUT / "selected_gear_load_split_cases_v1.csv").is_file()
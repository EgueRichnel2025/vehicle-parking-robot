import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/compare_tr24x5_crossshaft_floating_bearings_v1.py"
OUT = ROOT / "simulation/results/tr24x5_crossshaft_floating_bearings_v1"

spec = importlib.util.spec_from_file_location("floating_bearings_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def get_case(data, case_id):
    return next(row for row in data["load_cases"] if row["case_id"] == case_id)


def test_6204_minimum_load_formula_matches_reference_screen_at_68_cst():
    assert mod.minimum_load_6204(1504.893, 68.0) == pytest.approx(61.38, rel=2e-3)


def test_6204_minimum_load_increases_with_base_oil_viscosity_and_speed():
    low = mod.minimum_load_6204(1000.0, 46.0)
    high_viscosity = mod.minimum_load_6204(1000.0, 100.0)
    high_speed = mod.minimum_load_6204(2000.0, 46.0)
    assert high_viscosity > low
    assert high_speed > low


def test_invalid_viscosity_is_rejected():
    with pytest.raises(ValueError):
        mod.minimum_load_6204(1500.0, 0.0)


def test_inverted_viscosity_limit_reproduces_design_cases():
    data = mod.build()
    assert get_case(data, "mujoco_420kg_sf2")["6204_limiting_max_base_oil_viscosity_cSt"] == pytest.approx(76.6647, rel=1e-5)
    assert get_case(data, "mujoco_720kg_sf2")["6204_limiting_max_base_oil_viscosity_cSt"] == pytest.approx(134.4062, rel=1e-5)


def test_6204_has_same_boundary_envelope_but_lower_catalogue_capacity_than_nu204():
    data = mod.build()["catalogue_candidates"]
    ball = data["SKF_6204"]
    roller = data["SKF_NU204_ECP"]
    assert (ball["d_mm"], ball["D_mm"], ball["B_mm"]) == (20.0, 47.0, 14.0)
    assert (roller["d_mm"], roller["D_mm"], roller["B_mm"]) == (20.0, 47.0, 14.0)
    assert ball["C_N"] == 13500.0
    assert ball["C0_N"] == 6550.0


def test_6204_candidate_passes_68cst_minimum_load_in_420_and_720kg_cases_only_narrowly_for_420kg():
    data = mod.build()
    for cid in ("mujoco_420kg_sf2", "mujoco_720kg_sf2"):
        row = get_case(data, cid)
        assert row["6204_limiting_max_base_oil_viscosity_cSt"] > 68.0
    row = get_case(data, "mujoco_420kg_sf2")
    assert row["6204_limiting_max_base_oil_viscosity_cSt"] < 80.0


def test_6204_candidate_fails_150cst_for_720kg_design_case():
    speed = 1504.893
    minimum = mod.minimum_load_6204(speed, 150.0)
    data = mod.build()
    row = get_case(data, "mujoco_720kg_sf2")
    assert minimum > row["left_radial_reaction_N"]
    assert minimum > row["right_radial_reaction_N"]


def test_nu204_minimum_load_screen_is_preserved_for_comparison():
    data = mod.build()
    row = get_case(data, "mujoco_720kg_sf2")
    assert row["SKF_NU204_minimum_load_N"] == pytest.approx(106.96320413, rel=1e-8)
    assert row["NU204_meets_minimum_load_both_ends"] is False


def test_floating_fit_creep_and_fretting_are_explicit_open_items():
    limitations = " ".join(mod.build()["limitations"]).lower()
    assert "creep" in limitations
    assert "fretting" in limitations
    assert "sliding ring fit" in limitations


def test_output_files_and_preliminary_status_are_explicit():
    data = mod.build()
    mod.write_outputs(data)
    assert data["status"] == "PRELIMINARY_CANDIDATE_SCREEN_NOT_BEARING_SELECTION"
    assert (OUT / "tr24x5_crossshaft_floating_bearings_v1.json").is_file()
    assert (OUT / "bearing_candidate_comparison_v1.csv").is_file()
    assert (OUT / "6204_minimum_load_viscosity_sweep_v1.csv").is_file()

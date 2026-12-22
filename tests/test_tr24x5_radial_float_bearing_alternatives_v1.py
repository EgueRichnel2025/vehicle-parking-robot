import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/compare_tr24x5_radial_float_bearing_alternatives_v1.py"
OUT = ROOT / "simulation/results/tr24x5_radial_float_bearing_alternatives_v1"

spec = importlib.util.spec_from_file_location("radial_float_bearing_alternatives_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def case_rows(data, bearing_id, case_id):
    return [r for r in data["cylindrical_roller_minimum_load_screen"]
            if r["bearing_id"] == bearing_id and r["case_id"] == case_id]


def test_n204_and_nu204_share_the_same_nominal_boundary_envelope():
    data = mod.build()["candidate_catalogue_data"]
    nu, n = data["SKF_NU_204_ECP"], data["SKF_N_204_ECP"]
    assert (nu["d_mm"], nu["D_mm"], nu["B_mm"]) == (20.0, 47.0, 14.0)
    assert (n["d_mm"], n["D_mm"], n["B_mm"]) == (20.0, 47.0, 14.0)


def test_n204_minimum_load_is_lower_than_nu204_at_the_v3_speed():
    summary = mod.build()["summary"]
    assert summary["NU204_minimum_load_N"] == pytest.approx(106.9632, rel=1e-5)
    assert summary["N204_minimum_load_N"] == pytest.approx(85.5706, rel=1e-5)
    assert summary["N204_minimum_load_reduction_vs_NU204_percent"] == pytest.approx(20.0, rel=1e-3)


def test_n204_passes_720kg_nominal_case_but_fails_420kg_nominal_case():
    summary = mod.build()["summary"]
    assert summary["N204_meets_both_ends_420kg"] is False
    assert summary["N204_meets_both_ends_720kg"] is True
    rows_420 = case_rows(mod.build(), "SKF_N_204_ECP", "mujoco_420kg_sf2")
    rows_720 = case_rows(mod.build(), "SKF_N_204_ECP", "mujoco_720kg_sf2")
    assert len(rows_420) == 2 and all(not r["meets_minimum_load"] for r in rows_420)
    assert len(rows_720) == 2 and all(r["meets_minimum_load"] for r in rows_720)


def test_n204_has_internal_axial_float_and_different_flange_orientation():
    data = mod.build()["candidate_catalogue_data"]["SKF_N_204_ECP"]
    assert "internal, both directions" in data["axial_float"]
    assert "inner ring has two flanges" in data["retention"]


def test_6204_minimum_load_is_viscosity_dependent_and_can_pass_420kg_at_68cst():
    rows = mod.build()["6204_viscosity_sweep"]
    relevant = [r for r in rows if r["case_id"] == "mujoco_420kg_sf2"
                and r["base_oil_viscosity_cSt_at_operating_temperature"] == 68.0]
    assert len(relevant) == 2
    assert all(r["meets_minimum_load"] for r in relevant)


def test_6204_fails_420kg_at_100cst_but_passes_720kg_at_100cst():
    rows = mod.build()["6204_viscosity_sweep"]
    for case_id, expected in (("mujoco_420kg_sf2", False), ("mujoco_720kg_sf2", True)):
        relevant = [r for r in rows if r["case_id"] == case_id
                    and r["base_oil_viscosity_cSt_at_operating_temperature"] == 100.0]
        assert len(relevant) == 2
        assert all(r["meets_minimum_load"] is expected for r in relevant)


def test_candidate_architectures_distinguish_internal_float_from_sliding_housing_float():
    data = mod.build()["candidate_catalogue_data"]
    assert "internal" in data["SKF_N_204_ECP"]["axial_float"]
    assert "sliding in its seat" in data["SKF_6204"]["axial_float"]


def test_reversing_load_and_cartridge_concept_are_explicitly_open():
    data = mod.build()
    assert "Reversing" in data["design_interpretation"][3]
    assert "not yet sized" in data["design_interpretation"][4]


def test_output_files_are_written():
    data = mod.build()
    mod.write_outputs(data)
    assert (OUT / "tr24x5_radial_float_bearing_alternatives_v1.json").is_file()
    assert (OUT / "cylindrical_roller_minimum_load_comparison_v1.csv").is_file()
    assert (OUT / "6204_viscosity_load_comparison_v1.csv").is_file()

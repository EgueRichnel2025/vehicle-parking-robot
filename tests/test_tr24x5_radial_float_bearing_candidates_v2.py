import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/compare_tr24x5_radial_float_bearing_candidates_v2.py"
OUT = ROOT / "simulation/results/tr24x5_radial_float_bearing_candidates_v2"

spec = importlib.util.spec_from_file_location("radial_float_bearing_candidates_v2", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_nu202_catalogue_dimensions_and_ratings_are_smaller_than_nu204():
    bearings = mod.build()["catalogue_candidates"]
    nu202, nu204 = bearings["SKF_NU_202_ECP"], bearings["SKF_NU_204_ECP"]
    assert (nu202["d_mm"], nu202["D_mm"], nu202["B_mm"]) == (15.0, 35.0, 11.0)
    assert nu202["C_N"] == 12500.0
    assert nu202["C0_N"] == 10200.0
    assert nu202["C_N"] < nu204["C_N"]
    assert nu202["C0_N"] < nu204["C0_N"]


def test_nu202_minimum_load_formula_result_is_58_8_n_at_v3_speed():
    data = mod.build()
    assert data["summary"]["NU202_minimum_load_N"] == pytest.approx(58.81516, rel=1e-6)


def test_nu202_meets_all_four_existing_load_cases_but_420kg_margin_is_small():
    summary = mod.build()["summary"]
    assert summary["NU202_meets_420kg_both_ends"] is True
    assert summary["NU202_meets_720kg_both_ends"] is True
    assert summary["NU202_meets_all_existing_load_cases"] is True
    assert summary["NU202_margin_420kg_right_end_ratio"] == pytest.approx(1.1305, rel=1e-3)


def test_nu202_maximum_current_radial_load_is_small_relative_to_catalogue_capacity():
    summary = mod.build()["summary"]
    assert summary["NU202_max_load_over_C_percent"] == pytest.approx(1.5427, rel=1e-3)
    assert summary["NU202_max_load_over_C0_percent"] < 2.0
    assert summary["NU202_max_load_over_Pu_percent"] < 16.0


def test_nu202_requires_a_15mm_journal_and_11mm_bearing_width():
    impact = mod.build()["NU202_geometry_impact"]
    assert impact["current_crossshaft_core_diameter_mm"] == 18.0
    assert impact["NU202_journal_nominal_diameter_mm"] == 15.0
    assert impact["NU202_journal_width_mm"] == 11.0
    assert impact["journal_radial_material_removal_mm_per_side_if_machined_from_18mm_core"] == 1.5


def test_nu202_local_diameter_reduction_has_a_significant_section_property_penalty():
    impact = mod.build()["NU202_geometry_impact"]
    assert impact["local_bending_stress_multiplier_vs_18mm_bar_nominal"] == pytest.approx(1.728, rel=1e-6)
    assert impact["local_bending_stiffness_ratio_vs_18mm_bar"] == pytest.approx(0.48225, rel=1e-4)
    assert impact["local_torsional_stiffness_ratio_vs_18mm_bar"] == pytest.approx(0.48225, rel=1e-4)


def test_current_spacer_od25_and_core_shoulder_do_not_meet_nu202_interface_envelope():
    impact = mod.build()["NU202_geometry_impact"]
    assert impact["current_spacer_diameter_outside_NU202_range"] is True
    assert impact["current_core_below_required_shaft_abutment_mm"] is True
    assert impact["spacer_required_range_mm"] == [17.4, 18.4]
    assert impact["shaft_abutment_min_mm"] == 21.0
    assert impact["housing_abutment_max_mm"] == 31.3


def test_nu202_internal_float_is_distinguished_from_6204_sliding_outer_ring_concept():
    data = mod.build()
    nu202 = data["catalogue_candidates"]["SKF_NU_202_ECP"]
    ball = data["catalogue_candidates"]["SKF_6204"]
    assert nu202["axial_float_mm"] == 1.0
    assert "internal float" in nu202["fit_architecture"]
    assert ball["axial_float_mm"] is None
    assert "slide" in ball["fit_architecture"]


def test_output_files_are_written():
    data = mod.build()
    mod.write_outputs(data)
    assert (OUT / "tr24x5_radial_float_bearing_candidates_v2.json").is_file()
    assert (OUT / "radial_roller_minimum_loads_v2.csv").is_file()
    assert (OUT / "6204_viscosity_minimum_loads_v2.csv").is_file()

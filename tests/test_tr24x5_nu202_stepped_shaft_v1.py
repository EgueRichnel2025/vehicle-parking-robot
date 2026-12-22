import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_nu202_stepped_shaft_v1.py"
OUT = ROOT / "simulation/results/tr24x5_nu202_stepped_shaft_screen_v1"

spec = importlib.util.spec_from_file_location("nu202_stepped_shaft_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_nu202_journals_are_inserted_as_11mm_segments_at_the_two_outer_supports():
    data = mod.build()["geometry"]
    assert data["base_shaft_diameter_mm"] == 18.0
    assert data["NU202_end_journal_diameter_mm"] == 15.0
    assert data["NU202_end_journal_width_mm"] == 11.0
    assert data["journal_centres_x_mm"] == [-420.0, -20.0]


def test_step_reduction_increases_nominal_bending_stress_at_same_moment_by_diameter_ratio():
    assert (18.0 / 15.0) ** 3 == pytest.approx(1.728)
    data = mod.build()
    for row in data["load_cases"]:
        assert row["stress_multiplier_15mm_vs18mm_at_same_moment"] == pytest.approx(1.728, rel=1e-6)


def test_variable_section_beam_reproduces_support_reactions_close_to_uniform_baseline():
    data = mod.build()
    for row in data["load_cases"]:
        assert row["maximum_support_reaction_change_N"] < 0.5


def test_nominal_bending_stress_and_von_mises_are_finite_for_all_cases():
    data = mod.build()
    assert len(data["load_cases"]) == 4
    for row in data["load_cases"]:
        assert row["stepped15mm_max_neck_nominal_stress_MPa"] > 0
        assert row["maximum_neck_nominal_von_mises_15mm_MPa"] > row["stepped15mm_max_neck_nominal_stress_MPa"]
        assert row["maximum_neck_resultant_bending_moment_Nm"] > 0
        assert row["maximum_neck_nominal_torsional_shear_15mm_MPa"] > 0
        assert row["branch_torque_Nm"] > 0
        assert row["maximum_neck_x_mm"] in (-425.5, -420.0, -414.5, -25.5, -20.0, -14.5)


def test_torsional_shear_uses_each_branch_torque_and_15mm_diameter():
    data = mod.build()
    for row in data["load_cases"]:
        expected = 16 * row["branch_torque_Nm"] / (3.141592653589793 * (0.015 ** 3)) / 1e6
        assert row["maximum_neck_nominal_torsional_shear_15mm_MPa"] == pytest.approx(expected, rel=1e-8)


def test_maximum_combined_screen_is_reported_for_uncalibrated_damping_case():
    row = next(r for r in mod.build()["load_cases"] if r["case_id"] == "mujoco_720kg_damping002_sf2")
    assert row["maximum_neck_nominal_von_mises_15mm_MPa"] == pytest.approx(11.925, rel=1e-3)


def test_load_model_limits_are_explicit():
    limitations = " ".join(mod.build()["limitations"]).lower()
    assert "stress concentration" in limitations
    assert "fatigue" in limitations
    assert "no cad is modified" in limitations


def test_output_files_are_written():
    data = mod.build()
    mod.write_outputs(data)
    assert (OUT / "tr24x5_nu202_stepped_shaft_screen_v1.json").is_file()
    assert (OUT / "nu202_stepped_shaft_stress_summary_v1.csv").is_file()
    assert (OUT / "nu202_stepped_shaft_stress_samples_v1.csv").is_file()

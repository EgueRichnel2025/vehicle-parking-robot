import importlib.util
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_bearing_load_screen_v2.py"
RESULTS = ROOT / "simulation/results/tr24x5_bearing_load_screen_v2"
REPORT = ROOT / "docs/mechanical/tr24x5-bearing-load-screen-v2.md"

spec = importlib.util.spec_from_file_location("bearing_load_screen_v2", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_beam_reactions_satisfy_vertical_force_equilibrium():
    supports = [-30.0, 30.0]
    reactions = mod.beam_reactions(-50.0, 50.0, supports, {0.0: 100.0},
                                   [(-50.0, 50.0, 20.0)], 20.0)
    assert sum(reactions.values()) == pytest.approx(-102.0, abs=1e-7)


def test_skf_7204_pair_uses_correct_db_o_dynamic_formula():
    result = mod.angular_pair_load(100.0, 1000.0)
    assert result["P_dynamic_N"] == pytest.approx(0.57*100.0 + 0.93*1000.0)
    assert result["Fa_over_Fr"] > 1.1


def test_skf_7204_pair_uses_product_specific_static_factor_y0():
    result = mod.angular_pair_load(100.0, 1000.0)
    assert result["P0_static_N"] == pytest.approx(100.0 + 0.52*1000.0)
    assert result["P0_static_N"] != pytest.approx(100.0 + 1.7*1000.0)


def test_skf_pair_capacity_factors_are_applied():
    result = mod.angular_pair_load(100.0, 50.0)
    assert result["C_pair_N"] == pytest.approx(1.62*14300.0)
    assert result["C0_pair_N"] == pytest.approx(2.0*8150.0)


def test_6204_factors_use_f0_times_axial_load_over_c0():
    assert mod.SKF["6204"]["kr"] == pytest.approx(0.025)
    result = mod.deep_groove_6204(115.0, 70.4770563678)
    assert result["f0_Fa_over_C0"] == pytest.approx(13*70.4770563678/6550)
    assert result["f0_Fa_over_C0"] < 0.172
    assert result["P_dynamic_N"] == pytest.approx(0.56*115.0 + 2.30*70.4770563678)


def test_nu204_minimum_load_formula_varies_with_speed():
    low = mod.nu204_minimum_load(0.0)
    at_300 = mod.nu204_minimum_load(300.0)
    high = mod.nu204_minimum_load(1000.0)
    assert low < at_300 < high
    assert at_300 == pytest.approx(102.1907647059, rel=1e-8)


def test_screw_far_nu204_is_below_minimum_load_screen_at_300rpm():
    data = mod.build()
    far_end = data["reactions"]["screw"]["combined_radial_N"]["240.0"]
    min_load = mod.nu204_minimum_load(300.0)
    assert far_end < min_load
    assert min_load/far_end > 10.0


def test_multi_support_reactions_include_self_weight_planes():
    data = mod.build()
    assert data["shaft_self_weight"]["screw_upper_envelope_mass_kg"] > 1.9
    assert data["reactions"]["screw"]["weight_plane_N"]
    assert data["reactions"]["cross_shaft"]["weight_plane_N"]
    assert data["reactions"]["motor_input"]["weight_plane_N"]


def test_screw_and_cross_shaft_reactions_are_reproducible():
    data = mod.build()
    screw = data["reactions"]["screw"]
    cross = data["reactions"]["cross_shaft"]
    assert screw["combined_radial_N"]["-312.0"] == pytest.approx(359.0513, rel=1e-5)
    assert cross["combined_radial_N"]["-236.0"] == pytest.approx(539.2592, rel=1e-5)


def test_pair_resultants_are_separate_from_individual_support_reactions():
    data = mod.build()
    screw = data["reactions"]["screw"]
    assert screw["7204_pair_external_Fr_N"] < screw["max_individual_7204_Fr_N"]
    assert screw["max_individual_7204_Fr_N"] == pytest.approx(359.0513, rel=1e-5)


def test_outputs_are_generated_and_do_not_claim_life_in_hours():
    data = mod.build()
    mod.write_outputs(data)
    assert (RESULTS/"tr24x5_bearing_load_screen_v2_results.json").is_file()
    assert (RESULTS/"bearing_reactions.csv").is_file()
    assert (RESULTS/"bearing_pair_checks.csv").is_file()
    assert any("No ISO 281 modified life" in item for item in data["limitations"])


def test_catalogue_factors_are_documented_in_report():
    text = REPORT.read_text(encoding="utf-8").lower()
    assert "y₀ = 0,52" in text or "y0 = 0,52" in text or "y0 = 0.52" in text
    assert "f0 fa/c0" in text
    assert "102,2 n" in text
    assert "pas une validation iso 281" in text

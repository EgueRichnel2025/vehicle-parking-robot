import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_bearing_load_screen_v3.py"
OUT = ROOT / "simulation/results/tr24x5_bearing_load_screen_v3"
V2_META = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v2/tr24x5_dual_support_module_v2.json"

spec = importlib.util.spec_from_file_location("bearing_load_screen_v3", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_v3_uses_integrated_v2_cad_gear_plane_and_shaft_spans():
    data = mod.build()
    geometry = data["geometry"]
    assert geometry["screw_root_core_y_bounds_mm"] == [-349.0, 271.0]
    assert geometry["screw_gear_station_y_mm"] == -263.0
    assert geometry["screw_gear_station_v2_mm"] == -290.0
    assert geometry["gear_station_shift_mm"] == 27.0
    assert geometry["motor_input_shaft_y_bounds_mm"] == [-413.0, -263.0]
    assert geometry["motor_input_shaft_length_mm"] == 150.0
    assert geometry["motor_input_gear_station_y_mm"] == -263.0


def test_isolated_screw_gear_station_shift_raises_local_support_reactions():
    data = mod.build()
    isolated = data["comparison_to_v2"]["isolated_gear_station_shift_same_old_span"]
    assert isolated["-326.0"]["old_reaction_at_y_minus290_N"] == pytest.approx(222.350879, rel=1e-6)
    assert isolated["-326.0"]["new_reaction_at_y_minus263_same_old_span_N"] == pytest.approx(429.497387, rel=1e-6)
    assert isolated["-312.0"]["old_reaction_at_y_minus290_N"] == pytest.approx(359.051301, rel=1e-6)
    assert isolated["-312.0"]["new_reaction_at_y_minus263_same_old_span_N"] == pytest.approx(568.611202, rel=1e-6)
    assert isolated["240.0"]["new_reaction_at_y_minus263_same_old_span_N"] == pytest.approx(8.146652, rel=1e-5)


def test_updated_screw_reactions_match_new_cad_geometry():
    reactions = mod.build()["reactions"]["screw"]["combined_radial_N"]
    assert reactions["-326.0"] == pytest.approx(429.455065, rel=1e-6)
    assert reactions["-312.0"] == pytest.approx(568.611005, rel=1e-6)
    assert reactions["240.0"] == pytest.approx(7.948325, rel=1e-6)


def test_external_pair_resultant_is_not_the_maximum_local_support_reaction():
    data = mod.build()
    screw = data["reactions"]["screw"]
    assert screw["7204_pair_external_Fr_N"] == pytest.approx(139.972889, rel=1e-6)
    assert screw["max_individual_7204_Fr_N"] == pytest.approx(568.611005, rel=1e-6)
    assert screw["max_individual_7204_Fr_N"] > 4.0 * screw["7204_pair_external_Fr_N"]
    pair = data["bearing_checks"]["7204_BEGA_DB_O"]["screw_pair"]
    local = data["bearing_checks"]["7204_BEGA_DB_O"]["individual_bearing_conservative_sensitivity_screw"][0]
    assert pair["P_dynamic_N"] == pytest.approx(1418.150886, rel=1e-6)
    assert local["P_dynamic_N"] == pytest.approx(1019.302898, rel=1e-6)


def test_motor_input_overhang_is_recomputed_at_v2_gear_plane():
    data = mod.build()
    reactions = data["reactions"]["motor_input"]["combined_radial_N"]
    assert reactions["-366.0"] == pytest.approx(256.587907, rel=1e-6)
    assert reactions["-312.0"] == pytest.approx(539.349030, rel=1e-6)
    bearing = data["bearing_checks"]["6204_motor_input"]["load_case"]
    assert bearing["P_dynamic_N"] == pytest.approx(305.786458, rel=1e-6)
    assert bearing["s0"] == pytest.approx(25.527314, rel=1e-6)


def test_cross_shaft_reactions_are_unchanged_by_longitudinal_gear_plane_shift():
    data = mod.build()
    reactions = data["reactions"]["cross_shaft"]["combined_radial_N"]
    assert reactions["-420.0"] == pytest.approx(166.276914, rel=1e-6)
    assert reactions["-250.0"] == pytest.approx(303.791527, rel=1e-6)
    assert reactions["-236.0"] == pytest.approx(539.259202, rel=1e-6)
    assert reactions["-20.0"] == pytest.approx(163.851560, rel=1e-6)
    assert data["comparison_to_v2"]["cross_shaft_reaction_model_unchanged"] is True


def test_far_screw_nu204_still_fails_minimum_radial_load_screen():
    data = mod.build()
    far_reaction = data["bearing_checks"]["NU204_ECP"]["radial_loads_N"]["screw_far_end"]
    minimum = mod.base.nu204_minimum_load(300.0)
    assert far_reaction == pytest.approx(7.948325, rel=1e-6)
    assert far_reaction < minimum
    assert minimum == pytest.approx(102.190765, rel=1e-8)


def test_source_metadata_and_load_basis_are_preserved():
    data = mod.build()
    assert data["load_basis"]["screw_thrust_each_N"] == pytest.approx(1403.865062)
    assert data["load_basis"]["screw_torque_each_Nm"] == pytest.approx(3.422921809)
    assert data["source_inputs"]["v2_integrated_assembly_metadata"] == str(V2_META.relative_to(ROOT))
    assert "3.423" in data["method"]["load_basis"]


def test_outputs_are_generated_and_limitations_remain_explicit():
    data = mod.build()
    mod.write_outputs(data)
    assert (OUT / "tr24x5_bearing_load_screen_v3.json").is_file()
    assert (OUT / "bearing_reactions_v3.csv").is_file()
    assert (OUT / "bearing_pair_checks_v3.csv").is_file()
    limitations = " ".join(data["limitations"]).lower()
    assert "bearing stiffness" in limitations
    assert "no skf simpro" in limitations
    assert "no permission to lift" in limitations

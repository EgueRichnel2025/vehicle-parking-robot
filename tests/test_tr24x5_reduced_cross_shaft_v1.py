import importlib.util
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_reduced_cross_shaft_v1.py"
OUT = ROOT / "simulation/results/tr24x5_reduced_cross_shaft_v1"

spec = importlib.util.spec_from_file_location("reduced_cross_shaft_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def get_case(data, case_id):
    return next(row for row in data["load_cases"] if row["case_id"] == case_id)


def test_uses_v3_cross_shaft_geometry_and_original_bearing_stations():
    data = mod.build()
    g = data["V3_geometry"]
    assert g["crossshaft_length_mm"] == 516.5
    assert g["crossshaft_bounds_x_mm"] == [-478.25, 38.25]
    assert g["crossshaft_diameter_mm"] == 18.0
    assert g["crossshaft_supports_x_mm"] == [-420.0, -250.0, -236.0, -20.0]
    assert g["gear_stations_x_mm"] == [-440.0, -220.0, 0.0]
    assert g["output_branch_lengths_mm"] == [220.0, 220.0]
    assert g["lateral_reduction_ratio"] == 2.35
    assert g["central_input_ratio"] == 1.0


def test_analytical_worst_case_cross_shaft_torque_is_divided_by_lateral_reduction():
    data = mod.build()
    case = get_case(data, "analytical_worst_arm")
    expected_branch = 3.422921808847863 / (2.35 * math.sqrt(0.85))
    assert case["crossshaft_branch_torque_Nm"] == pytest.approx(expected_branch, rel=1e-9)
    assert case["crossshaft_total_at_central_input_Nm"] == pytest.approx(2 * expected_branch, rel=1e-9)
    assert case["crossshaft_branch_torque_Nm"] < 3.422921808847863
    assert case["crossshaft_total_at_central_input_Nm"] < 6.845843617695726


def test_720kg_design_case_cross_shaft_support_reactions_reproduce_beam_screen():
    case = get_case(mod.build(), "mujoco_720kg_sf2")
    reactions = case["reactions"]["combined_radial_N"]
    assert reactions["-420.0"] == pytest.approx(98.65726714, rel=1e-8)
    assert reactions["-250.0"] == pytest.approx(119.72673538, rel=1e-8)
    assert reactions["-236.0"] == pytest.approx(199.66535412, rel=1e-8)
    assert reactions["-20.0"] == pytest.approx(96.67470499, rel=1e-8)
    assert case["reactions"]["central_7204_pair_external_Fr_N"] == pytest.approx(79.98649659, rel=1e-8)
    assert case["reactions"]["max_local_7204_radial_reaction_N"] == pytest.approx(199.66535412, rel=1e-8)


def test_axial_thrust_is_bracketed_between_mirror_cancellation_and_worst_sum():
    case = get_case(mod.build(), "mujoco_720kg_sf2")
    loads = case["bearing_checks"]["SKF_7204_BEGA_DB_O_by_axial_case"]
    cancel = loads["mirrored_side_axial_cancel_central_remains"]
    worst = loads["all_mesh_axial_thrusts_worst_aligned"]
    assert cancel["7204_pair_external_Fa_N"] == pytest.approx(26.68792230, rel=1e-8)
    assert worst["7204_pair_external_Fa_N"] == pytest.approx(49.39602924, rel=1e-8)
    assert worst["7204_pair_dynamic_equivalent_P_N"] > cancel["7204_pair_dynamic_equivalent_P_N"]
    assert worst["7204_pair_static_equivalent_P0_N"] > cancel["7204_pair_static_equivalent_P0_N"]


def test_analytical_case_worst_axial_pair_load_and_equivalent_dynamic_load():
    case = get_case(mod.build(), "analytical_worst_arm")
    worst = case["bearing_checks"]["SKF_7204_BEGA_DB_O_by_axial_case"]["all_mesh_axial_thrusts_worst_aligned"]
    assert worst["7204_pair_external_Fr_N"] == pytest.approx(97.44231361, rel=1e-8)
    assert worst["7204_pair_external_Fa_N"] == pytest.approx(60.20572427, rel=1e-8)
    assert worst["7204_pair_dynamic_equivalent_P_N"] == pytest.approx(130.55546196, rel=1e-8)
    assert worst["7204_pair_s0_screen"] == pytest.approx(126.60263967, rel=1e-8)


def test_nu204_end_bearings_fail_minimum_load_in_420_and_720kg_mujoco_cases():
    data = mod.build()
    for case_id in ("mujoco_420kg_sf2", "mujoco_720kg_sf2"):
        screen = get_case(data, case_id)["bearing_checks"]["SKF_NU204_ECP_minimum_load_screen"]
        assert screen["minimum_load_N"] == pytest.approx(106.96320413, rel=1e-8)
        assert screen["meets_minimum_load_at_both_ends"] is False
        assert screen["left_over_minimum_ratio"] < 1.0
        assert screen["right_over_minimum_ratio"] < 1.0


def test_nu204_end_bearings_meet_minimum_load_only_in_heavier_analytical_sensitivities():
    data = mod.build()
    for case_id in ("analytical_worst_arm", "mujoco_720kg_damping002_sf2"):
        screen = get_case(data, case_id)["bearing_checks"]["SKF_NU204_ECP_minimum_load_screen"]
        assert screen["meets_minimum_load_at_both_ends"] is True


def test_18mm_cross_shaft_pure_torsion_is_low_in_analytic_case():
    case = get_case(mod.build(), "analytical_worst_arm")
    torsion = case["torsion_sensitivity_by_shear_modulus"]["79"]
    branch = torsion["branch_torsion_nominal"]
    assert branch["torque_Nm"] == pytest.approx(1.5798638193, rel=1e-8)
    assert branch["length_mm"] == 220.0
    assert branch["nominal_max_shear_MPa"] == pytest.approx(1.37966056, rel=1e-8)
    assert branch["twist_deg"] == pytest.approx(0.024459522, rel=1e-7)
    assert torsion["left_right_relative_screw_linear_phase_error_mm"] == pytest.approx(0.00028911964, rel=1e-7)


def test_central_input_torque_is_pair_sum_but_each_physical_branch_carries_one_branch_torque():
    case = get_case(mod.build(), "analytical_worst_arm")
    torsion = case["torsion_sensitivity_by_shear_modulus"]["79"]
    assert case["crossshaft_total_at_central_input_Nm"] == pytest.approx(2 * case["crossshaft_branch_torque_Nm"])
    central_overhang = torsion["central_16mm_branch_torque_overhang"]
    assert central_overhang["torque_Nm"] == pytest.approx(case["crossshaft_branch_torque_Nm"])
    assert central_overhang["torque_Nm"] < case["crossshaft_total_at_central_input_Nm"]


def test_beam_deflection_is_sampled_on_both_orthogonal_load_planes():
    case = get_case(mod.build(), "mujoco_720kg_sf2")
    d = case["deflection"]
    assert d["gear_plane_max_abs_mm"] == pytest.approx(0.00531012174, rel=1e-7)
    assert d["weight_plane_max_abs_mm"] == pytest.approx(0.000112983687, rel=1e-7)
    assert d["vector_resultant_max_at_sampled_nodes_mm"] == pytest.approx(0.00531132358, rel=1e-7)
    assert d["vector_resultant_max_sampling_x_mm"] == 38.25


def test_damping_sensitivity_is_not_the_nominal_design_load_case():
    data = mod.build()
    nominal = get_case(data, "mujoco_720kg_sf2")
    damping = get_case(data, "mujoco_720kg_damping002_sf2")
    assert damping["crossshaft_branch_torque_Nm"] > nominal["crossshaft_branch_torque_Nm"]
    assert damping["crossshaft_branch_torque_Nm"] == pytest.approx(2.53430161, rel=1e-8)
    assert "damping 0,02" in damping["case_name"].lower()


def test_output_files_and_engineering_limitations_are_explicit():
    data = mod.build()
    mod.write_outputs(data)
    assert (OUT / "tr24x5_reduced_cross_shaft_v1.json").is_file()
    assert (OUT / "crossshaft_reactions_v1.csv").is_file()
    assert (OUT / "crossshaft_torsion_bearing_summary_v1.csv").is_file()
    limitations = " ".join(data["limitations"]).lower()
    assert "bevel orientation" in limitations and "axial thrust directions" in limitations
    assert "uniform ø18 mm" in limitations
    assert "no physical shaft" in limitations

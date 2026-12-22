import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_bevel_ratio_architectures_v1.py"
OUT = ROOT / "simulation/results/tr24x5_bevel_ratio_architectures_v1"

spec = importlib.util.spec_from_file_location("bevel_ratio_architectures_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def get_architecture(data, architecture_id, module):
    return next(x for x in data["architectures"] if x["architecture_id"] == architecture_id and x["module_mm"] == module)


def get_case(architecture, case_id):
    return next(x for x in architecture["load_cases"] if x["case_id"] == case_id)


def test_20_47_bevel_pair_gives_target_ratio_with_small_error():
    data = mod.build()
    assumptions = data["assumptions"]
    assert assumptions["actual_bevel_ratio"] == pytest.approx(2.35)
    assert assumptions["ratio_error_percent"] == pytest.approx(0.3262, abs=1e-4)
    assert assumptions["motor_peak_speed_rpm_at_47_20"] == pytest.approx(1504.893)
    assert assumptions["lift_time_s_if_motor_peak_limited_to_1500rpm"] == pytest.approx(8.026096)


def test_module_15_geometry_and_face_width_fit_current_axial_housings():
    data = mod.build()
    lateral = get_architecture(data, "reduction_at_two_lateral_outputs", 1.5)
    geometry = lateral["geometry_screen"]
    gear = lateral["pitch_pair_geometry"]
    assert gear["face_width_mm"] == 8.0
    assert gear["face_width_mm"] < gear["face_width_limit_mm_cone_distance_over_3"]
    assert gear["pitch_cone_pinion_deg"] == pytest.approx(23.052, abs=0.002)
    assert gear["pitch_cone_gear_deg"] == pytest.approx(66.948, abs=0.002)
    assert gear["approx_outside_diameter_gear_mm"] == pytest.approx(71.6747, rel=1e-6)
    assert geometry["left_pinion_to_cross_NU204_housing_clearance_mm"] == pytest.approx(36.88876, rel=1e-6)
    assert geometry["right_pinion_to_cross_NU204_housing_clearance_mm"] == pytest.approx(36.88876, rel=1e-6)
    assert geometry["large_screw_gear_to_fixed_7204_cartridge_clearance_mm"] == pytest.approx(23.0)
    assert geometry["passes_axial_housing_clearance"] is True


def test_lateral_reduction_distributes_to_two_meshes_and_reduces_peak_lewis_stress():
    data = mod.build()
    central = get_architecture(data, "reduction_at_central_input", 1.5)
    lateral = get_architecture(data, "reduction_at_two_lateral_outputs", 1.5)
    c = get_case(central, "analytical_worst_arm")
    l = get_case(lateral, "analytical_worst_arm")
    central_stress = c["reduction_mesh"]["Lewis_controlling_member_MPa"]
    lateral_stress = l["reduction_mesh"]["Lewis_controlling_member_MPa"]
    assert central_stress == pytest.approx(215.9169, rel=1e-6)
    assert lateral_stress == pytest.approx(99.53276, rel=1e-6)
    assert lateral_stress < 0.5 * central_stress
    assert l["central_1to1_mesh"]["Lewis_controlling_member_MPa"] == pytest.approx(46.63805, rel=1e-6)


def test_lateral_module_15_package_fits_current_foundation_with_crossshaft_extension():
    lateral = get_architecture(mod.build(), "reduction_at_two_lateral_outputs", 1.5)
    geometry = lateral["geometry_screen"]
    assert geometry["side_gear_case_outer_radial_size_mm"] == pytest.approx(79.67467, rel=1e-6)
    assert geometry["side_gear_case_to_current_foundation_top_gap_mm"] == pytest.approx(4.162667, rel=1e-6)
    assert geometry["passes_current_foundation_clearance"] is True
    assert geometry["crossshaft_required_span_mm"] == pytest.approx(510.5)
    assert geometry["crossshaft_end_extension_required_each_mm"] == pytest.approx(7.25)
    assert geometry["requires_crossshaft_extension"] is True


def test_module_2_lateral_pair_has_better_lewis_screen_but_interferes_with_current_foundation():
    lateral = get_architecture(mod.build(), "reduction_at_two_lateral_outputs", 2.0)
    geometry = lateral["geometry_screen"]
    analytic = get_case(lateral, "analytical_worst_arm")
    assert analytic["reduction_mesh"]["Lewis_controlling_member_MPa"] == pytest.approx(41.99038, rel=1e-6)
    assert geometry["side_gear_case_to_current_foundation_top_gap_mm"] == pytest.approx(-7.78311, rel=1e-6)
    assert geometry["foundation_drop_required_for_2mm_case_clearance_mm"] == pytest.approx(9.78311, rel=1e-6)
    assert geometry["crossshaft_end_extension_required_each_mm"] == pytest.approx(19.0)
    assert geometry["passes_axial_housing_clearance"] is True
    assert geometry["passes_current_foundation_clearance"] is False


def test_module_2_central_reduction_interferes_with_motor_input_nu204():
    central = get_architecture(mod.build(), "reduction_at_central_input", 2.0)
    geometry = central["geometry_screen"]
    assert geometry["central_pinion_to_motor_NU204_housing_clearance_mm"] == pytest.approx(-7.361237, rel=1e-6)
    assert geometry["requires_motor_NU204_relocation"] is True
    assert geometry["passes_axial_housing_clearance"] is False


def test_all_architectures_preserve_identical_motor_torque_for_same_ratio_and_total_efficiency():
    data = mod.build()
    values = []
    for architecture in data["architectures"]:
        case = get_case(architecture, "mujoco_720kg_sf2")
        values.append(case["motor_input_torque_Nm_at_peak"])
        assert case["motor_peak_speed_rpm_for_8s_trajectory"] == pytest.approx(1504.893)
        assert case["motor_peak_power_W"] == pytest.approx(443.1275, rel=1e-6)
    assert max(values) - min(values) < 1e-9


def test_motor_torque_and_mesh_loads_are_consistent_in_each_load_case():
    data = mod.build()
    lateral = get_architecture(data, "reduction_at_two_lateral_outputs", 1.5)
    analytic = get_case(lateral, "analytical_worst_arm")
    per_screw = analytic["per_screw_output_torque_Nm"]
    ratio = lateral["ratio"]
    eta = mod.ETA_PER_MESH
    expected_branch = per_screw / (ratio * eta)
    assert analytic["crossshaft_torque_total_Nm"] == pytest.approx(2 * expected_branch)
    assert analytic["motor_input_torque_Nm_at_peak"] == pytest.approx(2 * expected_branch / eta)
    assert analytic["reduction_mesh"]["tangential_tooth_force_N"] == pytest.approx(97.1041648, rel=1e-6)


def test_output_files_and_limitations_are_explicit():
    data = mod.build()
    mod.write_outputs(data)
    assert (OUT / "tr24x5_bevel_ratio_architectures_v1.json").is_file()
    assert (OUT / "bevel_ratio_architecture_loads.csv").is_file()
    limitations = " ".join(data["limitations"]).lower()
    assert "not iso 10300 or agma" in limitations
    assert "cross-shaft to extend" in limitations
    assert "no motor/reducer supplier curve" in limitations

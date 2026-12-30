import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_support_kinematics_v1.json"
CSV = ROOT / "simulation/results/compact_v2_mecanum_roller_support_kinematics_v1.csv"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def variants():
    return {item["id"]: item for item in report()["support_architecture_alternatives"]}


def scene():
    return report()["scene_geometry_audit"]


def test_report_reconciles_source_scene_hashes_and_does_not_modify_scene():
    data = report()
    assert data["status"] == "KINEMATICS_ALTERNATIVES_SCREENED_NOT_SELECTED"
    source_sha = data["source_reports"]["source_scene_sha256"]
    assert len(source_sha) == 64
    assert scene()["source_scene_sha256_before"] == source_sha
    assert scene()["source_scene_sha256_after"] == source_sha
    assert scene()["source_scene_unchanged"] is True


def test_scene_inventory_covers_all_rollers_pins_and_supports():
    data = scene()
    assert data["roller_count"] == 72
    assert data["pin_count"] == 72
    assert data["support_envelope_count"] == 144
    assert data["pin_axial_retention_defined_count"] == 0
    assert data["bearing_selected_count"] == 0
    assert data["all_relevant_meshes_are_study_proxies"] is True


def test_roller_pin_and_support_axes_are_coaxial_in_saved_scene():
    data = scene()
    assert data["roller_pin_axis_minimum_absolute_dot"] > 0.99999
    assert data["roller_pin_maximum_centerline_offset_mm"] < 0.01
    assert data["support_axis_minimum_absolute_dot"] > 0.99999
    assert data["support_maximum_centerline_offset_mm"] < 0.01
    assert data["support_maximum_station_error_mm"] < 0.01


def test_saved_scene_has_parenting_but_no_mechanical_constraints():
    data = scene()
    assert data["parent_mismatch_count"] == 0
    assert data["mechanical_constraint_count"] == 0


def test_phase_contact_distribution_and_load_basis_are_sourced():
    data = report()["source_reports"]
    assert data["phase_scenarios"] == 324
    assert data["single_active_roller_cases"] == 320
    assert data["two_active_roller_handoff_cases"] == 4
    assert math.isclose(data["front_wheel_load_n"], 1865.96032875, abs_tol=1e-8)
    assert math.isclose(data["rear_wheel_load_n"], 1243.9735525, abs_tol=1e-8)
    assert data["load_basis_measured"] is False


def test_internal_plain_bushing_packaging_leaves_central_barrel_and_wall():
    data = report()["internal_roller_shell_packaging_screen"]
    assert math.isclose(data["roller_length_mm"], 25.993245276417486, abs_tol=1e-9)
    assert math.isclose(data["C93200_central_barrel_length_nominal_mm"], 9.993245276417486, abs_tol=1e-9)
    assert math.isclose(data["C93200_central_barrel_length_minimum_mm"], 9.753245276417488, abs_tol=1e-9)
    assert math.isclose(data["C93200_seat_wall_at_max_OD_mm"], 1.996059490175103, abs_tol=1e-9)
    assert data["seat_geometry_or_material_qualified"] is False


def test_internal_hk0810_packaging_is_shorter_and_raceway_is_not_qualified():
    data = report()["internal_roller_shell_packaging_screen"]
    assert math.isclose(data["HK0810_central_barrel_length_remaining_mm"], 5.993245276417486, abs_tol=1e-9)
    assert math.isclose(data["HK0810_seat_wall_at_OD_mm"], 2.0340594901751032, abs_tol=1e-9)
    item = variants()["fixed_axle_internal_INA_HK0810"]
    assert item["shaft_fit_or_raceway_defined"] is False
    assert item["counterbore_or_cup_seat_defined_in_current_CAD"] is False
    assert math.isclose(item["pin_diameter_shortfall_vs_HK0810_Fw_mm"], 0.11146954876720372, abs_tol=1e-9)


def test_c93200_static_pressure_passes_at_1x_and_1p5x_but_fails_at_2x():
    rows = report()["front_load_pressure_sensitivity"]
    by_factor = {row["dynamic_factor"]: row for row in rows}
    assert math.isclose(by_factor[1.0]["c93200_pressure_mpa_conservative"], 14.846206647916237, abs_tol=1e-9)
    assert math.isclose(by_factor[1.5]["c93200_pressure_mpa_conservative"], 22.269309971874357, abs_tol=1e-9)
    assert math.isclose(by_factor[2.0]["c93200_pressure_mpa_conservative"], 29.692413295832473, abs_tol=1e-9)
    assert by_factor[1.0]["c93200_catalog_Pmax_pass"] is True
    assert by_factor[1.5]["c93200_catalog_Pmax_pass"] is True
    assert by_factor[2.0]["c93200_catalog_Pmax_pass"] is False


def test_internal_c93200_four_point_pin_bending_sensitivity_is_present():
    item = variants()["fixed_axle_internal_C93200_sleeves"]
    assert math.isclose(item["bearing_width_mm"], 8.12, abs_tol=1e-12)
    assert math.isclose(item["pin_to_bushing_bore_diametral_clearance_range_mm"][0], 0.08646954876720336, abs_tol=1e-9)
    assert math.isclose(item["pin_to_bushing_bore_diametral_clearance_range_mm"][1], 0.13646954876720407, abs_tol=1e-9)
    rows = {row["dynamic_factor"]: row for row in item["pin_bending_sensitivity"]}
    assert math.isclose(rows[1.0]["maximum_bending_stress_mpa_idealized"], 102.79659234085445, abs_tol=1e-8)
    assert math.isclose(rows[1.5]["maximum_bending_stress_mpa_idealized"], 154.1948885112817, abs_tol=1e-8)
    assert math.isclose(rows[2.0]["maximum_bending_stress_mpa_idealized"], 205.5931846817089, abs_tol=1e-8)
    assert "uniform band load" in item["pin_bending_model"]


def test_internal_hk0810_static_factor_only_passes_nominal_sensitivity():
    item = variants()["fixed_axle_internal_INA_HK0810"]
    rows = {row["dynamic_factor"]: row for row in item["HK0810_static_sensitivities"]}
    assert math.isclose(rows[1.0]["S0"], 4.233744886362178, abs_tol=1e-9)
    assert math.isclose(rows[1.5]["S0"], 2.822496590908118, abs_tol=1e-9)
    assert math.isclose(rows[2.0]["S0"], 2.116872443181089, abs_tol=1e-9)
    assert rows[1.0]["S0_ge_3"] is True
    assert rows[1.5]["S0_ge_3"] is False
    assert rows[2.0]["S0_ge_3"] is False
    assert math.isclose(item["HK0810_catalog"]["Pu_N"], 510.0, abs_tol=1e-12)


def test_fixed_axle_variants_do_not_require_pin_to_roller_torsional_coupling():
    for name in ("fixed_axle_internal_C93200_sleeves", "fixed_axle_internal_INA_HK0810"):
        item = variants()[name]
        assert item["kinematics"]["pin_to_carrier"] == "FIXED"
        assert item["kinematics"]["roller_to_pin"] == "REVOLUTE"
        assert item["kinematics"]["torsional_pin_to_roller_coupling_required"] is False
        assert item["kinematics"]["stationary_pin_carrier_retention_required"] is True


def test_rotating_pin_variant_increases_external_span_and_pin_length():
    item = variants()["rotating_pin_roller_external_C93200_sleeves"]
    assert math.isclose(item["support_span_mm"], 34.61324527641749, abs_tol=1e-9)
    assert math.isclose(item["pin_length_for_1mm_overhang_mm"], 36.61324527641749, abs_tol=1e-9)
    assert math.isclose(item["pin_length_growth_vs_current_mm"], 6.12, abs_tol=1e-9)
    assert math.isclose(item["remaining_axial_margin_at_max_bushing_length_mm"], 0.3711663415825477, abs_tol=1e-9)
    assert item["carrier_full_cylindrical_precision_seat_exists"] is False


def test_rotating_pin_variant_requires_positive_pin_to_roller_coupling():
    item = variants()["rotating_pin_roller_external_C93200_sleeves"]
    assert item["kinematics"]["pin_to_roller"] == "FIXED_TOGETHER"
    assert item["kinematics"]["roller_to_carrier"] == "REVOLUTE"
    assert item["kinematics"]["torsional_pin_to_roller_coupling_required"] is True
    assert item["pin_to_roller_torsional_coupling_defined"] is False
    assert item["rotating_pin_axial_retention_defined"] is False


def test_rotating_pin_bending_sensitivity_exposes_longer_support_span_penalty():
    item = variants()["rotating_pin_roller_external_C93200_sleeves"]
    rows = {row["dynamic_factor"]: row for row in item["bending_sensitivity"]}
    assert math.isclose(rows[1.0]["uniform_load_bending_stress_mpa_idealized"], 209.23871423032296, abs_tol=1e-8)
    assert math.isclose(rows[1.0]["central_point_load_bound_stress_mpa_idealized"], 335.03989305780544, abs_tol=1e-8)


def test_axial_thrust_is_separate_for_every_topology():
    for item in report()["support_architecture_alternatives"]:
        assert item["axial_thrust_solution_defined"] is False
    assert report()["kinematic_interpretation"]["all_variants_require_separate_axial_thrust_location"] is True


def test_no_architecture_selection_or_release_is_authorized():
    data = report()
    assert data["status"] == "KINEMATICS_ALTERNATIVES_SCREENED_NOT_SELECTED"
    assert all(value is False for value in data["authorizations"].values())
    assert data["all_checks_passed"] is True


def test_csv_contains_one_row_for_each_saved_roller():
    with CSV.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 72
    assert len({(row["robot_end"], row["wheel_position"], row["roller_index"]) for row in rows}) == 72
    assert all(abs(float(row["support_neg_thickness_mm"]) - 2.0) < 0.001 for row in rows)
    assert all(abs(float(row["support_pos_thickness_mm"]) - 2.0) < 0.001 for row in rows)

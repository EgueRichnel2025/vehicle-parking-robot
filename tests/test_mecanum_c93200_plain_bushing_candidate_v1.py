import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_c93200_plain_bushing_candidate_v1.json"
CSV = ROOT / "simulation/results/compact_v2_mecanum_c93200_plain_bushing_candidate_v1.csv"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def rows():
    with CSV.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def front_row(factor):
    return next(
        row for row in rows()
        if row["load_case"] == "front_provisional"
        and math.isclose(float(row["dynamic_sensitivity_factor"]), factor)
    )


def test_source_reports_share_the_same_scene_and_load_basis():
    data = report()
    sources = data["source_reports"]
    assert sources["scene_sha256_match_across_phase_and_physical_load_path"] is True
    assert sources["bearing_catalog_audit_scene_sha256_match"] is True
    assert sources["front_load_basis_matches"] is True
    assert sources["rear_load_basis_matches"] is True
    assert sources["source_scene_unchanged"] is True
    assert len(sources["scene_sha256"]) == 64


def test_phase_contact_distribution_is_sourced_and_reconciles():
    data = report()["contact_basis"]
    assert data["scenario_count"] == 324
    assert data["one_active_roller_cases"] == 320
    assert data["two_active_roller_handoff_cases"] == 4
    assert data["more_than_two_active_roller_cases"] == 0
    assert data["wheel_rollers"] == 9
    assert data["all_equilibrium_screens_pass"] is True


def test_exact_bushing_catalog_geometry_and_material_are_recorded():
    item = report()["candidate"]
    assert item["designation"] == "Bunting CBM008012008"
    assert item["material"] == "C93200 cast bronze / SAE 660"
    assert (item["id_nominal_mm"], item["od_nominal_mm"], item["length_nominal_mm"]) == (8.0, 12.0, 8.0)
    assert (item["id_min_mm"], item["id_max_mm"]) == (7.975, 8.025)
    assert (item["od_min_mm"], item["od_max_mm"]) == (12.05, 12.076)
    assert (item["length_min_mm"], item["length_max_mm"]) == (7.88, 8.12)
    assert item["has_flange"] is False
    assert item["groove_type"] == "No Groove"
    assert item["bearing_selected"] is False


def test_front_pressure_screen_passes_at_one_and_one_point_five_but_fails_at_two():
    data = report()["load_and_pressure_screen"]
    assert math.isclose(data["front_pressure_1x_tolerance_bound_mpa"], 14.846206647916237, abs_tol=1e-9)
    assert math.isclose(data["front_pressure_1_5x_tolerance_bound_mpa"], 22.269309971874357, abs_tol=1e-9)
    assert math.isclose(data["front_pressure_2x_tolerance_bound_mpa"], 29.692413295832473, abs_tol=1e-9)
    assert data["front_pressure_1x_passes_catalog_Pmax"] is True
    assert data["front_pressure_1_5x_passes_catalog_Pmax"] is True
    assert data["front_pressure_2x_passes_catalog_Pmax"] is False


def test_surface_velocity_and_conditional_rpm_limits_decrease_with_load():
    at_1x = front_row(1.0)
    at_15x = front_row(1.5)
    at_2x = front_row(2.0)
    assert math.isclose(float(at_1x["allowable_surface_speed_ft_min_screen"]), 34.83090389693446, abs_tol=1e-9)
    assert math.isclose(float(at_1x["conditional_journal_speed_rpm_screen"]), 428.0564682534669, abs_tol=1e-9)
    assert float(at_15x["allowable_surface_speed_ft_min_screen"]) < float(at_1x["allowable_surface_speed_ft_min_screen"])
    assert float(at_2x["allowable_surface_speed_ft_min_screen"]) < float(at_15x["allowable_surface_speed_ft_min_screen"])
    assert at_2x["catalog_pressure_limit_pass"] == "False"


def test_current_pin_has_positive_but_unapproved_bushing_bore_clearance():
    fit = report()["dimensional_fit_screen"]
    assert math.isclose(fit["resulting_diametral_clearance_min_mm"], 0.08646954876720336, abs_tol=1e-9)
    assert math.isclose(fit["resulting_diametral_clearance_max_mm"], 0.13646954876720407, abs_tol=1e-9)
    assert fit["shaft_fit_selected"] is False
    assert fit["housing_seat_fit_selected"] is False
    assert fit["current_integrated_root_is_precision_cylindrical_housing_seat"] is False


def test_axial_envelope_leaves_less_than_half_millimetre_at_maximum_length():
    fit = report()["dimensional_fit_screen"]
    assert math.isclose(fit["available_axial_space_per_side_mm"], 8.491166341582547, abs_tol=1e-9)
    assert math.isclose(fit["nominal_axial_margin_mm"], 0.4911663415825469, abs_tol=1e-9)
    assert math.isclose(fit["axial_margin_at_max_catalog_length_mm"], 0.3711663415825477, abs_tol=1e-9)


def test_boss_wall_and_tread_clearance_are_competing_radial_sensitivities():
    rows_ = report()["dimensional_fit_screen"]["radial_boss_sensitivities"]
    thin = next(item for item in rows_ if item["target_nominal_wall_mm"] == 0.5)
    thick = next(item for item in rows_ if item["target_nominal_wall_mm"] == 1.0)
    assert math.isclose(thin["minimum_wall_at_max_bushing_od_mm"], 0.5, abs_tol=1e-9)
    assert thin["tread_radial_clearance_mm"] > 0.0
    assert math.isclose(thick["minimum_wall_at_max_bushing_od_mm"], 1.0, abs_tol=1e-9)
    assert thick["tread_radial_clearance_mm"] < 0.0


def test_rotation_ownership_is_unresolved_and_speed_is_conditional():
    data = report()
    gate = data["kinematic_architecture_gate"]
    assert gate["status"] == "UNRESOLVED_TRANSFORM_PARENTING_ONLY_NO_PHYSICAL_JOINT_OR_ROTATION_OWNERSHIP"
    assert gate["pin_to_roller_coupling_defined"] is False
    assert gate["pin_axial_retention_defined"] is False
    assert gate["bearing_or_bushing_relative_rotation_defined"] is False
    assert data["speed_screen"]["rotation_owner_defined"] is False
    assert data["speed_screen"]["rpm_is_only_a_conditional_upper_bound_if_pin_rotates_inside_fixed_bushing"] is True


def test_no_selection_or_release_is_authorized():
    data = report()
    assert data["status"] == "CONDITIONAL_PLAIN_BUSHING_CATALOG_SCREEN_NOT_DESIGN_APPROVAL"
    assert all(value is False for value in data["authorizations"].values())
    assert data["candidate"]["purchase_approved"] is False
    assert data["candidate"]["catalog_maxima_are_design_allowables"] is False


def test_csv_has_front_and_rear_loads_at_all_dynamic_factors():
    data = rows()
    assert len(data) == 6
    assert {row["load_case"] for row in data} == {"front_provisional", "rear_provisional"}
    assert {float(row["dynamic_sensitivity_factor"]) for row in data} == {1.0, 1.5, 2.0}
    assert all(row["rpm_is_conditional_on_pin_rotating_in_fixed_sleeve"] == "True" for row in data)

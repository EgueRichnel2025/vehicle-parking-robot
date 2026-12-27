import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_torque_sensitivity_v1.json"
CSV = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_torque_sensitivity_v1.csv"
BUILD = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1_validation.json"


def read():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_sensitivity_is_tied_to_passed_positive_stop_geometry():
    d = read()
    build = json.loads(BUILD.read_text(encoding="utf-8"))
    validation = json.loads(VALIDATION.read_text(encoding="utf-8"))
    assert d["source_stop_scene_sha256"] == build["output_scene_sha256"]
    assert validation["all_checks_passed"] is True
    assert d["all_checks_passed"] is True


def test_all_54_torque_width_and_thickness_cases_are_present_in_json_and_csv():
    d = read()
    assert d["sensitivity_design"]["case_count"] == 54
    assert len(d["results"]) == 54
    with CSV.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 54
    assert len({(r["torque_scenario_nm"], r["flag_width_mm"], r["flag_thickness_mm"]) for r in rows}) == 54


def test_tangential_force_and_nominal_root_bending_equations_reproduce_baseline():
    row = next(r for r in read()["results"] if r["torque_scenario_nm"] == 10.0 and r["flag_width_mm"] == 4.0 and r["flag_thickness_mm"] == 2.0)
    assert math.isclose(row["tangential_stop_force_n"], 10_000.0 / 13.0, rel_tol=1e-12)
    assert math.isclose(row["root_section_modulus_mm3"], 2.0 * 4.0**2 / 6.0, rel_tol=1e-12)
    assert math.isclose(row["nominal_root_bending_stress_mpa"], 1182.6923076923078, rel_tol=1e-12)
    assert math.isclose(row["nominal_root_average_shear_mpa"], 96.15384615384616, rel_tol=1e-12)


def test_stop_face_pressure_and_boss_base_shear_use_explicit_idealized_areas():
    row = next(r for r in read()["results"] if r["torque_scenario_nm"] == 10.0 and r["flag_width_mm"] == 4.0 and r["flag_thickness_mm"] == 2.0)
    assert math.isclose(row["flag_contact_area_mm2"], 12.0, rel_tol=1e-12)
    assert math.isclose(row["boss_contact_area_mm2"], 24.6, rel_tol=1e-12)
    assert math.isclose(row["assumed_average_contact_area_mm2"], 12.0, rel_tol=1e-12)
    assert math.isclose(row["average_stop_face_pressure_mpa"], 64.1025641025641, rel_tol=1e-12)
    assert math.isclose(row["average_boss_base_shear_mpa"], 31.26954346466542, rel_tol=1e-12)


def test_higher_torque_increases_baseline_demands_monotonically():
    rows = read()["baseline_by_torque"]
    for left, right in zip(rows, rows[1:]):
        assert left["torque_scenario_nm"] < right["torque_scenario_nm"]
        assert left["baseline_nominal_root_bending_stress_mpa"] < right["baseline_nominal_root_bending_stress_mpa"]
        assert left["baseline_nominal_root_average_shear_mpa"] < right["baseline_nominal_root_average_shear_mpa"]
        assert left["baseline_average_stop_face_pressure_mpa"] < right["baseline_average_stop_face_pressure_mpa"]


def test_larger_section_variants_reduce_nominal_bending_at_fixed_torque():
    rows = read()["results"]
    for torque in read()["sensitivity_design"]["torque_cases_nm"]:
        base = next(r for r in rows if r["torque_scenario_nm"] == torque and r["flag_width_mm"] == 4.0 and r["flag_thickness_mm"] == 2.0)
        wider = next(r for r in rows if r["torque_scenario_nm"] == torque and r["flag_width_mm"] == 8.0 and r["flag_thickness_mm"] == 2.0)
        thicker = next(r for r in rows if r["torque_scenario_nm"] == torque and r["flag_width_mm"] == 4.0 and r["flag_thickness_mm"] == 4.0)
        assert wider["nominal_root_bending_stress_mpa"] < base["nominal_root_bending_stress_mpa"]
        assert thicker["nominal_root_bending_stress_mpa"] < base["nominal_root_bending_stress_mpa"]


def test_report_explicitly_avoids_impact_and_material_strength_claims():
    d = read()
    assert d["all_checks_passed"] is True
    assert all(d["checks"].values())
    assert d["authorizations"]["static_sensitivity_calculated"] is True
    for key in ("design_torque_selected", "impact_load_capacity_verified", "material_allowable_selected", "fatigue_life_verified", "structural_design_approved", "loaded_motion_authorized", "vehicle_lifting_authorized", "manufacturing_release_authorized"):
        assert d["authorizations"][key] is False
    assert any("impact energy" in item for item in d["limitations"])
    assert any("not FEA" in item for item in d["limitations"])


def test_sensitivity_report_keeps_scenario_torques_distinct_from_a_selected_design_load():
    d = read()
    assert d["sensitivity_design"]["torque_cases_nm"] == [1.0, 2.0, 5.0, 10.0, 15.0, 20.0]
    assert "not a measured or specified" in d["limitations"][0]
    assert d["status"] == "STATIC_YAW_STOP_TORQUE_SENSITIVITY_SCREEN_COMPLETE_NOT_RATED"

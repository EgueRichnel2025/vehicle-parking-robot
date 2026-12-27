import csv
import importlib.util
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_compact_v2_mecanum_yaw_stop_impact_energy_v1.py"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_impact_energy_v1.json"
CSV = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_impact_energy_v1.csv"
REGISTER = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_stop_load_input_register_v1.json"


def module():
    spec = importlib.util.spec_from_file_location("yaw_stop_impact_energy_screen", SCRIPT)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def read():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_first_peak_energy_solution_closes_energy_balance():
    result = module().screen_impact_case(0.02, 60.0, 100.0, 1.0, 4.0, 2.0)
    assert result["impact_kinetic_energy_j"] > 0.0
    assert result["peak_stop_torque_nm_undamped_model"] > 1.0
    assert result["peak_stop_compression_rad"] > result["static_drive_deflection_rad"]
    assert math.isclose(
        result["stored_spring_energy_at_peak_j"],
        result["impact_kinetic_energy_j"] + result["actuator_work_during_compression_j"],
        rel_tol=1e-12,
        abs_tol=1e-14,
    )
    assert abs(result["energy_balance_residual_j"]) < 1e-12


def test_zero_speed_step_torque_and_zero_load_limits_are_analytical():
    screen = module().screen_impact_case
    step = screen(0.02, 0.0, 100.0, 2.0, 4.0, 2.0)
    assert step["impact_kinetic_energy_j"] == 0.0
    assert math.isclose(step["peak_stop_torque_nm_undamped_model"], 4.0, rel_tol=1e-12)
    assert math.isclose(step["peak_stop_compression_rad"], 0.04, rel_tol=1e-12)
    unloaded = screen(0.02, 0.0, 100.0, 0.0, 4.0, 2.0)
    assert unloaded["peak_stop_torque_nm_undamped_model"] == 0.0
    assert unloaded["peak_stop_compression_rad"] == 0.0
    assert unloaded["first_peak_time_s_undamped_model"] == 0.0


def test_inertia_speed_and_drive_torque_raise_the_first_peak():
    screen = module().screen_impact_case
    base = screen(0.02, 60.0, 100.0, 1.0, 4.0, 2.0)
    more_inertia = screen(0.05, 60.0, 100.0, 1.0, 4.0, 2.0)
    more_speed = screen(0.02, 90.0, 100.0, 1.0, 4.0, 2.0)
    more_drive = screen(0.02, 60.0, 100.0, 2.0, 4.0, 2.0)
    assert more_inertia["peak_stop_torque_nm_undamped_model"] > base["peak_stop_torque_nm_undamped_model"]
    assert more_speed["peak_stop_torque_nm_undamped_model"] > base["peak_stop_torque_nm_undamped_model"]
    assert more_drive["peak_stop_torque_nm_undamped_model"] > base["peak_stop_torque_nm_undamped_model"]


def test_reported_first_peak_time_is_a_zero_velocity_turning_point():
    result = module().screen_impact_case(0.05, 90.0, 100.0, 2.0, 6.0, 3.0)
    wn = result["torsional_natural_frequency_rad_s"]
    t = result["first_peak_time_s_undamped_model"]
    omega0 = result["contact_speed_rad_s"]
    torque = result["drive_torque_into_stop_nm"]
    inertia = result["polar_inertia_kg_m2"]
    velocity = (torque / math.sqrt(result["equivalent_stop_stiffness_nm_rad"] * inertia)) * math.sin(wn * t) + omega0 * math.cos(wn * t)
    assert abs(velocity) < 1e-12


def test_stiffness_raises_peak_torque_but_reduces_compression_for_fixed_energy():
    screen = module().screen_impact_case
    soft = screen(0.05, 90.0, 25.0, 1.0, 6.0, 3.0)
    stiff = screen(0.05, 90.0, 250.0, 1.0, 6.0, 3.0)
    assert stiff["peak_stop_torque_nm_undamped_model"] > soft["peak_stop_torque_nm_undamped_model"]
    assert stiff["peak_stop_compression_rad"] < soft["peak_stop_compression_rad"]


def test_larger_dog_section_reduces_nominal_stress_under_identical_peak_load():
    screen = module().screen_impact_case
    baseline = screen(0.05, 90.0, 100.0, 2.0, 4.0, 2.0)
    mid = screen(0.05, 90.0, 100.0, 2.0, 6.0, 3.0)
    large = screen(0.05, 90.0, 100.0, 2.0, 8.0, 4.0)
    assert baseline["peak_stop_torque_nm_undamped_model"] == mid["peak_stop_torque_nm_undamped_model"] == large["peak_stop_torque_nm_undamped_model"]
    assert baseline["nominal_root_bending_stress_mpa"] > mid["nominal_root_bending_stress_mpa"] > large["nominal_root_bending_stress_mpa"]


def test_invalid_inputs_are_rejected():
    screen = module().screen_impact_case
    for args in (
        (-0.01, 60, 100, 1, 4, 2),
        (0.02, -1, 100, 1, 4, 2),
        (0.02, 60, 0, 1, 4, 2),
        (0.02, 60, 100, -1, 4, 2),
        (0.02, 60, 100, 1, 0, 2),
        (0.02, 60, 100, 1, 4, float("nan")),
    ):
        try:
            screen(*args)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Invalid inputs were accepted: {args}")


def test_sensitivity_grid_is_linked_to_all_validated_cad_candidates():
    report = read()
    assert report["status"] == "UNDAMPED_FIRST_PEAK_ENERGY_SENSITIVITY_COMPLETE_NOT_RATED"
    assert report["all_checks_passed"] is True
    assert all(report["checks"].values())
    assert report["scenario_axes"]["unique_load_scenarios"] == 256
    assert report["scenario_axes"]["candidate_variants"] == 3
    assert report["scenario_axes"]["total_variant_cases"] == 768
    assert [item["variant"] for item in report["variants"]] == ["4x2-baseline", "6x3", "8x4"]
    assert all(item["validation_status"] == "POSITIVE_YAW_STOPS_PASS_SAVED_SCENE_GEOMETRY_SCREEN_STUDY_ONLY" for item in report["variants"])


def test_json_csv_rows_have_energy_balance_and_candidate_coverage():
    report = read()
    assert len(report["results"]) == 768
    with CSV.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 768
    for tag in ("4x2-baseline", "6x3", "8x4"):
        assert sum(row["variant"] == tag for row in rows) == 256
    assert max(abs(row["energy_balance_residual_j"]) for row in report["results"]) < 1e-10
    flags = report["large_compression_sensitivity_flags"]
    assert flags["review_thresholds_deg_not_acceptance_limits"] == [1.0, 5.0, 10.0, 20.0]
    assert flags["cases_above_threshold_by_variant"]["4x2-baseline"]["greater_than_20_deg"] == 16


def test_hypothetical_sweep_does_not_claim_real_loads_or_structural_release():
    report = read()
    register = json.loads(REGISTER.read_text())
    assert all(item["status"] == "NOT_SPECIFIED" for item in register["required_inputs"])
    auth = report["authorizations"]
    for key in (
        "real_yaw_inertia_known", "real_contact_speed_known", "real_output_drive_torque_known",
        "real_stop_stiffness_known", "damping_and_rebound_verified", "peak_impact_capacity_verified",
        "material_allowables_selected", "design_candidate_selected", "structural_design_approved",
        "loaded_yaw_motion_authorized", "vehicle_lifting_authorized", "manufacturing_release_authorized",
    ):
        assert auth[key] is False

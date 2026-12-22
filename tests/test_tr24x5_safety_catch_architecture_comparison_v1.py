import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = "tr24x5_safety_catch_architecture_comparison_v1"
OUT = ROOT / "simulation/results" / CASE
SUMMARY = OUT / f"{CASE}.json"
CSV = OUT / f"{CASE}.csv"
SCREEN = ROOT / "simulation/experiments/mechanical-design" / f"screen_{CASE}.py"
DOC = ROOT / "docs/mechanical" / f"{CASE}.md"


def result():
    return json.loads(SUMMARY.read_text(encoding="utf-8"))


def test_comparison_outputs_exist_and_are_reproducible():
    assert SCREEN.is_file()
    assert SUMMARY.is_file()
    assert CSV.is_file()
    assert DOC.is_file()
    assert CSV.stat().st_size > 10_000


def test_load_basis_keeps_unverified_wheel_scenario_separate_from_mujoco_peak():
    load = result()["load_basis"]
    assert math.isclose(load["wheel_load_N"], 7063.2, abs_tol=1e-9)
    assert load["verified"] is False
    assert math.isclose(
        load["prior_simplified_mujoco_one_pawl_peak_N_context_only"], 34234.805, abs_tol=1e-9
    )
    assert load["prior_mujoco_peak_is_measured_or_rated"] is False


def test_rack_pawl_reference_reproduces_prior_energy_screen():
    row = result()["reference_cases"][
        "rack_pawl_3mm_pitch_0_5mm_clearance_1mm_deflection"
    ]
    assert math.isclose(row["free_drop_mm"], 3.5, abs_tol=1e-9)
    assert math.isclose(row["potential_energy_J"], 24.7212, abs_tol=1e-4)
    assert math.isclose(row["average_arrest_force_N"], 31784.4, abs_tol=1e-2)
    assert math.isclose(row["nominal_bending_MPa"], 7387.903, abs_tol=1e-3)
    assert row["equal_two_catch_sharing_assumed"] is False


def test_ladder_half_pitch_is_best_case_and_single_rail_fault_uses_full_pitch():
    refs = result()["reference_cases"]
    stagger = refs[
        "ladder_20mm_pitch_12mm_pin_80x8_1mm_deflection_two_row_stagger_best_case"
    ]
    fault = refs[
        "ladder_20mm_pitch_12mm_pin_80x8_1mm_deflection_one_rail_fault"
    ]
    assert math.isclose(stagger["free_drop_mm"], 10.5, abs_tol=1e-9)
    assert math.isclose(fault["free_drop_mm"], 20.5, abs_tol=1e-9)
    assert math.isclose(stagger["single_channel_arrest_force_N"], 81226.8, abs_tol=1e-2)
    assert math.isclose(fault["single_channel_arrest_force_N"], 151858.8, abs_tol=1e-2)
    assert stagger["capture_mode"] == "two_rail_stagger_best_case"
    assert fault["capture_mode"] == "one_rail_failed_single_channel"


def test_ladder_reference_does_not_credit_load_sharing_and_reports_hotspots():
    row = result()["reference_cases"][
        "ladder_20mm_pitch_12mm_pin_80x8_1mm_deflection_one_rail_fault"
    ]
    assert math.isclose(row["pin_double_shear_average_MPa"], 671.363, abs_tol=1e-3)
    assert math.isclose(row["rail_hole_bearing_average_MPa"], 1581.862, abs_tol=1e-3)
    assert math.isclose(row["rail_net_section_average_MPa"], 279.152, abs_tol=1e-3)
    assert row["pin_bending_checked"] is False
    assert row["hole_stress_concentration_checked"] is False


def test_clamp_preload_is_for_one_independent_clamp_and_not_dynamic_arrest():
    row = result()["reference_cases"]["clamp_mu_0_12_static_sf_3"]
    assert math.isclose(row["required_normal_force_per_independent_clamp_N"], 176580.0, abs_tol=1e-6)
    assert row["two_clamps_share_load_assumed"] is False
    assert row["dynamic_arrest_capacity_checked"] is False
    limits = result()["sensitivity_ranges"]["clamp_required_normal_force_N"]
    assert math.isclose(limits[0], 40361.143, abs_tol=0.01)
    assert math.isclose(limits[1], 353160.0, abs_tol=1e-6)


def test_all_cases_and_architectures_are_present_in_csv():
    data = result()
    assert data["case_counts"] == {
        "rack_pawl": 21,
        "through_pin_ladder": 1368,
        "spring_applied_clamp": 21,
    }
    with CSV.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 1410
    assert {row["architecture"] for row in rows} == {
        "rack_pawl",
        "through_pin_perforated_ladder",
        "spring_applied_friction_rail_clamp",
    }


def test_result_is_explicitly_not_a_selected_or_released_design():
    data = result()
    assert data["status"] == "COMPARATIVE_CONCEPT_SCREEN_ONLY_NO_ARCHITECTURE_OR_COMPONENT_SELECTED"
    limits = " ".join(data["limitations"]).lower()
    assert "no material" in limits
    assert "no fea" in limits
    assert "no manufacturing" in limits
    text = DOC.read_text(encoding="utf-8").lower()
    assert "aucun gagnant" in text
    assert "n'autorise ni fabrication" in text

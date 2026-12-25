import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_compact_v2_telescopic_differential_cable_reeving_v1.py"
REPORT = ROOT / "simulation/results/compact_v2_telescopic_differential_cable_reeving_v1.json"
SWEEP = ROOT / "simulation/results/compact_v2_telescopic_differential_cable_reeving_sweep_v1.csv"

spec = importlib.util.spec_from_file_location("differential_cable_reeving_screen", SCRIPT)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


def test_both_fixed_length_paths_impose_stage2_absolute_three_to_one_motion():
    for stage1_mm in range(97):
        positions = module.stage_positions(float(stage1_mm))
        assert positions["stage2_absolute_mm"] == 3.0 * stage1_mm
        assert positions["stage2_relative_mm"] == 2.0 * stage1_mm
        ext = module.extension_path(float(stage1_mm))
        ret = module.retraction_path(float(stage1_mm))
        assert abs(ext["total_geometric_cable_length_mm"] - module.extension_path(0.0)["total_geometric_cable_length_mm"]) < 1e-10
        assert abs(ret["total_geometric_cable_length_mm"] - module.retraction_path(0.0)["total_geometric_cable_length_mm"]) < 1e-10


def test_strokes_and_retained_overlaps_match_the_v2_telescope():
    report, rows = module.build_report()
    assert len(rows) == 97
    full = rows[-1]
    assert full["stage1_translation_mm"] == 96.0
    assert full["stage2_absolute_translation_mm"] == 288.0
    assert full["stage2_relative_translation_mm"] == 192.0
    assert full["root_stage1_overlap_mm"] == 53.0
    assert full["stage1_stage2_overlap_mm"] == 69.0
    assert report["screen_results"]["minimum_root_stage1_overlap_mm"] == 53.0
    assert report["screen_results"]["minimum_stage1_stage2_overlap_mm"] == 69.0


def test_all_straight_cable_spans_remain_positive_with_candidate_sheaves():
    report, rows = module.build_report()
    assert report["sheave_and_cable_candidates"]["sheave_to_cable_diameter_ratio"] == 10.0
    assert min(row["extension_minimum_tangent_mm"] for row in rows) == 30.0
    assert min(row["retraction_minimum_tangent_mm"] for row in rows) == 53.0
    assert all(row["extension_minimum_tangent_mm"] > 0.0 for row in rows)
    assert all(row["retraction_minimum_tangent_mm"] > 0.0 for row in rows)


def test_opposing_cables_provide_bidirectional_force_directions_and_three_to_one_reaction():
    report, _ = module.build_report()
    ext = report["extension_cable_path"]
    ret = report["retraction_cable_path"]
    assert ext["stage2_force_direction"] == "+X_EXTENSION"
    assert ret["stage2_force_direction"] == "-X_RETRACTION"
    assert abs(ext["stage1_force_coefficient_per_stage2_cable_tension"]) == 3.0
    assert ret["stage1_force_coefficient_per_stage2_cable_tension"] == 3.0
    assert report["mechanical_ratio"]["paired_cables_are_antagonistic"] is True
    assert report["mechanical_ratio"]["preload_or_tension_equalizer_required"] is True


def test_retraction_path_reports_separated_return_lane_as_an_open_design_gate():
    report, _ = module.build_report()
    note = report["retraction_cable_path"]["note"].lower()
    assert "separated inlet/return grooves" in note
    assert "crossover geometry" in note
    assert report["mechanical_ratio"]["tensioner_design_complete"] is False


def test_simultaneous_cable_law_is_not_mistaken_for_the_existing_sequential_profile():
    report, _ = module.build_report()
    comparison = report["target_motion"]["motion_profile_comparison"]
    assert comparison["profiles_are_equivalent"] is False
    mid = comparison["example_at_50_percent_stage1_travel"]
    assert mid["stage1_mm"] == 48.0
    assert mid["cable_stage2_absolute_mm"] == 144.0
    assert mid["cable_stage2_relative_mm"] == 96.0
    assert mid["existing_sequential_stage2_absolute_mm"] == 48.0
    assert "latch/clutch" in comparison["sequential_operation_requires"]


def test_report_and_sweep_record_no_actuator_or_manufacturing_release():
    report, rows = module.build_report()
    assert report["status"] == "PAIRED_ANTAGONISTIC_CABLES_PROVE_3_TO_1_TELESCOPIC_KINEMATICS_STUDY_ONLY"
    assert all(value is False for value in report["authorizations"].values())
    assert report["screen_results"]["both_paths_impose_same_3_to_1_absolute_kinematic_ratio"] is True
    assert REPORT.is_file() and SWEEP.is_file()
    disk = json.loads(REPORT.read_text(encoding="utf-8"))
    assert len(rows) == 97
    assert disk["authorizations"]["stage1_actuator_selected"] is False

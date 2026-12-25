import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_compact_v2_telescopic_drive_architectures_v1.py"
REPORT = ROOT / "simulation/results/compact_v2_telescopic_drive_architecture_screen_v1.json"
SWEEP = ROOT / "simulation/results/compact_v2_telescopic_drive_architecture_sweep_v1.csv"

spec = importlib.util.spec_from_file_location("telescopic_drive_architecture_screen", SCRIPT)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


def test_compound_rack_cascade_reproduces_two_stage_stroke():
    stowed = module.cascade_pose(0.0)
    extended = module.cascade_pose(96.0)
    assert stowed["stage2_absolute_translation_mm"] == 0.0
    assert extended["stage1_translation_mm"] == 96.0
    assert extended["stage2_absolute_translation_mm"] == 288.0
    assert extended["stage2_relative_translation_mm"] == 192.0
    assert extended["tip_translation_mm"] == 288.0


def test_compound_gear_ratio_is_exactly_two_to_one():
    small = module.gear_geometry(0.4, 16)
    large = module.gear_geometry(0.4, 32)
    assert small["pitch_diameter_mm"] == 6.4
    assert large["pitch_diameter_mm"] == 12.8
    assert large["pitch_radius_mm"] / small["pitch_radius_mm"] == 2.0
    assert abs((small["pitch_radius_mm"] + large["pitch_radius_mm"]) - 9.6) < 1e-12


def test_entire_one_mm_sweep_obeys_three_to_one_absolute_motion():
    for stage1_mm in range(97):
        pose = module.cascade_pose(float(stage1_mm))
        assert abs(pose["stage2_absolute_translation_mm"] - 3.0 * stage1_mm) < 1e-10
        assert abs(pose["stage2_relative_translation_mm"] - 2.0 * stage1_mm) < 1e-10
        assert pose["stage2_relative_translation_mm"] >= 0.0


def test_nested_screw_is_rejected_inside_existing_stage_channel():
    report, _ = module.build_report()
    screen = report["nested_screw_screen"]
    assert screen["status"] == "NOT_FEASIBLE_INSIDE_CURRENT_NESTED_CHANNEL_ENVELOPE"
    assert screen["internal_channel_width_gap_mm"] == 2.0
    assert screen["internal_channel_height_gap_mm"] == 1.0
    assert all(not item["fits_without_intersecting_stage2_envelope"]
               for item in screen["shaft_diameter_screen"])


def test_rack_lengths_fit_nominal_member_length_but_supports_remain_open():
    report, _ = module.build_report()
    candidate = report["screened_compound_rack_candidate"]
    assert candidate["input_pinion_revolutions_for_96mm"] > 3.0
    assert candidate["input_pinion_revolutions_for_96mm"] < 4.0
    assert all(row["length_margin_mm"] > 0.0 for row in candidate["rack_length_checks"])
    assert candidate["side_bay_margin_before_bearings_mm"] > 0.0
    ratios = candidate["ratio_sensitivity"]
    matching = [row for row in ratios if row["matches_required_288mm_total_tip_stroke"]]
    assert len(matching) == 1
    assert matching[0]["large_to_small_pitch_radius_ratio"] == 2.0
    assert matching[0]["stage2_relative_stroke_mm"] == 192.0
    status = report["candidate_status"]
    assert status["kinematic_ratio_proven_analytically"] is True
    assert status["full_stroke_common_engagement_window_present"] is False
    assert status["compound_rack_candidate_passes_full_stroke_physical_engagement"] is False
    overlap = candidate["physical_overlap_screen"]
    assert overlap["common_overlap_at_full_extension_mm"] == 0.0
    assert overlap["first_integer_stage1_position_with_no_common_overlap_mm"] < 60.0
    assert status["bearings_and_retention_packaged"] is False
    assert status["drive_force_and_torque_sized"] is False
    assert status["eight_module_synchronization_solved"] is False
    assert status["collision_sweep_in_full_vehicle_scene_done"] is False


def test_outputs_record_limits_and_no_manufacturing_release():
    report, rows = module.build_report()
    assert report["status"] == "IDEAL_3_TO_1_KINEMATICS_PROVEN_BUT_REJECTED_BY_FULL_STROKE_ENGAGEMENT_SCREEN"
    assert len(rows) == 97
    assert len(report["required_next_checks"]) >= 5
    assert any("no full-scene" in item.lower() for item in report["limitations"])
    assert any("no forces" in item.lower() for item in report["limitations"])
    assert REPORT.is_file() and SWEEP.is_file()
    disk_report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert disk_report["candidate_status"]["manufacturing_release_authorized"] is False

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_compact_v2_telescopic_distal_anchor_reeving_v1.py"
REPORT = ROOT / "simulation/results/compact_v2_telescopic_distal_anchor_reeving_v1.json"
SWEEP = ROOT / "simulation/results/compact_v2_telescopic_distal_anchor_reeving_sweep_v1.csv"
VEHICLE_SCREEN = ROOT / "simulation/results/compact_v2_telescopic_distal_anchor_vehicle_envelope_v1.json"

spec = importlib.util.spec_from_file_location("distal_anchor_reeving_screen", SCRIPT)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


def test_distal_reeving_paths_preserve_the_exact_three_to_one_relation():
    report, rows = module.build_report()
    assert len(rows) == 97
    assert report["screen_results"]["max_extension_length_variation_mm"] == 0.0
    assert report["screen_results"]["max_retraction_length_variation_mm"] == 0.0
    assert report["screen_results"]["both_paths_impose_3_to_1_absolute_motion"] is True
    assert rows[-1]["stage2_absolute_mm"] == 288.0
    assert rows[-1]["stage2_relative_mm"] == 192.0


def test_all_moving_anchor_points_are_at_distal_ends_not_inside_nested_guides():
    report, _ = module.build_report()
    access = report["distal_attachment_accessibility"]
    assert access["no_proximal_anchor_inside_root_or_stage1_channel_required"] is True
    assert access["stage1_minimum_exposure_beyond_root_distal_face_mm"] == 112.0
    assert access["stage2_distal_attachment_moves_outboard_of_stage1_distal_mouth_after_stroke_starts"] is True


def test_fixed_pulley_support_reach_remains_the_main_open_integration_gate():
    report, _ = module.build_report()
    fixed = report["fixed_support_reach"]
    assert fixed["extension_fixed_block_x_mm"] == 400.0
    assert fixed["retraction_fixed_block_x_mm"] == 600.0
    assert fixed["extension_block_beyond_fully_extended_stage1_tip_mm"] == 43.0
    assert fixed["retraction_block_beyond_fully_extended_stage2_tip_mm"] == 51.0
    assert "vehicle swept clearance" in " ".join(report["required_next_checks"]).lower()


def test_full_vehicle_proxy_screen_has_no_detected_collisions_and_positive_clearance():
    data = json.loads(VEHICLE_SCREEN.read_text(encoding="utf-8"))
    result = data["clearance_results"]
    assert data["inventory"]["sampled_frames"] == 21
    assert result["drive_aabb_collision_pairs"] == 0
    assert result["rail_aabb_collision_pairs"] == 0
    assert result["underbody_collision_pairs"] == 0
    assert result["minimum_drive_aabb_gap_mm"] >= 2.5
    assert result["minimum_rail_aabb_gap_mm"] >= 2.5
    assert result["minimum_underbody_proxy_gap_mm"] >= 2.5
    assert data["fixed_support_gate"]["full_vehicle_clearance_screen_passed"] is True
    assert data["fixed_support_gate"]["support_structure_designed"] is False


def test_distal_topology_is_a_candidate_not_a_selected_drive():
    report, _ = module.build_report()
    assert report["status"] == "DISTAL_MOVING_ATTACHMENTS_ACCESSIBLE_3_TO_1_KINEMATICS_PROVEN_FIXED_BLOCK_PACKAGE_OPEN_STUDY_ONLY"
    assert all(value is False for value in report["authorizations"].values())
    assert REPORT.is_file() and SWEEP.is_file()
    disk=json.loads(REPORT.read_text(encoding="utf-8"))
    assert disk["authorizations"]["cable_architecture_selected"] is False

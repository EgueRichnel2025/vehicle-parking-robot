import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_compact_v2_telescopic_cable_anchor_access_v1.py"
REPORT = ROOT / "simulation/results/compact_v2_telescopic_cable_anchor_access_audit_v1.json"

spec = importlib.util.spec_from_file_location("cable_anchor_access_audit", SCRIPT)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


def test_proximal_stage1_points_are_hidden_inside_the_root_guide():
    report = module.build_report()
    checks = report["checks"]
    assert checks["stage1_proximal_extension_anchor_hidden_inside_root_for_entire_stroke"] is True
    assert checks["stage1_proximal_retraction_sheave_hidden_inside_root_for_entire_stroke"] is True
    spans = report["moving_point_sweeps_mm"]
    assert spans["stage1_proximal_extension_anchor"] == {"start": 0.0, "end": 96.0, "travel": 96.0}


def test_stage2_proximal_anchor_is_hidden_inside_stage1_throughout_its_relative_travel():
    report = module.build_report()
    assert report["checks"]["stage2_proximal_extension_anchor_hidden_inside_stage1_for_entire_stroke"] is True
    sweep = report["moving_point_sweeps_mm"]["stage2_proximal_extension_anchor"]
    assert sweep == {"start": 0.0, "end": 288.0, "travel": 288.0}
    assert report["minimum_access_windows_required_before_this_route_can_be_packaged"]["stage1_longitudinal_side_access_window_for_stage2_proximal_anchor_minimum_travel_mm"] == 192.0


def test_distal_points_are_axially_accessible_beyond_nested_guide_ends():
    report = module.build_report()
    assert report["checks"]["stage1_distal_extension_sheave_accessible_beyond_root_rear_face"] is True
    assert report["checks"]["stage2_distal_retraction_anchor_accessible_at_or_beyond_stage1_distal_mouth"] is True


def test_audit_blocks_promoting_the_kinematic_route_to_a_physical_design():
    report = module.build_report()
    assert report["status"] == "KINEMATIC_AND_PROXY_CLEARANCE_PASS_BUT_PROXIMAL_ANCHOR_ACCESS_BLOCKED_STUDY_ONLY"
    gate = report["architecture_gate"]
    assert gate["ideal_3_to_1_kinematics_proven"] is True
    assert gate["proxy_vehicle_clearance_passed_at_minus12mm"] is True
    assert gate["all_moving_cable_anchor_and_sheave_mounts_accessible_without_slots"] is False
    assert gate["cable_architecture_selected"] is False
    assert gate["manufacturing_release_authorized"] is False


def test_report_and_full_stroke_samples_are_recorded():
    report = module.build_report()
    assert len(report["sample_results"]) == 97
    assert report["sample_results"][0]["access_checks"]["stage2_proximal_extension_anchor_inside_stage1"] is True
    assert report["sample_results"][-1]["access_checks"]["stage2_proximal_extension_anchor_inside_stage1"] is True
    assert REPORT.is_file()
    disk = json.loads(REPORT.read_text(encoding="utf-8"))
    assert disk["checks"] == report["checks"]

# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/vehicle/dual_platform_underbody_contact_follow_sweep_v3.json"


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_v3_reconciles_full_underbody_inventory_and_contact_follow_hierarchy():
    report = load_report()
    summary = report["summary"]
    inventory = report["robot_inventory"]
    assert report["schema_version"] == "3.0"
    assert report["status"] == "SYNCHRONIZED_ARTICULATED_CONTACT_FOLLOW_CLEARANCE_SCREEN_V3_PASSES_PROXY_BOUNDS"
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    assert inventory["mesh_count"] == 516
    assert report["underbody_inventory"]["component_count"] == 25
    assert summary["unique_robot_underbody_pairs"] == 12_900
    assert summary["deployment_intervals"] == 2_400
    assert summary["deployment_interval_pair_evaluations"] == 11_520_000
    assert inventory["contact_shoe_meshes_parented_to_stage2"] == 32
    assert inventory["contact_shoe_parent_mismatches"] == []
    assert report["contact_shoe_follow"]["status"] == "KINEMATIC_FOLLOW_MODELLED"
    assert report["contact_shoe_follow"]["retraction_offset_mm"] == 286.0


def test_v3_refines_every_near_zero_tube_candidate():
    report = load_report()
    summary = report["summary"]
    assert summary["aabb_nonpositive_tube_interval_candidates"] == 69
    assert summary["positive_near_zero_tube_interval_candidates"] == 9_684
    assert summary["exact_bvh_positive_near_zero_candidates"] == 9_684
    assert summary["exact_mesh_bvh_coarse_refinements"] == 9_753
    assert summary["adaptive_exact_mesh_bvh_refinements"] == 37
    assert summary["exact_mesh_bvh_total_refinements"] == 9_790
    assert summary["unresolved_nonpositive_pair_count"] == 0
    assert report["checks"]["every_nonpositive_tube_aabb_interval_received_exact_bvh_refinement"]
    assert report["checks"]["every_positive_near_zero_tube_aabb_interval_received_exact_bvh_refinement"]


def test_v3_reports_the_tightest_proxy_bound_without_claiming_acceptable_clearance():
    report = load_report()
    summary = report["summary"]
    minimum = summary["minimum_pair"]
    assert summary["minimum_swept_clearance_lower_bound_mm"] == 0.036580
    assert minimum["part"] == "TELESCOPE_STAGE1_OUTER | Front | sx-1 sy+1"
    assert minimum["underbody_component"] == "front_right_lower_arm_outer"
    assert minimum["interval"] == [166.2, 166.3]
    assert not report["screen_assessment"]["minimum_lower_bound_is_acceptable_design_margin"]
    assert report["engineering_release"]["status"] == "NOT_RELEASED"
    assert report["engineering_release"]["loaded_vehicle_lifting_or_physical_operation"] == "NOT_AUTHORIZED"


def test_v3_report_hashes_the_new_scene_and_audit_sources():
    report = load_report()
    for key in ("clearance_audit_v2", "two_stage_scene", "two_stage_report", "two_stage_builder"):
        item = report["source_files"][key]
        path = ROOT / item["path"]
        assert path.is_file(), item["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], key
    audit_path = ROOT / "cad/vehicle/tools/audit_dual_platform_underbody_contact_follow_sweep_v3.py"
    assert report["source_files"]["clearance_audit_v2"]["path"] == str(audit_path.relative_to(ROOT))

# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/vehicle/dual_platform_underbody_synchronized_articulated_sweep_v2.json"


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_v2_refines_positive_near_zero_tube_bounds_and_preserves_full_inventory():
    report = load_report()
    summary = report["summary"]
    assert report["schema_version"] == "2.0"
    assert report["status"] == "SYNCHRONIZED_ARTICULATED_SWEPT_INTERVAL_SCREEN_V2_PASSES_REFINED_PROXY_BOUNDS"
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    assert report["robot_inventory"]["mesh_count"] == 516
    assert report["underbody_inventory"]["component_count"] == 25
    assert summary["unique_robot_underbody_pairs"] == 12_900
    assert summary["deployment_intervals"] == 2_400
    assert summary["deployment_interval_pair_evaluations"] == 11_520_000
    audit_script = ROOT / "cad/vehicle/tools/audit_dual_platform_underbody_synchronized_articulated_sweep_v2.py"
    assert report["source_files"]["clearance_audit_v2"]["sha256"] == hashlib.sha256(audit_script.read_bytes()).hexdigest()

    assert summary["near_zero_refinement_threshold_mm"] == pytest.approx(1.0)
    assert summary["aabb_nonpositive_tube_interval_candidates"] == 69
    assert summary["positive_near_zero_tube_interval_candidates"] == 9_684
    assert summary["exact_bvh_positive_near_zero_candidates"] == 9_684
    assert summary["exact_mesh_bvh_coarse_refinements"] == 9_753
    assert summary["adaptive_exact_mesh_bvh_refinements"] == 37
    assert summary["exact_mesh_bvh_total_refinements"] == 9_790

    exact_rows = summary["exact_mesh_refinement_rows"]
    assert sum(row["candidate_type"] == "POSITIVE_NEAR_ZERO_AABB" for row in exact_rows) == 9_684
    assert sum(row["candidate_type"] == "NONPOSITIVE_AABB" for row in exact_rows) == 69
    assert all(row["method"].startswith("EXACT_MESH_BVH_") for row in exact_rows)
    assert all(row["aabb_origin_lower_bound_mm"] <= 1.0 for row in exact_rows)


def test_v2_adaptive_refinement_resolves_all_nonpositive_proxy_lower_bounds():
    report = load_report()
    summary = report["summary"]
    assert summary["unresolved_nonpositive_pair_count"] == 0
    assert summary["unresolved_pairs"] == []
    assert summary["nonrefinable_nonpositive_bounds"] == []
    assert report["checks"]["every_nonpositive_tube_aabb_interval_received_exact_bvh_refinement"]
    assert report["checks"]["every_positive_near_zero_tube_aabb_interval_received_exact_bvh_refinement"]
    assert report["checks"]["every_negative_exact_bound_received_adaptive_interval_refinement"]
    assert all(row["gap_mm"] > 0.0 for row in summary["adaptive_refinement_rows"] if row["depth"] >= 2)


def test_v2_reports_a_small_refined_bound_without_calling_it_design_clearance():
    report = load_report()
    summary = report["summary"]
    minimum = summary["minimum_pair"]
    assert summary["minimum_swept_clearance_lower_bound_mm"] == pytest.approx(0.036580, abs=1e-6)
    assert minimum["part"] == "TELESCOPE_STAGE1_OUTER | Front | sx-1 sy+1"
    assert minimum["underbody_component"] == "front_right_lower_arm_outer"
    assert minimum["method"].startswith("ADAPTIVE_EXACT_MESH_BVH_")
    assert summary["minimum_swept_clearance_lower_bound_mm"] < 0.1
    assert report["screen_assessment"]["all_proxy_pair_lower_bounds_strictly_positive"]
    assert not report["screen_assessment"]["minimum_lower_bound_is_acceptable_design_margin"]
    assert report["screen_assessment"]["positive_near_zero_tube_intervals_refined"] == 9_684
    assert report["screen_assessment"]["positive_near_zero_refinement_threshold_mm"] == pytest.approx(1.0)


def test_v2_does_not_promote_the_mechanical_or_physical_release_status():
    report = load_report()
    assert report["engineering_release"]["status"] == "NOT_RELEASED"
    assert report["engineering_release"]["underbody_oem_geometry_and_fitment"] == "NOT_VALIDATED"
    assert report["engineering_release"]["loaded_vehicle_lifting_or_physical_operation"] == "NOT_AUTHORIZED"
    assert "POSITIVE_NEAR_ZERO_TUBE_INTERVALS_ONLY" in report["engineering_release"]["exact_mesh_swept_volume"]
    assert report["engineering_release"]["contact_shoe_following_stage2"].startswith("NOT_MODELLED")
    assert report["engineering_status"] == {
        "P0-02": "PARTIAL",
        "ROB-01": "PARTIAL",
        "ROB-02": "BLOCKED",
        "MOB-01": "BLOCKED",
        "VEH-04": "BLOCKED",
        "INT-02": "PARTIAL",
    }

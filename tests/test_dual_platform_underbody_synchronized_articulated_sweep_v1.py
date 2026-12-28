# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/vehicle/dual_platform_underbody_synchronized_articulated_sweep_v1.json"


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_synchronized_articulated_underbody_screen_covers_full_mesh_inventory_and_cycle():
    report = load_report()
    summary = report["summary"]
    assert report["status"] == "SYNCHRONIZED_ARTICULATED_SWEPT_INTERVAL_SCREEN_PASSES_PROXY_ENVELOPES"
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    assert report["robot_inventory"]["mesh_count"] == 516
    assert report["underbody_inventory"]["component_count"] == 25
    assert summary["unique_robot_underbody_pairs"] == 12_900
    assert summary["insertion_phase_pair_evaluations"] == 12_900
    assert summary["deployment_intervals"] == 2_400
    assert summary["deployment_interval_pair_evaluations"] == 11_520_000
    assert report["robot_inventory"]["independently_animated_raised_path_meshes"] == 24
    assert report["robot_inventory"]["rotor_descendant_meshes"] > 100
    assert report["robot_inventory"]["yoke_descendant_meshes"] >= 10


def test_synchronized_articulated_telescope_yaw_and_lift_kinematics_are_reconciled():
    report = load_report()
    motion = report["motion_models"]["deployment_phase"]
    assert motion["pivot_elevator_stroke_mm"] == pytest.approx(47.0)
    assert motion["stage1_stroke_mm"] == pytest.approx(96.0)
    assert motion["stage2_relative_stroke_mm"] == pytest.approx(190.0)
    assert motion["stage2_absolute_stroke_mm"] == pytest.approx(286.0)
    assert motion["stage_keyframes"] == [1, 61, 121, 181, 241]
    assert len(motion["stage_offsets_by_module_mm"]) == 8
    expected = [
        [0.0, 0.0],
        [96.0, 0.0],
        [96.0, 286.0],
        [96.0, 0.0],
        [0.0, 0.0],
    ]
    for offsets in motion["stage_offsets_by_module_mm"].values():
        assert len(offsets) == len(expected)
        for observed, target in zip(offsets, expected):
            assert observed == pytest.approx(target, abs=1e-4)


def test_nonpositive_tube_aabb_intervals_are_refined_and_no_final_proxy_pair_is_unresolved():
    report = load_report()
    summary = report["summary"]
    assert summary["aabb_nonpositive_tube_interval_candidates"] == 69
    assert summary["exact_mesh_bvh_coarse_refinements"] == 69
    assert summary["adaptive_exact_mesh_bvh_refinements"] == 36
    assert summary["exact_mesh_bvh_total_refinements"] == 105
    assert summary["unresolved_nonpositive_pair_count"] == 0
    assert summary["unresolved_pairs"] == []
    assert summary["nonrefinable_nonpositive_bounds"] == []
    assert any(row["gap_mm"] > 0.0 for row in summary["adaptive_refinement_rows"])
    assert all(row["depth"] <= summary["adaptive_refinement_depth_limit"]
               for row in summary["adaptive_refinement_rows"])
    assert all(row["clearance_lower_bound_mm"] > 0.0 for row in summary["minimum_by_robot_category"].values())
    assert report["checks"]["every_nonpositive_tube_aabb_interval_received_exact_bvh_refinement"]
    assert report["checks"]["every_negative_exact_bound_received_adaptive_interval_refinement"]


def test_screen_records_near_zero_margin_and_keeps_engineering_release_blocked():
    report = load_report()
    summary = report["summary"]
    assert summary["minimum_swept_clearance_lower_bound_mm"] == pytest.approx(0.000011, abs=1e-6)
    assert summary["minimum_swept_clearance_lower_bound_mm"] < 0.1
    assert report["screen_assessment"]["all_proxy_pair_lower_bounds_strictly_positive"]
    assert not report["screen_assessment"]["minimum_lower_bound_is_acceptable_design_margin"]
    assert "near-contact" in report["screen_assessment"]["warning"]
    assert summary["minimum_pair"]["part"] == "TELESCOPE_STAGE1_OUTER | Front | sx-1 sy-1"
    assert summary["minimum_pair"]["underbody_component"] == "front_subframe_left_rail"
    assert report["engineering_release"]["status"] == "NOT_RELEASED"
    assert report["engineering_release"]["underbody_oem_geometry_and_fitment"] == "NOT_VALIDATED"
    assert report["engineering_release"]["loaded_vehicle_lifting_or_physical_operation"] == "NOT_AUTHORIZED"
    assert report["engineering_status"] == {
        "P0-02": "PARTIAL",
        "ROB-01": "PARTIAL",
        "ROB-02": "BLOCKED",
        "MOB-01": "BLOCKED",
        "VEH-04": "BLOCKED",
        "INT-02": "PARTIAL",
    }
    assert report["engineering_release"]["contact_shoe_following_stage2"] == "NOT_MODELLED; SOURCE_HIERARCHY_PARENTS_CONTACT_MESHES_TO_ROTOR"
    assert report["robot_inventory"]["contact_shoe_meshes_parented_to_rotor_not_stage2"] == 32
    assert any("parented to the rotor rather than stage 2" in item for item in report["limitations"])

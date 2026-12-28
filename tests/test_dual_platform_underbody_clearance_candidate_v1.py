# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/vehicle/dual_platform_underbody_clearance_candidate_v1.json"


def test_candidate_dual_platform_placement_passes_static_underbody_proxy_screen():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    summary = report["summary"]
    assert report["status"] == (
        "STATIC_DEPLOYED_POSE_UNDERBODY_PROXY_SCREEN_PASSES_CANDIDATE_FRAME_NOT_INSERTION_VALIDATION"
    )
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    assert report["robot_inventory"]["mesh_count"] == 508
    assert report["underbody_proxy_inventory"]["component_count"] == 25
    assert summary["robot_underbody_pair_count"] == 12_700
    assert summary["robot_object_aabb_component_aabb_overlap_count"] == 18
    assert summary["nonpositive_refined_proxy_screen_gap_count"] == 0
    assert summary["all_aabb_broadphase_candidates_refined_to_positive_gap"]
    assert summary["minimum_proxy_screen_gap_mm"] == pytest.approx(0.980575, abs=1e-6)

    minimum = summary["minimum_proxy_screen_gap_pair"]
    assert minimum["part"] == "ARM_REACH_TELESCOPIC_SLIDER | Front | sx-1 sy+1"
    assert minimum["underbody_component"] == "front_right_lower_arm_outer"
    assert minimum["screen_gap_lower_bound_mm"] > 0.0

    candidates = summary["aabb_broadphase_overlap_candidates"]
    assert len(candidates) == 18
    assert all(row["screen_gap_lower_bound_mm"] > 0.0 for row in candidates)
    assert all(row["robot_aabb_overlap_with_component_aabb"] for row in candidates)


def test_underbody_candidate_screen_covers_all_active_robot_subassemblies():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    expected = {
        "base_chassis": 16,
        "deployed_reach_contact": 48,
        "drive_transmission": 40,
        "mecanum_drive": 168,
        "pivot_elevator": 80,
        "rails_and_axle_guides": 28,
        "raised_arm_path": 32,
        "root_adapters": 8,
        "yaw_root_hardware": 88,
    }
    assert report["robot_inventory"]["mesh_count_by_category"] == expected
    assert sum(expected.values()) == 508
    category_minima = report["summary"]["minimum_proxy_screen_gap_by_robot_category"]
    assert set(category_minima) == set(expected)
    assert all(row["screen_gap_lower_bound_mm"] > 0.0 for row in category_minima.values())
    assert category_minima["base_chassis"]["screen_gap_lower_bound_mm"] == pytest.approx(95.0, abs=0.01)
    assert category_minima["mecanum_drive"]["screen_gap_lower_bound_mm"] == pytest.approx(63.0, abs=0.01)
    assert category_minima["pivot_elevator"]["screen_gap_lower_bound_mm"] == pytest.approx(16.0, abs=0.01)


def test_underbody_screen_preserves_insertion_and_mechanical_release_limits():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    release = report["engineering_release"]
    assert release["status"] == "NOT_RELEASED"
    assert release["insertion_corridor_and_swept_volume"] == "NOT_VALIDATED"
    assert release["continuous_surface_clearance"] == "NOT_PROVED_BY_COMPONENT_ENVELOPES_AND_OBJECT_OBBS"
    assert report["engineering_status"] == {
        "P0-02": "PARTIAL",
        "ROB-01": "PARTIAL",
        "ROB-02": "BLOCKED",
        "MOB-01": "BLOCKED",
        "VEH-04": "BLOCKED",
        "INT-02": "PARTIAL",
    }
    assert any("assumed proxies" in item for item in report["limitations"])

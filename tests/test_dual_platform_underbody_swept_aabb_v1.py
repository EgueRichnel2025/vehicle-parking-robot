# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/vehicle/dual_platform_underbody_swept_aabb_v1.json"


def test_dual_platform_continuous_translation_sweep_screen_is_complete():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    summary = report["summary"]
    assert report["status"] == "CONTINUOUS_RIGID_TRANSLATION_SWEPT_AABB_SCREEN_PASSES_PROXY_ENVELOPES"
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    assert report["robot_inventory"]["mesh_count"] == 508
    assert report["robot_inventory"]["front_meshes"] == 254
    assert report["robot_inventory"]["rear_meshes"] == 254
    assert report["underbody_inventory"]["component_count"] == 25
    assert summary["pair_count"] == 12_700
    assert summary["unresolved_nonpositive_lower_bound_count"] == 0
    assert summary["unresolved_pairs"] == []
    assert summary["minimum_swept_aabb_clearance_lower_bound_mm"] == pytest.approx(0.934278, abs=1e-6)

    minimum = summary["minimum_pair"]
    assert minimum["part"] == "ARM_REACH_TELESCOPIC_SLIDER | Front | sx-1 sy+1"
    assert minimum["underbody_component"] == "front_right_lower_arm_outer"
    assert minimum["clearance_lower_bound_mm"] > 0.0


def test_swept_aabb_path_covers_archived_monotone_insertion_translation():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    trajectory = report["trajectory"]
    assert trajectory["duration_s"] == 12.0
    assert trajectory["monotonicity_samples"] == 1201
    assert trajectory["front_target_x_m"] == pytest.approx(8.51, abs=1e-9)
    assert trajectory["rear_target_x_m"] == pytest.approx(5.79, abs=1e-9)
    assert trajectory["front_translation_range_m"] == pytest.approx([0.0, 1.39], abs=1e-9)
    assert trajectory["rear_translation_range_m"] == pytest.approx([-1.39, 0.0], abs=1e-9)
    assert report["robot_inventory"]["mesh_count_by_category"] == {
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


def test_swept_aabb_screen_does_not_claim_articulated_or_physical_validation():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    release = report["engineering_release"]
    assert release["status"] == "NOT_RELEASED"
    assert release["continuous_rigid_translation_of_static_deployed_mesh_bounds"] == "SCREENED"
    assert release["articulated_arm_swing_and_telescopic_extension"] == "NOT_INCLUDED_IN_CAD_SWEEP"
    assert release["exact_mesh_swept_volume"] == "NOT_PROVED; AABB_ENVELOPES_ONLY"
    assert release["underbody_oem_geometry_and_fitment"] == "NOT_VALIDATED"
    assert release["loaded_vehicle_lifting_or_physical_operation"] == "NOT_AUTHORIZED"
    assert report["engineering_status"] == {
        "P0-02": "PARTIAL",
        "ROB-01": "PARTIAL",
        "ROB-02": "BLOCKED",
        "MOB-01": "BLOCKED",
        "VEH-04": "BLOCKED",
        "INT-02": "PARTIAL",
    }
    assert any("Arm swing" in item or "Arm swing" in item for item in report["limitations"])

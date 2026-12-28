# SPDX-License-Identifier: Apache-2.0
import json
import math
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/dual_platform_insertion_frame_alignment_v1.json"
def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))
def test_both_rear_yaw_conventions_are_replayed_at_180hz():
    report = load_report()
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    assert len(report["checks"]) == 10
    assert report["trajectory"]["frame_count"] == 361
    assert report["trajectory"]["duration_s"] == pytest.approx(12.0)
    for key in ("legacy_rear_yaw_replay", "cad_candidate_rear_yaw_replay"):
        replay = report[key]
        assert replay["source_trajectory_frames"] == 361
        assert replay["duration_s"] == pytest.approx(12.0)
        assert replay["dense_sampled_configurations"] == 2161
        assert replay["dense_contact_sampling_hz"] == pytest.approx(180.0)
        assert replay["subdivisions_per_source_frame_interval"] == 6
        assert replay["maximum_time_step_ms"] == pytest.approx(1000.0 / 180.0)
        assert replay["source_trajectory_30hz_frame_consistency_max_m"] <= 1e-9
    assert report["legacy_rear_yaw_replay"]["rear_yaw_rad"] == pytest.approx(0.0)
    assert report["cad_candidate_rear_yaw_replay"]["rear_yaw_rad"] == pytest.approx(math.pi)
def test_dense_contact_and_distance_screens_are_clear_for_both_replays():
    report = load_report()
    for key in ("legacy_rear_yaw_replay", "cad_candidate_rear_yaw_replay"):
        replay = report[key]
        assert replay["unintended_robot_to_underbody_contact_sample_count"] == 0
        assert replay["unintended_robot_to_underbody_contact_pairs"] == []
        assert replay["first_unintended_contacts"] == []
        query = replay["distance_query"]
        assert query["sample_rate_hz"] == pytest.approx(10.0)
        assert query["sample_count"] == 121
        assert len(query["samples"]) == 121
        assert query["robot_collision_geom_count"] == 58
        assert query["vehicle_and_underbody_collision_geom_count"] == 53
        assert query["distance_pair_evaluation_count_per_sample_average"] == pytest.approx(3050.0)
        assert query["distance_pair_evaluation_count_total"] == 369050
        assert query["minimum_signed_distance_overall"]["distance_m"] > 0.0
        assert query["intended_roller_tyre_pairs_excluded"] == 2904
        assert query["unintended_roller_tyre_pairs_checked"] == 8712
    candidate_min = report["cad_candidate_rear_yaw_replay"]["distance_query"]["minimum_signed_distance_overall"]
    assert candidate_min["distance_mm"] == pytest.approx(15.945942, abs=1e-6)
    assert candidate_min["time_s"] == pytest.approx(10.8)
def test_candidate_platform_poses_and_roller_contact_timing_match_targets():
    report = load_report()
    candidate = report["cad_candidate_rear_yaw_replay"]
    assert candidate["final_roller_contacts_per_tyre"] == {
        "front_left": 6, "front_right": 6, "rear_left": 6, "rear_right": 6,
    }
    assert candidate["all_four_tyres_have_six_final_roller_contacts"]
    for tyre in ("front_left", "front_right", "rear_left", "rear_right"):
        assert candidate["first_contact_time_by_tyre_s"][tyre] == pytest.approx(9.616667, abs=1e-6)
        assert candidate["first_six_contact_time_by_tyre_s"][tyre] == pytest.approx(10.077778, abs=1e-6)
    for station in ("front", "rear"):
        pose = candidate["final_platform_pose"][station]
        assert max(abs(value) for value in pose["position_residual_mm"]) <= 0.2
        assert pose["final_yaw_rad"] == pytest.approx(math.pi, abs=1e-8)
def test_insertion_replay_keeps_continuous_and_physical_release_blocked():
    report = load_report()
    release = report["engineering_release"]
    assert release["status"] == "NOT_RELEASED"
    assert release["continuous_swept_volume"] == "NOT_VALIDATED_FOR_FULL_CAD_OR_OEM_GEOMETRY"
    assert release["underbody_oem_geometry"] == "PROVISIONAL_PROXY_MODELS"
    assert release["collision_robot_geometry"] == "SIMPLIFIED_MUJOCO_BOX_CAPSULE_AND_CYLINDER_PROXIES"
    assert report["engineering_status"] == {
        "P0-02": "PARTIAL", "ROB-01": "PARTIAL", "ROB-02": "BLOCKED",
        "MOB-01": "BLOCKED", "VEH-04": "BLOCKED", "INT-02": "PARTIAL",
    }
    assert any("not a continuous swept-volume certificate for the 508-mesh CAD assembly" in item for item in report["limitations"])


def test_adaptive_interval_certificate_bounds_continuous_proxy_clearance():
    report = load_report()
    assert report["status"] == (
        "CONTINUOUS_MUJOCO_PROXY_SWEPT_CLEARANCE_PASSES_NOT_OEM_OR_PHYSICAL_INSERTION_VALIDATION"
    )
    for key in ("legacy_rear_yaw_replay", "cad_candidate_rear_yaw_replay"):
        screen = report[key]["conservative_continuous_proxy_swept_volume_screen"]
        assert screen["passed"]
        assert screen["articulated_radius_bound_verified"]
        assert screen["measured_max_articulated_geom_radius_upper_bound_m"] < 1.0
        assert screen["articulated_geom_radius_record_count"] == 56
        assert screen["robot_obstacle_pair_count_excluding_intended_roller_tyre"] == 3050
        assert screen["initial_interval_width_s"] == pytest.approx(0.1)
        assert screen["initial_interval_count_per_pair"] == 120
        assert screen["intended_roller_tyre_pairs_excluded"] == 24
        assert screen["unintended_roller_tyre_pairs_included"] == 72
        assert screen["refinement_target_lower_bound_mm"] == pytest.approx(5.0)
        assert screen["minimum_conservative_interval_lower_bound_mm"] >= 5.0
        assert screen["minimum_conservative_interval_lower_bound_mm"] == pytest.approx(5.085795, abs=1e-6)
        assert screen["refinement_target_unmet_but_positive_interval_count"] == 0
        assert screen["unresolved_interval_count"] == 0
        assert screen["observed_collision_count"] == 0
        assert screen["maximum_subdivision_depth_reached"] == 1
        assert screen["certified_interval_count"] == 366384
        assert screen["subdivided_interval_count"] == 384
        assert screen["distance_evaluation_count"] == 366768
        assert screen["minimum_lower_bound_witness"]["lower_bound_mm"] > 5.0

    release = report["engineering_release"]
    assert release["simplified_mujoco_proxy_swept_clearance"] == (
        "CONSERVATIVE_CONTINUOUS_INTERVAL_BOUND_PASSES"
    )
    assert release["status"] == "NOT_RELEASED"

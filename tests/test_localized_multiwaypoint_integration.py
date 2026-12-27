# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import runpy
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mobility/generate_compact_v2_localized_multiwaypoint_route_v2.py"


def test_localized_four_waypoint_scenario_corrects_wheel_odometry_drift():
    build = runpy.run_path(str(SCRIPT))["build_simulation"]
    rows, summary = build()
    results = summary["measured_results"]
    counts = summary["sensor_counts"]
    assert summary["status"] == "COMPLETE"
    assert summary["completed_waypoints"] == [
        "approach_entry", "lateral_alignment", "heading_alignment", "final_centering"
    ]
    assert summary["route_completion_time_s"] < 10.0
    assert counts["imu_available_samples"] > 300
    assert counts["external_pose_available_samples"] > 300
    assert counts["external_pose_accepted_samples"] > 300
    assert counts["external_pose_rejected_samples"] == 0
    assert results["estimated_gyro_bias_rad_s"] == pytest.approx(
        summary["plant_model"]["imu"]["gyro_bias_rad_s"], abs=0.003
    )
    assert results["fused_final_error_to_truth_midpoint"]["position_error_m"] < 0.01
    assert results["wheel_odometry_final_error_to_truth_midpoint"]["position_error_m"] > 0.008
    assert results["fused_final_error_to_truth_midpoint"]["position_error_m"] < results[
        "wheel_odometry_final_error_to_truth_midpoint"
    ]["position_error_m"]
    assert len(rows) > 800

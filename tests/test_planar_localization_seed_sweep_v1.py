# SPDX-License-Identifier: Apache-2.0
import json

from simulation.experiments.navigation.audit_planar_localization_seed_sweep_v1 import (
    build_report,
    run_seed,
    write_report,
)


def test_seed_run_is_reproducible_and_rejects_injected_external_outliers():
    first = run_seed(20261228)
    second = run_seed(20261228)
    assert first == second
    assert first["steps"] == 500
    assert first["injected_external_outliers"] > 0
    assert first["external_pose_rejected_samples"] == first["injected_external_outliers"]
    assert first["external_pose_accepted_samples"] > 0
    assert abs(first["estimated_gyro_bias_rad_s"] - first["true_gyro_bias_rad_s"]) < 0.004
    assert first["final_fused_position_error_m"] < first["final_wheel_position_error_m"]


def test_multiseed_report_compares_fusion_with_wheel_only_odometry():
    report = build_report((20261228, 20261229, 20261230, 20261231))
    assert report["seed_count"] == 4
    assert report["fused_final_position_better_than_wheel_only_seed_count"] == 4
    assert report["mean_metrics"]["final_fused_position_error_m"] < \
        report["mean_metrics"]["final_wheel_position_error_m"]
    assert report["status"] == "SOFTWARE_MONTE_CARLO_NOT_SENSOR_CALIBRATION_OR_FIELD_VALIDATION"


def test_seed_sweep_exports_summary_and_one_csv_row_per_seed(tmp_path):
    json_path, csv_path = write_report(tmp_path, (20261228, 20261229))
    data = json.loads(json_path.read_text())
    rows = csv_path.read_text().splitlines()
    assert data["seed_count"] == 2
    assert len(rows) == 3
    assert rows[0].startswith("seed,steps,duration_s")

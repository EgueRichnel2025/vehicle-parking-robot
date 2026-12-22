import csv
import importlib.util
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/analyze_tr24x5_dual_screw_loadshare_measurements_v1.py"
TEMPLATE = ROOT / "simulation/results/tr24x5_dual_screw_loadshare_measurements_template_v1.csv"


def _module():
    spec = importlib.util.spec_from_file_location("dual_screw_measurement_analysis_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _valid_row(module, repetition=1):
    predicted = module.LOADSHARE.evaluate_split(420.0, 28.0, 0.12, 0.12, f"rep{repetition}")
    return {
        "test_id": "BENCH-001", "date": "2026-12-22", "rig_configuration_id": "TR24X5-RIG-A",
        "operator": "operator-01", "payload_mass_kg": "420", "eccentricity_mm_positive_to_right": "28",
        "direction": "raise", "speed_rpm": "30", "repetition": str(repetition), "stable_window_s": "10",
        "left_support_reaction_N": str(predicted["left_vertical_reaction_N"]),
        "right_support_reaction_N": str(predicted["right_vertical_reaction_N"]),
        "left_screw_torque_Nm": str(predicted["left_screw_thread_torque_Nm"]),
        "right_screw_torque_Nm": str(predicted["right_screw_thread_torque_Nm"]),
        "left_screw_speed_rpm": "30", "right_screw_speed_rpm": "30",
        "left_thread_mu_apparent": "0.12", "right_thread_mu_apparent": "0.12",
        "left_mu_source_test_id": "SCREW-L-001", "right_mu_source_test_id": "SCREW-R-001",
        "calibration_id_left_support": "LC-L-CAL-01", "calibration_id_right_support": "LC-R-CAL-01",
        "calibration_id_left_torque": "TC-L-CAL-01", "calibration_id_right_torque": "TC-R-CAL-01",
        "uncertainty_left_support_N": "2", "uncertainty_right_support_N": "2",
        "uncertainty_left_torque_Nm": "0.01", "uncertainty_right_torque_Nm": "0.01",
        "temperature_C": "24", "lubricant": "ISO-VG-68", "notes": "synthetic test fixture only",
    }


def _write_csv(path, rows):
    with TEMPLATE.open(newline="", encoding="utf-8") as handle:
        fields = next(csv.reader(handle))
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def test_empty_template_returns_awaiting_measurements_without_fabricated_data(tmp_path):
    module = _module()
    report = module.analyze(TEMPLATE, tmp_path / "empty.json")
    assert report["status"] == "awaiting_measurements"
    assert report["measurement_rows"] == 0
    assert report["sample_comparisons"] == []
    assert report["group_summaries"] == []
    assert (tmp_path / "empty.json").is_file()


def test_measured_pair_reactions_and_torques_reproduce_the_static_split_model(tmp_path):
    module = _module()
    source = tmp_path / "measurements.csv"
    _write_csv(source, [_valid_row(module)])
    report = module.analyze(source, None)
    sample = report["sample_comparisons"][0]
    comparison = sample["model_comparison"]
    assert report["status"] == "measurements_summarized"
    assert report["measurement_rows"] == 1
    assert sample["calibration_metadata_complete"] is True
    assert math.isclose(sample["measured_left_torque_share"], comparison["predicted_left_torque_share"], abs_tol=1e-6)
    assert abs(comparison["vertical_equilibrium_error_N"]) < 1e-6
    assert abs(comparison["left_torque_share_error_percentage_points"]) < 1e-6
    assert abs(comparison["total_torque_error_percent"]) < 1e-6


def test_replicates_are_grouped_and_report_mean_and_standard_deviation(tmp_path):
    module = _module()
    source = tmp_path / "measurements.csv"
    row1 = _valid_row(module, 1)
    row2 = _valid_row(module, 2)
    row2["left_screw_torque_Nm"] = str(float(row2["left_screw_torque_Nm"]) * 1.02)
    _write_csv(source, [row1, row2])
    report = module.analyze(source, None)
    assert report["measurement_rows"] == 2
    assert report["group_count"] == 1
    group = report["group_summaries"][0]
    assert group["n_repetitions"] == 2
    assert group["measured_left_torque_share_std"] > 0
    assert group["model_comparison_available"] is True


def test_friction_inputs_must_be_paired(tmp_path):
    module = _module()
    source = tmp_path / "measurements.csv"
    row = _valid_row(module)
    row["right_thread_mu_apparent"] = ""
    _write_csv(source, [row])
    with pytest.raises(ValueError, match="both apparent thread-friction"):
        module.analyze(source, None)


def test_missing_friction_values_are_not_inferred_from_torque(tmp_path):
    module = _module()
    source = tmp_path / "measurements.csv"
    row = _valid_row(module)
    row["left_thread_mu_apparent"] = ""
    row["right_thread_mu_apparent"] = ""
    row["left_mu_source_test_id"] = ""
    row["right_mu_source_test_id"] = ""
    _write_csv(source, [row])
    report = module.analyze(source, None)
    sample = report["sample_comparisons"][0]
    assert sample["model_comparison"] is None
    assert sample["model_comparison_status"] == "no_thread_friction_inputs"
    assert report["group_summaries"][0]["model_comparison_available"] is False


def test_calibration_identifiers_are_reported_as_traceability_gaps(tmp_path):
    module = _module()
    source = tmp_path / "measurements.csv"
    row = _valid_row(module)
    row["calibration_id_left_torque"] = ""
    _write_csv(source, [row])
    report = module.analyze(source, None)
    assert report["rows_missing_calibration_ids"] == 1
    assert report["sample_comparisons"][0]["calibration_metadata_complete"] is False
    assert any("lack calibration identifiers" in warning for warning in report["warnings"])


def test_lowering_direction_is_rejected_in_this_raising_only_comparison(tmp_path):
    module = _module()
    source = tmp_path / "measurements.csv"
    row = _valid_row(module)
    row["direction"] = "lower"
    _write_csv(source, [row])
    with pytest.raises(ValueError, match="direction must be raise"):
        module.analyze(source, None)


def test_invalid_eccentricity_is_rejected_by_the_underlying_load_model(tmp_path):
    module = _module()
    source = tmp_path / "measurements.csv"
    row = _valid_row(module)
    row["eccentricity_mm_positive_to_right"] = "141"
    _write_csv(source, [row])
    with pytest.raises(ValueError, match="load eccentricity"):
        module.analyze(source, None)


def test_analysis_does_not_assign_engineering_pass_fail_or_safety_authority(tmp_path):
    module = _module()
    source = tmp_path / "measurements.csv"
    _write_csv(source, [_valid_row(module)])
    report = module.analyze(source, None)
    assert "decision" not in report
    assert any("without pass/fail" in item for item in report["limitations"])
    assert any("No bearing selection" in item for item in report["limitations"])

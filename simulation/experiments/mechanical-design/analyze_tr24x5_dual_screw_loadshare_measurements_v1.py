#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare synchronized dual-screw bench measurements with the static V4 load-share model.

The input is one stabilized, synchronized measurement window per repetition.
This tool does not infer missing thread friction, interpolate missing readings,
or claim engineering/safety acceptance.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
MEASUREMENTS_CSV = ROOT / "simulation/results/tr24x5_dual_screw_loadshare_measurements_template_v1.csv"
OUTPUT_JSON = ROOT / "simulation/results/tr24x5_dual_screw_loadshare_measurement_analysis_v1.json"
LOADSHARE_SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_twin_screw_loadshare_v1.py"

REQUIRED_COLUMNS = (
    "test_id", "date", "rig_configuration_id", "operator", "payload_mass_kg",
    "eccentricity_mm_positive_to_right", "direction", "speed_rpm", "repetition",
    "stable_window_s", "left_support_reaction_N", "right_support_reaction_N",
    "left_screw_torque_Nm", "right_screw_torque_Nm", "left_screw_speed_rpm",
    "right_screw_speed_rpm", "left_thread_mu_apparent", "right_thread_mu_apparent",
    "left_mu_source_test_id", "right_mu_source_test_id",
    "calibration_id_left_support", "calibration_id_right_support",
    "calibration_id_left_torque", "calibration_id_right_torque",
)
NUMERIC_FIELDS = (
    "payload_mass_kg", "eccentricity_mm_positive_to_right", "speed_rpm", "repetition",
    "stable_window_s", "left_support_reaction_N", "right_support_reaction_N",
    "left_screw_torque_Nm", "right_screw_torque_Nm", "left_screw_speed_rpm",
    "right_screw_speed_rpm",
)
OPTIONAL_NUMERIC_FIELDS = (
    "left_thread_mu_apparent", "right_thread_mu_apparent",
    "uncertainty_left_support_N", "uncertainty_right_support_N",
    "uncertainty_left_torque_Nm", "uncertainty_right_torque_Nm", "temperature_C",
)


def _load_loadshare_model():
    spec = importlib.util.spec_from_file_location("tr24x5_loadshare_model_for_measurements", LOADSHARE_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot import load-share model: {LOADSHARE_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LOADSHARE = _load_loadshare_model()


def _number(row: dict[str, str], field: str, *, required: bool = True) -> float | None:
    raw = (row.get(field) or "").strip()
    if not raw:
        if required:
            raise ValueError(f"Missing value in column {field!r}")
        return None
    try:
        value = float(raw.replace(",", "."))
    except ValueError as exc:
        raise ValueError(f"Invalid numeric value {raw!r} in {field!r}") from exc
    if not math.isfinite(value):
        raise ValueError(f"Non-finite numeric value in {field!r}")
    return value


def _mean(values: list[float]) -> float | None:
    return statistics.mean(values) if values else None


def _std(values: list[float]) -> float | None:
    return statistics.stdev(values) if len(values) > 1 else (0.0 if values else None)


def _rounded(value: float | None, digits: int = 6) -> float | None:
    return round(value, digits) if value is not None else None


def analyze(measurement_path: Path = MEASUREMENTS_CSV, output_path: Path | None = OUTPUT_JSON) -> dict[str, Any]:
    if not measurement_path.exists():
        raise FileNotFoundError(f"Measurement CSV not found: {measurement_path}")
    with measurement_path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        headers = set(reader.fieldnames or [])
        missing = sorted(set(REQUIRED_COLUMNS) - headers)
        if missing:
            raise ValueError(f"Measurement CSV is missing required columns: {missing}")
        raw_rows = [row for row in reader if any((value or "").strip() for value in row.values())]

    warnings = [
        "The template is intentionally empty until synchronized bench measurements are entered.",
        "Thread friction values must come from a traceable single-screw characterization; this tool never infers them from torque alone.",
        "The V4 comparison is a reduced static two-support model, not a physical validation or safety acceptance.",
        "Only quasi-static raising rows are compared with the current raising-torque model; lowering, acceleration and transient reversals are outside scope.",
    ]
    if not raw_rows:
        report = {
            "study": "tr24x5_dual_screw_loadshare_measurement_analysis_v1",
            "status": "awaiting_measurements",
            "source_csv": str(measurement_path),
            "measurement_rows": 0,
            "sample_comparisons": [],
            "group_summaries": [],
            "warnings": warnings,
            "limitations": [
                "No experimental measurement has been performed or supplied.",
                "No bearing, shaft, motor or lifting safety decision is made.",
            ],
        }
        if output_path is not None:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return report

    sample_comparisons: list[dict[str, Any]] = []
    metadata_incomplete_rows = 0
    for line_number, row in enumerate(raw_rows, start=2):
        optional_metadata_fields = (
            "left_thread_mu_apparent", "right_thread_mu_apparent",
            "left_mu_source_test_id", "right_mu_source_test_id",
            "calibration_id_left_support", "calibration_id_right_support",
            "calibration_id_left_torque", "calibration_id_right_torque",
        )
        missing_values = [field for field in REQUIRED_COLUMNS if not (row.get(field) or "").strip()
                          and field not in optional_metadata_fields]
        if missing_values:
            raise ValueError(f"CSV line {line_number}: missing values in {missing_values}")
        values = {field: _number(row, field) for field in NUMERIC_FIELDS}
        optional = {field: _number(row, field, required=False) for field in OPTIONAL_NUMERIC_FIELDS}

        if values["payload_mass_kg"] <= 0:
            raise ValueError(f"CSV line {line_number}: payload_mass_kg must be positive")
        if values["speed_rpm"] <= 0 or values["left_screw_speed_rpm"] <= 0 or values["right_screw_speed_rpm"] <= 0:
            raise ValueError(f"CSV line {line_number}: measured speeds must be positive")
        if values["stable_window_s"] <= 0:
            raise ValueError(f"CSV line {line_number}: stable_window_s must be positive")
        if values["repetition"] < 1 or not values["repetition"].is_integer():
            raise ValueError(f"CSV line {line_number}: repetition must be a positive integer")
        for field in ("left_support_reaction_N", "right_support_reaction_N", "left_screw_torque_Nm", "right_screw_torque_Nm"):
            if values[field] <= 0:
                raise ValueError(f"CSV line {line_number}: {field} must be positive")
        if row["direction"].strip().lower() not in ("raise", "raising", "up", "montee", "montée"):
            raise ValueError(f"CSV line {line_number}: direction must be raise/raising/up for this model")

        mu_left = optional["left_thread_mu_apparent"]
        mu_right = optional["right_thread_mu_apparent"]
        if (mu_left is None) != (mu_right is None):
            raise ValueError(f"CSV line {line_number}: provide both apparent thread-friction coefficients or neither")
        if mu_left is not None and (not 0 <= mu_left < 1 or not 0 <= mu_right < 1):
            raise ValueError(f"CSV line {line_number}: apparent thread-friction coefficients must be in [0, 1)")
        if mu_left is not None:
            missing_mu_sources = [field for field in ("left_mu_source_test_id", "right_mu_source_test_id")
                                  if not (row.get(field) or "").strip()]
        else:
            missing_mu_sources = []

        for field in ("uncertainty_left_support_N", "uncertainty_right_support_N",
                      "uncertainty_left_torque_Nm", "uncertainty_right_torque_Nm"):
            if optional[field] is not None and optional[field] < 0:
                raise ValueError(f"CSV line {line_number}: {field} must be non-negative")

        measured_reaction_total = values["left_support_reaction_N"] + values["right_support_reaction_N"]
        measured_torque_total = values["left_screw_torque_Nm"] + values["right_screw_torque_Nm"]
        measured_left_reaction_share = values["left_support_reaction_N"] / measured_reaction_total
        measured_right_reaction_share = values["right_support_reaction_N"] / measured_reaction_total
        measured_left_torque_share = values["left_screw_torque_Nm"] / measured_torque_total
        measured_right_torque_share = values["right_screw_torque_Nm"] / measured_torque_total

        predicted = None
        comparison = None
        if mu_left is not None:
            predicted = LOADSHARE.evaluate_split(
                payload_mass_kg=values["payload_mass_kg"],
                eccentricity_mm=values["eccentricity_mm_positive_to_right"],
                mu_left=mu_left,
                mu_right=mu_right,
                case_id=f"measured_row_{line_number}",
            )
            expected_total = predicted["total_supported_vertical_load_N"]
            comparison = {
                "predicted_left_vertical_reaction_N": _rounded(predicted["left_vertical_reaction_N"]),
                "predicted_right_vertical_reaction_N": _rounded(predicted["right_vertical_reaction_N"]),
                "predicted_left_torque_Nm": _rounded(predicted["left_screw_thread_torque_Nm"]),
                "predicted_right_torque_Nm": _rounded(predicted["right_screw_thread_torque_Nm"]),
                "predicted_left_torque_share": _rounded(predicted["left_screw_torque_share"]),
                "predicted_right_torque_share": _rounded(predicted["right_screw_torque_share"]),
                "vertical_equilibrium_error_N": _rounded(measured_reaction_total - expected_total),
                "vertical_equilibrium_error_percent": _rounded(100.0 * (measured_reaction_total - expected_total) / expected_total),
                "left_reaction_error_percent": _rounded(100.0 * (values["left_support_reaction_N"] - predicted["left_vertical_reaction_N"]) / predicted["left_vertical_reaction_N"]),
                "right_reaction_error_percent": _rounded(100.0 * (values["right_support_reaction_N"] - predicted["right_vertical_reaction_N"]) / predicted["right_vertical_reaction_N"]),
                "left_torque_share_error_percentage_points": _rounded(100.0 * (measured_left_torque_share - predicted["left_screw_torque_share"])),
                "right_torque_share_error_percentage_points": _rounded(100.0 * (measured_right_torque_share - predicted["right_screw_torque_share"])),
                "total_torque_error_percent": _rounded(100.0 * (measured_torque_total - predicted["total_pair_screw_torque_Nm"]) / predicted["total_pair_screw_torque_Nm"]),
            }

        calibration_fields = (
            "calibration_id_left_support", "calibration_id_right_support",
            "calibration_id_left_torque", "calibration_id_right_torque",
        )
        missing_calibration = [field for field in calibration_fields if not (row.get(field) or "").strip()]
        metadata_gaps = missing_calibration + missing_mu_sources
        if metadata_gaps:
            metadata_incomplete_rows += 1

        sample_comparisons.append({
            "csv_line": line_number,
            "test_id": row["test_id"].strip(),
            "date": row["date"].strip(),
            "rig_configuration_id": row["rig_configuration_id"].strip(),
            "operator": row["operator"].strip(),
            "payload_mass_kg": values["payload_mass_kg"],
            "eccentricity_mm_positive_to_right": values["eccentricity_mm_positive_to_right"],
            "direction": row["direction"].strip(),
            "speed_rpm": values["speed_rpm"],
            "repetition": int(values["repetition"]),
            "measured_left_reaction_share": _rounded(measured_left_reaction_share),
            "measured_right_reaction_share": _rounded(measured_right_reaction_share),
            "measured_left_torque_share": _rounded(measured_left_torque_share),
            "measured_right_torque_share": _rounded(measured_right_torque_share),
            "measured_total_vertical_reaction_N": _rounded(measured_reaction_total),
            "measured_total_screw_torque_Nm": _rounded(measured_torque_total),
            "left_thread_mu_apparent": mu_left,
            "right_thread_mu_apparent": mu_right,
            "left_mu_source_test_id": row["left_mu_source_test_id"].strip(),
            "right_mu_source_test_id": row["right_mu_source_test_id"].strip(),
            "calibration_metadata_complete": not metadata_gaps,
            "missing_calibration_or_mu_source_fields": metadata_gaps,
            "model_comparison": comparison,
            "model_comparison_status": "computed_from_traceable_mu_inputs" if comparison else "no_thread_friction_inputs",
        })

    group_keys = ("rig_configuration_id", "payload_mass_kg", "eccentricity_mm_positive_to_right", "speed_rpm",
                  "left_thread_mu_apparent", "right_thread_mu_apparent")
    groups: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    for row in sample_comparisons:
        groups[tuple(row[key] for key in group_keys)].append(row)
    group_summaries = []
    for key, rows in sorted(groups.items(), key=lambda item: tuple(str(x) for x in item[0])):
        entry = {field: value for field, value in zip(group_keys, key)}
        entry["n_repetitions"] = len(rows)
        for field in (
            "measured_left_reaction_share", "measured_right_reaction_share",
            "measured_left_torque_share", "measured_right_torque_share",
            "measured_total_vertical_reaction_N", "measured_total_screw_torque_Nm",
        ):
            values_for_field = [row[field] for row in rows]
            entry[field + "_mean"] = _rounded(_mean(values_for_field))
            entry[field + "_std"] = _rounded(_std(values_for_field))
        compared = [row["model_comparison"] for row in rows if row["model_comparison"] is not None]
        if compared:
            entry["model_comparison_available"] = True
            for field in (
                "vertical_equilibrium_error_percent", "left_reaction_error_percent",
                "right_reaction_error_percent", "left_torque_share_error_percentage_points",
                "right_torque_share_error_percentage_points", "total_torque_error_percent",
            ):
                field_values = [row[field] for row in compared]
                entry[field + "_mean"] = _rounded(_mean(field_values))
                entry[field + "_std"] = _rounded(_std(field_values))
        else:
            entry["model_comparison_available"] = False
        group_summaries.append(entry)

    report = {
        "study": "tr24x5_dual_screw_loadshare_measurement_analysis_v1",
        "status": "measurements_summarized",
        "source_csv": str(measurement_path),
        "measurement_rows": len(sample_comparisons),
        "group_count": len(group_summaries),
        "rows_missing_calibration_ids": metadata_incomplete_rows,
        "sample_comparisons": sample_comparisons,
        "group_summaries": group_summaries,
        "warnings": warnings + (["Some rows lack calibration identifiers; their numerical values are summarized but are not fully traceable."] if metadata_incomplete_rows else []),
        "limitations": [
            "The comparison uses the rigid two-support model and the current assumed mechanism mass, support span, wedge angle and thread geometry.",
            "Thread-friction coefficients are accepted only as paired external inputs traced to separate screw characterization tests.",
            "No interpolation is performed for missing friction, calibration or sensor data.",
            "Differences between measured and predicted values are reported without pass/fail or safety thresholds.",
            "No bearing selection, shaft approval, structural qualification, motor sizing or vehicle-lifting safety approval is produced.",
        ],
    }
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=MEASUREMENTS_CSV)
    parser.add_argument("--output", type=Path, default=OUTPUT_JSON)
    args = parser.parse_args()
    report = analyze(args.input, args.output)
    print(json.dumps({
        "status": report["status"],
        "measurement_rows": report["measurement_rows"],
        "group_count": report.get("group_count", 0),
        "rows_missing_calibration_ids": report.get("rows_missing_calibration_ids", 0),
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()

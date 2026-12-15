#!/usr/bin/env python3
"""Compare directly corresponding V8 metrology dimensions without accepting fit.

Only the measured RHS outer width and saddle pocket opening width are paired.
The uncertainty interval is a conservative sum of expanded uncertainties. It is
not a tolerance stack, fit decision, contact model, FEA input, or release gate.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any
import sys

# Allow direct execution and importlib-based test loading from the repository.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from front_arm_v8_joint_metrology_v1 import validate_record  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_INPUT = ROOT / "cad/reports/robot/front_arm_v8_joint_metrology_input_v1.json"
DEFAULT_OUTPUT = ROOT / "cad/reports/robot/front_arm_v8_joint_geometry_consistency_v1.json"


def _width_comparison(validation: dict[str, Any]) -> dict[str, Any]:
    summaries = validation["summaries"]
    rhs = summaries.get("rhs.outer_width_mm", {})
    pocket = summaries.get("saddle.pocket_opening_width_mm", {})
    if rhs.get("status") != "recorded" or pocket.get("status") != "recorded":
        return {
            "status": "insufficient_measurements",
            "rhs_outer_width_mm": rhs.get("status", "missing"),
            "saddle_pocket_opening_width_mm": pocket.get("status", "missing"),
            "clearance_interval_mm": None,
            "interpretation": "Both dimensions need three valid observations and measurement metadata.",
        }

    nominal = pocket["mean_mm"] - rhs["mean_mm"]
    uncertainty_bound = pocket["expanded_uncertainty_mm"] + rhs["expanded_uncertainty_mm"]
    lower = nominal - uncertainty_bound
    upper = nominal + uncertainty_bound
    if lower > 0:
        status = "positive_dimensional_difference_interval"
    elif upper < 0:
        status = "negative_dimensional_difference_interval"
    else:
        status = "dimensional_difference_interval_crosses_zero"

    return {
        "status": status,
        "comparison": "saddle pocket opening width minus RHS outer width",
        "rhs_outer_width_mean_mm": rhs["mean_mm"],
        "saddle_pocket_opening_width_mean_mm": pocket["mean_mm"],
        "central_dimensional_difference_mm": nominal,
        "conservative_expanded_uncertainty_bound_mm": uncertainty_bound,
        "clearance_interval_mm": {"lower": lower, "upper": upper},
        "uncertainty_method": "sum of the two reported expanded uncertainties; conservative interval only",
        "interpretation": (
            "This is a one-dimensional comparison of reported means. It does not account for datum alignment, "
            "local form, corner radii, angular error, deformation, measurement covariance or assembly condition. "
            "It is not a physical fit/clearance acceptance decision."
        ),
    }


def analyze(record: dict[str, Any]) -> dict[str, Any]:
    validation = validate_record(record)
    comparison = _width_comparison(validation)
    invalid = bool(validation["errors"])
    return {
        "schema_version": "1.0",
        "study": "front_arm_v8_joint_geometry_consistency_v1",
        "status": "invalid_input" if invalid else comparison["status"],
        "metrology_status": validation["status"],
        "measurement_definitions_complete": validation["measurement_definitions_complete"],
        "measurement_definitions_expected": validation["measurement_definitions_expected"],
        "comparisons": {"rhs_to_saddle_width": comparison},
        "fit_acceptance": None,
        "fea_restart_authorized": False,
        "manufacturing_release_authorized": False,
        "validation_errors": validation["errors"],
        "warnings": [
            "A positive dimensional difference is not proof of assembly clearance.",
            "No datum alignment, local geometry, contact, tolerance acceptance or weld quality is evaluated.",
            "A complete comparison remains pending engineering review and cannot authorize FEA or fabrication.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    try:
        record = json.loads(args.input.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"INPUT_ERROR: {exc}")
        return 1
    if not isinstance(record, dict):
        print("INPUT_ERROR: root JSON value must be an object")
        return 1
    report = analyze(record)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("STATUS", report["status"])
    print("METROLOGY", report["metrology_status"])
    print("WIDTH_COMPARISON", report["comparisons"]["rhs_to_saddle_width"]["status"])
    print("FIT_ACCEPTANCE", report["fit_acceptance"])
    print("REPORT", args.output)
    return 1 if report["validation_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())

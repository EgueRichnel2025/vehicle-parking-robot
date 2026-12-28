#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parametric sensitivity screen for a tight parking bay and sedan envelope.

The sweep dimensions are analyst-selected perturbations around provisional
reference values, not manufacturer dimensions or manufacturing tolerances.
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
from pathlib import Path
import sys
from typing import Any

import mujoco

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.simulation.parking_geometry import OrientedRectangle2D, separating_axis_margin_m
from src.simulation.slow_parking_path import PathReference
from simulation.experiments.parking.simulate_tight_bay_parking_maneuver_v1 import (
    SOURCE_SCENE,
    SLOT_CENTER_X_M,
    SLOT_CENTER_Y_M,
    SLOT_DEPTH_M,
    SLOT_WIDTH_M,
    VEHICLE_LENGTH_M,
    VEHICLE_WIDTH_M,
    _parked_vehicle_rectangles,
    build_parking_path,
)

LENGTH_DELTAS_M = (-0.040, 0.0, 0.040)
WIDTH_DELTAS_M = (-0.040, 0.0, 0.040)
SLOT_WIDTH_DELTAS_M = (-0.100, 0.0, 0.100)
SLOT_DEPTH_DELTAS_M = (-0.300, 0.0, 0.100)
SAMPLE_PERIOD_S = 0.10


def _slot_margins(reference: PathReference, length_m: float, width_m: float,
                  slot_width_m: float, slot_depth_m: float) -> dict[str, float]:
    half_x = (
        abs(math.cos(reference.yaw_rad)) * length_m / 2.0
        + abs(math.sin(reference.yaw_rad)) * width_m / 2.0
    )
    half_y = (
        abs(math.sin(reference.yaw_rad)) * length_m / 2.0
        + abs(math.cos(reference.yaw_rad)) * width_m / 2.0
    )
    return {
        "left_x_margin_m": reference.x_m - half_x - (SLOT_CENTER_X_M - slot_width_m / 2.0),
        "right_x_margin_m": (SLOT_CENTER_X_M + slot_width_m / 2.0) - (reference.x_m + half_x),
        "near_y_margin_m": reference.y_m - half_y - (SLOT_CENTER_Y_M - slot_depth_m / 2.0),
        "far_y_margin_m": (SLOT_CENTER_Y_M + slot_depth_m / 2.0) - (reference.y_m + half_y),
    }


def run_sweep(sample_period_s: float = SAMPLE_PERIOD_S) -> dict[str, Any]:
    if not math.isfinite(sample_period_s) or sample_period_s <= 0.0:
        raise ValueError("sample_period_s must be finite and positive")
    model = mujoco.MjModel.from_xml_path(str(SOURCE_SCENE))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    parked = _parked_vehicle_rectangles(mujoco, model, data)
    path = build_parking_path()
    states = path.sample(sample_period_s)
    cases = []
    for length_delta, width_delta, slot_width_delta, slot_depth_delta in itertools.product(
        LENGTH_DELTAS_M, WIDTH_DELTAS_M, SLOT_WIDTH_DELTAS_M, SLOT_DEPTH_DELTAS_M
    ):
        length_m = VEHICLE_LENGTH_M + length_delta
        width_m = VEHICLE_WIDTH_M + width_delta
        slot_width_m = SLOT_WIDTH_M + slot_width_delta
        slot_depth_m = SLOT_DEPTH_M + slot_depth_delta
        if min(length_m, width_m, slot_width_m, slot_depth_m) <= 0.0:
            raise ValueError("sweep produced a non-positive geometry dimension")

        min_path_parked_margin = math.inf
        min_path_margin_state = None
        for state in states:
            active = OrientedRectangle2D(
                state.x_m, state.y_m, state.yaw_rad,
                length_m, width_m, "active_vehicle_proxy",
            )
            for neighbour in parked:
                margin = separating_axis_margin_m(active, neighbour)
                if margin < min_path_parked_margin:
                    min_path_parked_margin = margin
                    min_path_margin_state = {
                        "time_s": state.time_s,
                        "segment_id": state.segment_id,
                        "neighbour_id": neighbour.object_id,
                    }

        final_state = path.evaluate(path.duration_s)
        margins = _slot_margins(final_state, length_m, width_m, slot_width_m, slot_depth_m)
        min_slot_margin = min(margins.values())
        fits_bay = min_slot_margin > 0.0
        clear_of_parked = min_path_parked_margin > 0.0
        case = {
            "vehicle_length_m": length_m,
            "vehicle_width_m": width_m,
            "slot_width_m": slot_width_m,
            "slot_depth_m": slot_depth_m,
            "vehicle_length_delta_m": length_delta,
            "vehicle_width_delta_m": width_delta,
            "slot_width_delta_m": slot_width_delta,
            "slot_depth_delta_m": slot_depth_delta,
            **margins,
            "minimum_slot_margin_m": min_slot_margin,
            "minimum_path_margin_to_parked_vehicles_m": min_path_parked_margin,
            "minimum_path_margin_state": min_path_margin_state,
            "fits_target_slot": fits_bay,
            "clear_of_parked_vehicle_envelopes": clear_of_parked,
            "screen_passed": fits_bay and clear_of_parked,
        }
        cases.append(case)

    baseline = min(
        cases,
        key=lambda case: abs(case["vehicle_length_delta_m"])
        + abs(case["vehicle_width_delta_m"])
        + abs(case["slot_width_delta_m"])
        + abs(case["slot_depth_delta_m"]),
    )
    passed = [case for case in cases if case["screen_passed"]]
    failed = [case for case in cases if not case["screen_passed"]]
    return {
        "schema_version": 1,
        "scenario": "tight_bay_parking_dimension_sensitivity_v1",
        "status": "ANALYST_SELECTED_GEOMETRY_PERTURBATION_NOT_OEM_TOLERANCE_OR_PHYSICAL_VALIDATION",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "mujoco_version": mujoco.__version__,
        "sample_period_s": sample_period_s,
        "path_sample_count": len(states),
        "parked_vehicle_count": len(parked),
        "baseline_reference_dimensions_m": {
            "vehicle_length_m": VEHICLE_LENGTH_M,
            "vehicle_width_m": VEHICLE_WIDTH_M,
            "slot_width_m": SLOT_WIDTH_M,
            "slot_depth_m": SLOT_DEPTH_M,
        },
        "sweep_perturbations_m": {
            "vehicle_length_delta_m": list(LENGTH_DELTAS_M),
            "vehicle_width_delta_m": list(WIDTH_DELTAS_M),
            "slot_width_delta_m": list(SLOT_WIDTH_DELTAS_M),
            "slot_depth_delta_m": list(SLOT_DEPTH_DELTAS_M),
            "case_count": len(cases),
        },
        "summary": {
            "passed_case_count": len(passed),
            "failed_case_count": len(failed),
            "minimum_slot_margin_all_cases_m": min(c["minimum_slot_margin_m"] for c in cases),
            "maximum_slot_margin_all_cases_m": max(c["minimum_slot_margin_m"] for c in cases),
            "minimum_path_margin_all_cases_m": min(c["minimum_path_margin_to_parked_vehicles_m"] for c in cases),
            "baseline_case": baseline,
            "tightest_case": min(cases, key=lambda c: min(
                c["minimum_slot_margin_m"], c["minimum_path_margin_to_parked_vehicles_m"]
            )),
            "first_failed_cases": failed[:12],
        },
        "cases": cases,
        "limitations": [
            "Sweep values are analyst-selected sensitivity perturbations around provisional scene reference dimensions; they are not specified by Hyundai or any manufacturer.",
            "Only rectangular plan envelopes are changed. The underlying MuJoCo parked vehicle geometry and obstacle proxies remain at their baseline dimensions.",
            "The path is kinematic and sampled; this sweep does not evaluate steering, vehicle dynamics, continuous collision detection or a physical vehicle.",
            "The SAT metric is a projection separation margin, not a Euclidean distance.",
        ],
    }


def write_results(output_dir: Path, sample_period_s: float = SAMPLE_PERIOD_S) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    result = run_sweep(sample_period_s)
    json_path = output_dir / "tight_bay_parking_dimension_sensitivity_v1.json"
    csv_path = output_dir / "tight_bay_parking_dimension_sensitivity_v1.csv"
    json_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[key for key in result["cases"][0]
                                                    if key != "minimum_path_margin_state"],
                                lineterminator="\n")
        writer.writeheader()
        for case in result["cases"]:
            writer.writerow({key: value for key, value in case.items()
                             if key != "minimum_path_margin_state"})
    return json_path, csv_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "simulation/results/tight_bay_parking_maneuver_v1")
    parser.add_argument("--sample-period-s", type=float, default=SAMPLE_PERIOD_S)
    args = parser.parse_args()
    json_path, csv_path = write_results(args.output_dir, args.sample_period_s)
    summary = json.loads(json_path.read_text(encoding="utf-8"))["summary"]
    print(json.dumps({
        "json": str(json_path),
        "csv": str(csv_path),
        "cases": 81,
        "passed": summary["passed_case_count"],
        "failed": summary["failed_case_count"],
        "tightest_case": summary["tightest_case"],
    }, indent=2))


if __name__ == "__main__":
    main()

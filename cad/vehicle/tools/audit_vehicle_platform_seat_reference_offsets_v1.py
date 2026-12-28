#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure candidate shoe-seat centre offsets from the corresponding tyre axes.

This consumes a point-only frame mapping. It does not measure contact surfaces,
pad orientation, platform root poses, tyre fit, underbody clearance or load.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from statistics import mean, pstdev
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_MAPPING = ROOT / "cad/reports/vehicle/vehicle_dual_platform_reference_frame_mapping_v1.json"
DEFAULT_OUTPUT = ROOT / "cad/reports/vehicle/vehicle_platform_seat_reference_offsets_v1.json"


def _stats(values: list[float]) -> dict[str, float]:
    return {
        "minimum_mm": min(values),
        "maximum_mm": max(values),
        "mean_mm": mean(values),
        "population_std_mm": pstdev(values),
    }


def audit_seat_offsets(mapping_path: Path = DEFAULT_MAPPING) -> dict[str, Any]:
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    if not mapping.get("all_coordinate_mapping_checks_passed"):
        raise ValueError("vehicle/platform frame mapping checks must pass first")

    modules = mapping["platform_module_seat_centres"]
    if len(modules) != 8:
        raise ValueError(f"expected 8 mapped shoe-seat centres, found {len(modules)}")

    rows = []
    by_corner: dict[str, list[dict[str, Any]]] = {}
    for source in modules:
        delta = [float(value) for value in source["shoe_seat_centre_minus_wheel_axis_centre_mm"]]
        wheel = source["wheel_axis_target_id"]
        station = source["platform_station"]
        side = source["wheel_side"]
        key = f"{station}_{side}"
        row = {
            "module_index": source["module_index"],
            "platform_station": station,
            "wheel_side": side,
            "wheel_axis_target_id": wheel,
            "seat_centre_map_mm": source["candidate_vehicle_map_shoe_seat_centre_mm"],
            "tyre_axis_centre_map_mm": source["vehicle_map_wheel_axis_centre_mm"],
            "seat_centre_minus_tyre_axis_centre_mm": delta,
            "horizontal_point_offset_mm": math.hypot(delta[0], delta[1]),
            "three_dimensional_point_offset_mm": math.sqrt(sum(value * value for value in delta)),
            "interpretation": "point-centre residual only; not a surface gap or contact measurement",
        }
        rows.append(row)
        by_corner.setdefault(key, []).append(row)

    x_offsets = [row["seat_centre_minus_tyre_axis_centre_mm"][0] for row in rows]
    y_offsets = [row["seat_centre_minus_tyre_axis_centre_mm"][1] for row in rows]
    z_offsets = [row["seat_centre_minus_tyre_axis_centre_mm"][2] for row in rows]
    abs_x = [abs(value) for value in x_offsets]
    abs_y = [abs(value) for value in y_offsets]
    abs_z = [abs(value) for value in z_offsets]

    corner_counts = {key: len(value) for key, value in sorted(by_corner.items())}
    x_pairs = {}
    for key, values in sorted(by_corner.items()):
        x_pair = sorted(abs(row["seat_centre_minus_tyre_axis_centre_mm"][0]) for row in values)
        x_pairs[key] = x_pair

    left_y = [row["seat_centre_minus_tyre_axis_centre_mm"][1]
              for row in rows if row["wheel_side"] == "left"]
    right_y = [row["seat_centre_minus_tyre_axis_centre_mm"][1]
               for row in rows if row["wheel_side"] == "right"]

    checks = {
        "exactly_two_seat_centres_per_tyre_reference": len(by_corner) == 4 and all(count == 2 for count in corner_counts.values()),
        "longitudinal_offsets_are_about_100mm": all(99.8 <= value <= 100.2 for value in abs_x),
        "each_tyre_has_one_seat_centre_ahead_and_one_behind": all(
            min(row["seat_centre_minus_tyre_axis_centre_mm"][0] for row in values) < 0
            and max(row["seat_centre_minus_tyre_axis_centre_mm"][0] for row in values) > 0
            for values in by_corner.values()
        ),
        "left_seat_centres_are_inboard_of_left_tyre_axes": all(value < 0 for value in left_y),
        "right_seat_centres_are_inboard_of_right_tyre_axes": all(value > 0 for value in right_y),
        "vertical_offset_is_consistent_across_eight_reported_points": max(abs_z) - min(abs_z) < 0.02,
        "all_offset_components_are_finite": all(math.isfinite(value) for row in rows
                                                 for value in row["seat_centre_minus_tyre_axis_centre_mm"]),
    }
    return {
        "schema_version": 1,
        "status": "REFERENCE_POINT_OFFSET_SCREEN_NOT_CONTACT_OR_MECHANICAL_CLEARANCE_VALIDATION",
        "source_mapping_report": str(mapping_path.resolve().relative_to(ROOT.resolve())),
        "candidate_mapping_transform": mapping["candidate_robot_native_to_vehicle_map_transform"],
        "module_count": len(rows),
        "per_module_offsets": rows,
        "summary": {
            "longitudinal_signed_offsets": _stats(x_offsets),
            "longitudinal_absolute_offsets": _stats(abs_x),
            "transverse_signed_offsets": _stats(y_offsets),
            "transverse_absolute_offsets": _stats(abs_y),
            "vertical_signed_offsets": _stats(z_offsets),
            "vertical_absolute_offsets": _stats(abs_z),
            "horizontal_point_offsets": _stats([row["horizontal_point_offset_mm"] for row in rows]),
            "three_dimensional_point_offsets": _stats([row["three_dimensional_point_offset_mm"] for row in rows]),
            "seat_centres_per_wheel": corner_counts,
            "absolute_longitudinal_offsets_by_wheel": x_pairs,
        },
        "checks": checks,
        "all_reference_offset_checks_passed": all(checks.values()),
        "mechanical_interpretation": {
            "status": "NOT_ESTABLISHED",
            "surface_gap": "NOT_COMPUTED",
            "contact_patch": "NOT_COMPUTED",
            "pad_face_orientation": "NOT_AUDITED",
            "platform_root_pose": "UNRESOLVED",
            "underbody_clearance": "NOT_COMPUTED",
            "wheel_load_or_contact_pressure": "NOT_COMPUTED",
        },
        "limitations": [
            "The mapping itself assumes a common origin and a candidate Rz(pi) rotation; this audit inherits that assumption.",
            "Seat centres are points reported by a static arm-reach CAD study; tyre-axis centres are bounding-box centres of visual proxy tyre meshes.",
            "The vector between two point centres is not a surface-to-surface gap, contact normal, contact patch or force direction.",
            "No assembly source, platform pose, tyre or underbody geometry is modified by this audit.",
            "The approximately 232.3 mm vertical point-centre offset must not be interpreted as a contact height or a clearance without the intervening pad/shoe geometry and its orientation.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mapping", type=Path, default=DEFAULT_MAPPING)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    report = audit_seat_offsets(args.mapping)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "summary": report["summary"],
                      "checks": report["checks"],
                      "all_reference_offset_checks_passed": report["all_reference_offset_checks_passed"],
                      "mechanical_interpretation": report["mechanical_interpretation"]}, indent=2))
    if not report["all_reference_offset_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()

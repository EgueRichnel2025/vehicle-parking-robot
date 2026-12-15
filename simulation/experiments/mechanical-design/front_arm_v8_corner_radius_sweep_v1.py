#!/usr/bin/env python3
"""Geometric sensitivity of the V8 C-weld layout to an unknown RHS outer radius.

This is a scenario study based on legacy concept reports, not a measurement,
fit check, weld design, or finite-element analysis.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_RHS_REPORT = ROOT / "cad/reports/robot/front_arm_v8_rhs_wraparound_saddle_concept.json"
DEFAULT_WELD_REPORT = ROOT / "cad/reports/robot/front_arm_v8_machined_saddle_c_weld_concept.json"
DEFAULT_JSON = ROOT / "cad/reports/robot/front_arm_v8_corner_radius_sweep_v1.json"
DEFAULT_CSV = ROOT / "cad/reports/robot/front_arm_v8_corner_radius_sweep_v1.csv"
DEFAULT_RADIUS_TO_WALL_FACTORS = (0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0)


def _positive_finite(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) or value <= 0:
        raise ValueError(f"{name} must be a positive finite number")
    return float(value)


def _path_z_start(path: str) -> float:
    match = re.search(r"at Z=([0-9]+(?:\.[0-9]+)?)\s*mm", path)
    if not match:
        raise ValueError("legacy lower-toe path must expose its Z start coordinate")
    return float(match.group(1))


def _path_z_endpoints(path: str) -> tuple[float, float]:
    match = re.search(r"Z=([0-9]+(?:\.[0-9]+)?)\.\.([0-9]+(?:\.[0-9]+)?)\s*mm", path)
    if not match:
        raise ValueError("legacy return path must expose its Z interval")
    return float(match.group(1)), float(match.group(2))


def load_reference(rhs_report: dict[str, Any], weld_report: dict[str, Any]) -> dict[str, float]:
    """Extract the old nominal envelope and C-weld study assumptions."""
    geometry = rhs_report.get("geometry")
    host = geometry.get("host_RHS_outer_W_H_wall_mm") if isinstance(geometry, dict) else None
    if not isinstance(host, list) or len(host) != 3:
        raise ValueError("RHS report is missing host_RHS_outer_W_H_wall_mm [width,height,wall]")
    width, height, wall = (_positive_finite(value, key) for value, key in zip(host, ("RHS width", "RHS height", "RHS wall")))

    attachment = weld_report.get("RHS_attachment_candidate")
    segments = attachment.get("segments_per_side") if isinstance(attachment, dict) else None
    if not isinstance(segments, list) or len(segments) != 3:
        raise ValueError("weld report must contain three legacy segments per side")
    by_name = {item.get("segment"): item for item in segments if isinstance(item, dict)}
    if set(by_name) != {"lower toe", "front return", "rear return"}:
        raise ValueError("legacy segments must be lower toe, front return, and rear return")

    toe = by_name["lower toe"]
    front = by_name["front return"]
    rear = by_name["rear return"]
    toe_length = _positive_finite(toe.get("length_mm"), "lower toe length")
    lower_z = _path_z_start(str(toe.get("path", "")))
    front_z0, front_z1 = _path_z_endpoints(str(front.get("path", "")))
    rear_z0, rear_z1 = _path_z_endpoints(str(rear.get("path", "")))
    if not math.isclose(front_z0, lower_z, abs_tol=1e-9) or not math.isclose(rear_z0, lower_z, abs_tol=1e-9):
        raise ValueError("front/rear returns must start at the lower-toe Z coordinate")
    if not math.isclose(front_z1, rear_z1, abs_tol=1e-9):
        raise ValueError("front and rear return endpoints must match")
    if not math.isclose(front_z1 - front_z0, float(front.get("length_mm")), abs_tol=1e-8):
        raise ValueError("front return path length does not match its declared length")
    if not math.isclose(rear_z1 - rear_z0, float(rear.get("length_mm")), abs_tol=1e-8):
        raise ValueError("rear return path length does not match its declared length")

    weld_leg = _positive_finite(attachment.get("weld_leg_size_mm_assumed_not_selected"), "assumed weld leg")
    equivalent_radius = height / 2.0 - front_z1
    if equivalent_radius < -1e-9:
        raise ValueError("legacy flat-wall endpoint lies above the RHS half-height")
    return {
        "rhs_outer_width_mm": width,
        "rhs_outer_height_mm": height,
        "rhs_nominal_wall_thickness_mm": wall,
        "lower_toe_length_mm": toe_length,
        "lower_return_start_z_mm": lower_z,
        "legacy_return_end_z_mm": front_z1,
        "legacy_equivalent_outer_corner_radius_mm": max(0.0, equivalent_radius),
        "assumed_weld_leg_mm_not_selected": weld_leg,
        "legacy_total_weld_path_mm": _positive_finite(attachment.get("weld_total_length_mm"), "legacy total weld path"),
        "legacy_ideal_bead_volume_mm3": _positive_finite(attachment.get("weld_bead_volume_mm3_ideal_triangles"), "legacy bead volume"),
    }


def evaluate_radius(reference: dict[str, float], radius_mm: float) -> dict[str, float | str | bool]:
    """Compute only idealized geometric availability for one outer radius."""
    if isinstance(radius_mm, bool) or not isinstance(radius_mm, (int, float)) or not math.isfinite(float(radius_mm)) or radius_mm < 0:
        raise ValueError("outer corner radius must be a finite nonnegative number")
    radius = float(radius_mm)
    width = reference["rhs_outer_width_mm"]
    height = reference["rhs_outer_height_mm"]
    wall = reference["rhs_nominal_wall_thickness_mm"]
    lower_z = reference["lower_return_start_z_mm"]
    toe_length = reference["lower_toe_length_mm"]
    leg = reference["assumed_weld_leg_mm_not_selected"]
    if 2.0 * radius >= min(width, height):
        raise ValueError("outer radius leaves no straight side/crown flats in the rounded-rectangle proxy")

    tangent_z = height / 2.0 - radius
    return_length = max(0.0, tangent_z - lower_z)
    path_per_side = toe_length + 2.0 * return_length
    total_path = 2.0 * path_per_side
    ideal_bead_volume = total_path * (0.5 * leg * leg)
    flat_side_height = max(0.0, height - 2.0 * radius)
    reduction = 0.0 if radius == 0 else 100.0 * (1.0 - total_path / (2.0 * (toe_length + 2.0 * max(0.0, height / 2.0 - lower_z))))
    return {
        "outer_corner_radius_mm": radius,
        "radius_over_legacy_wall_thickness": radius / wall,
        "upper_sidewall_tangent_z_mm": tangent_z,
        "straight_sidewall_height_mm": flat_side_height,
        "available_return_length_each_mm": return_length,
        "lower_toe_length_each_mm": toe_length,
        "total_C_weld_path_both_sides_mm": total_path,
        "path_reduction_vs_sharp_corner_percent": reduction,
        "ideal_triangular_bead_volume_mm3_at_assumed_leg": ideal_bead_volume,
        "sidewall_returns_geometrically_available": return_length > 0.0,
        "status": "geometric_scenario_only",
    }


def analyze(rhs_report: dict[str, Any], weld_report: dict[str, Any], radius_values_mm: list[float] | None = None) -> dict[str, Any]:
    reference = load_reference(rhs_report, weld_report)
    used_default_scenarios = radius_values_mm is None
    requested_radius_values = None if used_default_scenarios else list(radius_values_mm or [])
    if used_default_scenarios:
        radius_values_mm = [factor * reference["rhs_nominal_wall_thickness_mm"] for factor in DEFAULT_RADIUS_TO_WALL_FACTORS]
    if not radius_values_mm:
        raise ValueError("at least one radius scenario is required")
    rows = [evaluate_radius(reference, value) for value in radius_values_mm]
    radii = [float(row["outer_corner_radius_mm"]) for row in rows]
    if len(radii) != len(set(radii)):
        raise ValueError("radius scenarios must be unique")
    rows.sort(key=lambda row: float(row["outer_corner_radius_mm"]))

    legacy_radius = reference["legacy_equivalent_outer_corner_radius_mm"]
    legacy_row = min(rows, key=lambda row: abs(float(row["outer_corner_radius_mm"]) - legacy_radius))
    legacy_match = math.isclose(float(legacy_row["outer_corner_radius_mm"]), legacy_radius, abs_tol=1e-9)
    if not legacy_match:
        rows.append(evaluate_radius(reference, legacy_radius))
        rows.sort(key=lambda row: float(row["outer_corner_radius_mm"]))
        legacy_row = next(row for row in rows if math.isclose(float(row["outer_corner_radius_mm"]), legacy_radius, abs_tol=1e-9))

    baseline_exact = (
        math.isclose(float(legacy_row["total_C_weld_path_both_sides_mm"]), reference["legacy_total_weld_path_mm"], abs_tol=1e-8)
        and math.isclose(float(legacy_row["ideal_triangular_bead_volume_mm3_at_assumed_leg"]), reference["legacy_ideal_bead_volume_mm3"], abs_tol=1e-8)
    )
    return {
        "schema_version": "1.0",
        "study": "front_arm_v8_corner_radius_sweep_v1",
        "status": "parametric_geometric_sensitivity_only",
        "source_reports": [
            "cad/reports/robot/front_arm_v8_rhs_wraparound_saddle_concept.json",
            "cad/reports/robot/front_arm_v8_machined_saddle_c_weld_concept.json",
        ],
        "reference_inputs": reference,
        "scenario_generation": {
            "method": "outer corner radius expressed as a multiple of the legacy nominal RHS wall thickness",
            "radius_over_wall_factors": list(DEFAULT_RADIUS_TO_WALL_FACTORS) if used_default_scenarios else None,
            "explicit_radius_scenarios_mm": None if used_default_scenarios else sorted(set(float(value) for value in requested_radius_values or [])),
            "legacy_baseline_radius_added_when_missing_mm": legacy_radius if not any(math.isclose(float(value), legacy_radius, abs_tol=1e-9) for value in radius_values_mm) else None,
            "note": "These are synthetic sensitivity points, not product standards, measurements, tolerances, or a probability distribution.",
        },
        "legacy_geometry_consistency": {
            "equivalent_radius_implied_by_legacy_return_endpoint_mm": legacy_radius,
            "legacy_wall_thickness_mm": reference["rhs_nominal_wall_thickness_mm"],
            "equivalent_radius_equals_wall_thickness": math.isclose(legacy_radius, reference["rhs_nominal_wall_thickness_mm"], abs_tol=1e-9),
            "legacy_path_and_bead_volume_reproduced": baseline_exact,
            "interpretation": "The legacy C-weld path endpoint implies a 4.5 mm tangent offset for the 88 mm high envelope, numerically equal to the old 4.5 mm wall assumption. This equality is an inherited modelling coincidence, not evidence that the physical RHS corner radius is 4.5 mm.",
        },
        "scenarios": rows,
        "authorization": {
            "measurement_claim": False,
            "fit_acceptance": False,
            "weld_design_approval": False,
            "fea_restart_authorized": False,
            "manufacturing_release_authorized": False,
            "vehicle_lifting_or_loaded_telescope_operation_authorized": False,
        },
        "limitations": [
            "RHS width, height, and wall thickness are inherited from the legacy V8 concept report, not measured physical data or certified material specifications.",
            "The unknown outer radius is varied synthetically; a constant-radius rounded-rectangle proxy is not a reconstruction of the actual tube profile.",
            "The calculation only truncates the vertical side returns at the idealized upper sidewall tangent. It does not model rounded-surface weld paths, corner transitions, root gaps, saddle pocket clearance, seam location, or torch access.",
            "The lower toe length and Z start are inherited from the existing layout. They are held fixed and may also be changed by a later packaging revision.",
            "The 3 mm equal-leg weld input is the old FEA sensitivity assumption only, not a selected weld size or manufacturing recommendation.",
            "Ideal bead volume is path length times a right-triangle area; no shrinkage, convexity, run-out, defects, HAZ, residual stress, or weld-code resistance is calculated.",
            "No stress, stiffness, fatigue, pass/fail, fit, tolerance, FEA, fabrication, lifting, or loaded telescopic-operation conclusion follows from this study.",
        ],
        "decision": "Resolve the RHS corner profile and the saddle interface before treating the C-weld path as physical geometry. The previous sharp-corner FEA and the C-weld return endpoint are not geometrically equivalent.",
    }


def write_outputs(report: dict[str, Any], json_path: Path, csv_path: Path) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rows = report["scenarios"]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rhs-report", type=Path, default=DEFAULT_RHS_REPORT)
    parser.add_argument("--weld-report", type=Path, default=DEFAULT_WELD_REPORT)
    parser.add_argument("--json-out", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--csv-out", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--radii-mm", type=str, default=None, help="Optional comma-separated explicit radius scenarios")
    args = parser.parse_args()
    try:
        rhs = json.loads(args.rhs_report.read_text(encoding="utf-8"))
        weld = json.loads(args.weld_report.read_text(encoding="utf-8"))
        radii = None if args.radii_mm is None else [float(value.strip()) for value in args.radii_mm.split(",") if value.strip()]
        report = analyze(rhs, weld, radii)
        write_outputs(report, args.json_out, args.csv_out)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print("ERROR", exc)
        return 2
    print("STATUS", report["status"])
    print("SCENARIOS", len(report["scenarios"]))
    print("LEGACY_EQUIVALENT_RADIUS_MM", report["legacy_geometry_consistency"]["equivalent_radius_implied_by_legacy_return_endpoint_mm"])
    print("LEGACY_BASELINE_REPRODUCED", report["legacy_geometry_consistency"]["legacy_path_and_bead_volume_reproduced"])
    for row in report["scenarios"]:
        print(f"R={row['outer_corner_radius_mm']:6.2f} mm | return={row['available_return_length_each_mm']:6.2f} mm | path={row['total_C_weld_path_both_sides_mm']:7.2f} mm | ideal bead={row['ideal_triangular_bead_volume_mm3_at_assumed_leg']:7.2f} mm3")
    print("JSON", args.json_out)
    print("CSV", args.csv_out)
    print("AUTHORIZATION", report["authorization"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

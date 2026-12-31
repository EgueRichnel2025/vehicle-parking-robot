#!/usr/bin/env python3
"""Tolerance sensitivity screen for a stationary-carrier Mecanum roller thrust path.

This is an arithmetic geometry screen only. It does not select a washer, bearing,
carrier, material, lubricant, load, or operating condition.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/results/compact_v2_mecanum_pin_axial_retention_thrust_screen_v1.json"
JSON_OUT = ROOT / "simulation/results/compact_v2_mecanum_roller_thrust_washer_stack_v1.json"
CSV_OUT = ROOT / "simulation/results/compact_v2_mecanum_roller_thrust_washer_stack_v1.csv"

# Explicitly illustrative tolerance scenarios, not supplier or drawing tolerances.
GAP_TOLERANCE_TOTAL_MM = 0.10
WASHER_THICKNESS_TOLERANCE_MM = 0.02
MIN_RESIDUAL_CLEARANCE_MM = 0.10  # study screening target, not a validated requirement
WASHER_THICKNESSES_MM = (0.10, 0.125, 0.15, 0.175, 0.20, 0.225, 0.25)
THRUST_LOADS_N = (50, 100, 250, 500, 1000)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def evaluate(source: dict) -> dict:
    baseline = source["baseline_geometry"]
    thrust = source["roller_thrust_concept_screen"]
    gap_each = float(thrust["nominal_gap_each_end_mm"])
    total_gap = 2.0 * gap_each
    area = float(thrust["unflanged_sleeve_end_face_projected_area_min_mm2"])
    rows = []
    for thickness in WASHER_THICKNESSES_MM:
        pair_nominal = 2.0 * thickness
        pair_max = 2.0 * (thickness + WASHER_THICKNESS_TOLERANCE_MM)
        pair_min = 2.0 * max(0.0, thickness - WASHER_THICKNESS_TOLERANCE_MM)
        gap_min = total_gap - GAP_TOLERANCE_TOTAL_MM
        gap_max = total_gap + GAP_TOLERANCE_TOTAL_MM
        residual_nominal = total_gap - pair_nominal
        residual_worst = gap_min - pair_max
        residual_best = gap_max - pair_min
        rows.append({
            "washer_thickness_each_mm": thickness,
            "pair_thickness_nominal_mm": round(pair_nominal, 6),
            "pair_thickness_max_mm": round(pair_max, 6),
            "nominal_total_gap_mm": round(total_gap, 6),
            "nominal_residual_total_clearance_mm": round(residual_nominal, 6),
            "worst_case_residual_total_clearance_mm": round(residual_worst, 6),
            "best_case_residual_total_clearance_mm": round(residual_best, 6),
            "passes_illustrative_min_clearance": residual_worst >= MIN_RESIDUAL_CLEARANCE_MM,
            "nominal_clearance_per_end_if_centered_mm": round(residual_nominal / 2.0, 6),
            "worst_case_clearance_per_end_if_centered_mm": round(residual_worst / 2.0, 6),
            "clearance_distribution_assumption": "symmetric_centered_only_not_verified",
        })

    pressure_rows = []
    for load in THRUST_LOADS_N:
        pressure_rows.append({
            "illustrative_axial_load_N": load,
            "mean_pressure_on_one_catalog_sleeve_end_face_MPa": round(load / area, 6),
            "mean_pressure_on_two_equal_faces_MPa": round(load / (2.0 * area), 6),
            "assumption": "uniform_projected_pressure_only_no_edge_contact_or_friction_model",
        })

    feasible = [row for row in rows if row["passes_illustrative_min_clearance"]]
    return {
        "audit": "compact_v2_mecanum_roller_thrust_washer_stack_v1",
        "date": "2026-12-31",
        "status": "TOLERANCE_SCENARIO_SCREEN_ONLY_NO_THRUST_HARDWARE_SELECTED",
        "source": {
            "report": str(SOURCE.relative_to(ROOT)),
            "sha256": sha256(SOURCE),
        },
        "baseline": {
            "roller_count": int(baseline["roller_count"]),
            "nominal_gap_each_end_mm": gap_each,
            "nominal_total_gap_mm": total_gap,
            "catalog_sleeve_end_face_projected_area_min_mm2": area,
            "pin_end_overhang_beyond_support_outer_face_each_side_mm": float(baseline["pin_end_overhang_beyond_support_outer_face_each_side_mm"]),
            "sleeve_is_unflanged": bool(baseline["sleeve_is_unflanged"]),
        },
        "scenario_assumptions": {
            "total_gap_tolerance_mm": GAP_TOLERANCE_TOTAL_MM,
            "washer_thickness_tolerance_each_mm": WASHER_THICKNESS_TOLERANCE_MM,
            "minimum_residual_clearance_mm": MIN_RESIDUAL_CLEARANCE_MM,
            "all_tolerances_are_illustrative_not_supplier_or_drawing_data": True,
            "washer_count": 2,
            "rotation_ownership": "stationary_carrier_capture_is_a_required_architecture_condition_not_yet_geometrically_verified",
            "bushing_retention": "unresolved_in_both_axial_directions",
        },
        "washer_stack_scenarios": rows,
        "scenarios_passing_illustrative_clearance_screen_mm": [r["washer_thickness_each_mm"] for r in feasible],
        "pressure_sensitivities": pressure_rows,
        "decision": {
            "selected_washer": None,
            "selected_carrier": None,
            "selected_flanged_bushing": None,
            "reason": "No controlled carrier, tolerance drawing, axial load, relative speed, friction/wear limit, or bushing retention is available.",
            "next_evidence": [
                "controlled carrier geometry with stationary washer pockets and positive anti-rotation features",
                "actual roller and support axial tolerance stack",
                "bushing-to-roller positive retention in both directions",
                "measured or approved axial thrust load and duty cycle",
                "material, lubrication, wear and temperature limits",
                "service access and full 72-roller interference validation",
            ],
        },
        "limitations": [
            "No washer is a selected or catalog-qualified part.",
            "No CAD carrier or positive anti-rotation geometry is included.",
            "A symmetric clearance split is arithmetic only; actual centering and contact sequence are unknown.",
            "Mean pressure is not a bearing/contact stress or material-capacity result.",
            "No friction, PV, wear, heat, lubrication, fatigue, impact, FEA or physical test is performed.",
            "Stationary pin retention and rotating roller thrust retention remain separate functions.",
            "ROB-02 and MOB-01 remain BLOCKED; no loaded operation or manufacturing release is authorized.",
        ],
    }


def main() -> None:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    report = evaluate(source)
    JSON_OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fields = list(report["washer_stack_scenarios"][0])
    with CSV_OUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(report["washer_stack_scenarios"])
    print(json.dumps({
        "status": report["status"],
        "scenarios": len(report["washer_stack_scenarios"]),
        "passing_thicknesses_mm": report["scenarios_passing_illustrative_clearance_screen_mm"],
        "json": str(JSON_OUT.relative_to(ROOT)),
        "csv": str(CSV_OUT.relative_to(ROOT)),
    }, indent=2))


if __name__ == "__main__":
    main()

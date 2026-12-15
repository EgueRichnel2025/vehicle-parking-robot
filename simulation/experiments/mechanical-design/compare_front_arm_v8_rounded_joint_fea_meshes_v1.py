#!/usr/bin/env python3
"""Compare matched rounded V8 explicit-weld FEM screens across mesh levels."""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_INPUTS = [
    ROOT / "simulation/results/front_arm_v8_rounded_joint_fea_screen_v1_r4p5_mesh28.json",
    ROOT / "simulation/results/front_arm_v8_rounded_joint_fea_screen_v1_r4p5_mesh225.json",
    ROOT / "simulation/results/front_arm_v8_rounded_joint_fea_screen_v1_r4p5_mesh225_localfine.json",
]
DEFAULT_OUTPUT = ROOT / "simulation/results/front_arm_v8_rounded_joint_fea_mesh_comparison_v1.json"


def _read_report(path: Path) -> dict[str, Any]:
    report = json.loads(path.read_text(encoding="utf-8"))
    if report.get("study") != "front_arm_v8_rounded_joint_fea_screen_v1":
        raise ValueError(f"unexpected study in {path}")
    if len(report.get("load_cases", [])) != 2:
        raise ValueError(f"missing two converged load distributions in {path}")
    if report.get("volume_preflight", {}).get("status") != "volume_error_within_5_percent":
        raise ValueError(f"volume preflight failed in {path}")
    return report


def _relative_delta(a: float, b: float) -> float:
    if abs(a) < 1e-15:
        return 0.0 if abs(b) < 1e-15 else math.inf
    return 100.0 * (b / a - 1.0)


def _validate_matched(a: dict[str, Any], b: dict[str, Any]) -> None:
    ga = a["geometry_scenario"]["parameters"]
    gb = b["geometry_scenario"]["parameters"]
    for key in ("rhs_outer_width_mm", "rhs_outer_height_mm", "rhs_wall_mm", "rhs_outer_corner_radius_mm",
                "saddle_plate_thickness_mm", "saddle_interface_gap_scenario_mm", "saddle_x_length_mm",
                "lower_toe_z_mm", "weld_leg_mm_assumed_not_selected", "weld_termination_runout_mm_scenario"):
        if ga.get(key) != gb.get(key):
            raise ValueError(f"unmatched geometry input {key}: {ga.get(key)} vs {gb.get(key)}")
    if a["material_and_boundary_assumptions"] != b["material_and_boundary_assumptions"]:
        raise ValueError("material, support or load-patch assumptions differ")
    for ca in a["load_cases"]:
        cb = next((c for c in b["load_cases"] if c["distribution"] == ca["distribution"]), None)
        if cb is None or ca["load_N"] != cb["load_N"]:
            raise ValueError("load cases are not matched")


def compare_reports(reports: list[dict[str, Any]], source_names: list[str]) -> dict[str, Any]:
    if len(reports) < 2:
        raise ValueError("at least two mesh reports are required")
    for a, b in zip(reports, reports[1:]):
        _validate_matched(a, b)
    levels = []
    for name, report in zip(source_names, reports):
        levels.append({
            "source": name,
            "global_max_edge_mm": report["mesh"]["max_element_edge_mm"],
            "rhs_wall_max_edge_mm": report["mesh"]["RHS_wall_max_element_edge_mm"],
            "weld_max_edge_mm": report["mesh"]["weld_max_element_edge_mm"],
            "elements": report["mesh"]["active_elements"],
            "nodes": report["mesh"]["nodes"],
            "dofs": report["mesh"]["degrees_of_freedom"],
            "stiffness_nnz": report["mesh"]["stiffness_matrix_nnz"],
            "material_volume_error_percent": report["mesh"]["material_volume_relative_error_percent"],
            "cases": [
                {"distribution": case["distribution"], "cg_iterations": case["cg_iterations"],
                 "relative_residual": case["relative_residual"],
                 "force_balance_error_percent": case["force_balance_error_percent"],
                 "maximum_displacement_mm": case["maximum_displacement_mm"]}
                for case in report["load_cases"]
            ],
        })

    pairwise = []
    peak_deltas = []
    p95_deltas = []
    p99_deltas = []
    disp_deltas = []
    for i in range(len(reports) - 1):
        a, b = reports[i], reports[i + 1]
        pair = {"from": source_names[i], "to": source_names[i + 1], "cases": []}
        for case_a in a["load_cases"]:
            case_b = next(c for c in b["load_cases"] if c["distribution"] == case_a["distribution"])
            disp_delta = _relative_delta(case_a["maximum_displacement_mm"], case_b["maximum_displacement_mm"])
            disp_deltas.append(abs(disp_delta))
            stress_rows = []
            for row_a in case_a["stress_summary"]:
                row_b = next((r for r in case_b["stress_summary"]
                              if r["part"] == row_a["part"] and r["region"] == row_a["region"]), None)
                if row_b is None:
                    raise ValueError(f"missing matched stress row: {row_a['part']} / {row_a['region']}")
                deltas = {
                    "p95_delta_percent": _relative_delta(row_a["von_mises_p95_MPa"], row_b["von_mises_p95_MPa"]),
                    "p99_delta_percent": _relative_delta(row_a["von_mises_p99_MPa"], row_b["von_mises_p99_MPa"]),
                    "max_delta_percent": _relative_delta(row_a["von_mises_max_gauss_MPa"], row_b["von_mises_max_gauss_MPa"]),
                    "from_p95_MPa": row_a["von_mises_p95_MPa"], "to_p95_MPa": row_b["von_mises_p95_MPa"],
                    "from_p99_MPa": row_a["von_mises_p99_MPa"], "to_p99_MPa": row_b["von_mises_p99_MPa"],
                    "from_max_MPa": row_a["von_mises_max_gauss_MPa"], "to_max_MPa": row_b["von_mises_max_gauss_MPa"],
                    "from_max_location_mm": row_a["von_mises_max_element_centroid_xyz_mm"],
                    "to_max_location_mm": row_b["von_mises_max_element_centroid_xyz_mm"],
                }
                p95_deltas.append(abs(deltas["p95_delta_percent"]))
                p99_deltas.append(abs(deltas["p99_delta_percent"]))
                peak_deltas.append(abs(deltas["max_delta_percent"]))
                stress_rows.append({"part": row_a["part"], "region": row_a["region"], **deltas})
            pair["cases"].append({"distribution": case_a["distribution"],
                                  "maximum_displacement_from_mm": case_a["maximum_displacement_mm"],
                                  "maximum_displacement_to_mm": case_b["maximum_displacement_mm"],
                                  "maximum_displacement_delta_percent": disp_delta,
                                  "stress_comparison": stress_rows})
        pairwise.append(pair)

    last_pair = pairwise[-1]
    last_peaks = [abs(row["max_delta_percent"]) for case in last_pair["cases"] for row in case["stress_comparison"]]
    last_p95 = [abs(row["p95_delta_percent"]) for case in last_pair["cases"] for row in case["stress_comparison"]]
    last_p99 = [abs(row["p99_delta_percent"]) for case in last_pair["cases"] for row in case["stress_comparison"]]
    last_disp = [abs(case["maximum_displacement_delta_percent"]) for case in last_pair["cases"]]
    bulk_stable = max(last_p95 + last_p99) <= 10.0
    peak_stable = max(last_peaks) <= 10.0
    displacement_stable = max(last_disp) <= 5.0
    status = "screening_indicators_stable_under_last_refinement" if bulk_stable and peak_stable and displacement_stable else "mesh_sensitivity_remains_unresolved"
    return {
        "schema_version": "1.0",
        "study": "front_arm_v8_rounded_joint_fea_mesh_comparison_v1",
        "status": status,
        "geometry": reports[0]["geometry_scenario"]["parameters"],
        "levels": levels,
        "pairwise_comparison": pairwise,
        "last_refinement_assessment": {
            "from": last_pair["from"], "to": last_pair["to"],
            "maximum_absolute_displacement_delta_percent": max(last_disp),
            "maximum_absolute_p95_delta_percent": max(last_p95),
            "maximum_absolute_p99_delta_percent": max(last_p99),
            "maximum_absolute_peak_stress_delta_percent": max(last_peaks),
            "screening_thresholds_not_acceptance_criteria": {"displacement_percent": 5.0, "p95_percent": 10.0,
                                                               "p99_percent": 10.0, "peak_percent": 10.0},
            "displacement_stable_by_screen": displacement_stable,
            "bulk_stress_percentiles_stable_by_screen": bulk_stable,
            "peak_stress_stable_by_screen": peak_stable,
            "interpretation": "These thresholds are internal numerical screening flags only. They are not design allowables, code requirements or structural pass/fail criteria.",
        },
        "method_limitations": [
            "All models use the same analytical scenario, material proxy, load patches and boundary assumptions, but the RHS curved boundaries and saddle pocket are represented by center-classified Cartesian voxel/staircase cells.",
            "Parent curved surfaces are not conforming exact CAD surfaces. The weld cross-section area and run-out are represented by fractional stiffness weighting, not conforming tetrahedral weld solids.",
            "A mesh-volume match is necessary bookkeeping evidence, not proof of local shape, interface quality or element accuracy.",
            "The weld toes and return junctions remain sharp/overlapping idealized transitions; local maximum stresses can be singular or mesh-dependent.",
            "Only one radius, one gap, one weld-leg assumption and one boundary/load idealization are compared. No structural qualification or physical fit is established.",
        ],
        "authorization": {"structural_design_approval": False, "weld_code_approval": False,
                           "manufacturing_release_authorized": False, "vehicle_lifting_or_loaded_telescope_operation_authorized": False},
        "decision": "Use this comparison only to identify numerical sensitivity. If peaks remain mesh-dependent, replace the staircase/fractional method with a conforming curved-boundary tetrahedral or higher-order mesh and resolve the toe/run-out geometry before interpreting local maxima.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", nargs="+", type=Path, default=DEFAULT_INPUTS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    try:
        reports = [_read_report(path) for path in args.inputs]
        result = compare_reports(reports, [str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path) for path in args.inputs])
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print("COMPARISON_BLOCKED", exc)
        return 2
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("STATUS", result["status"])
    print("LAST_REFINEMENT", result["last_refinement_assessment"])
    print("OUTPUT", args.output)
    print("STRUCTURAL_APPROVAL", result["authorization"]["structural_design_approval"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
